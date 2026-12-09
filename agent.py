#!/usr/bin/env python3
"""Agente receptor de impresion (Practica - Integrante 1).

Se ejecuta en la PC que tiene la impresora fisica. Consulta el servidor de
Render cada pocos segundos, descarga los trabajos pendientes y los envia a la
impresora local.

Uso:
    python agent.py --server https://mi-servidor.onrender.com --token TOKEN
    python agent.py --server ... --token ... --printer "HP LaserJet"
    python agent.py --server ... --token ... --dry-run   # prueba sin imprimir
"""

import argparse
import os
import platform
import subprocess
import tempfile
import time
from pathlib import Path

import requests

SUMATRA_PATH = Path(__file__).resolve().parent / "tools" / "SumatraPDF.exe"


def send_to_printer(file_path, printer, dry_run):
    """Envia un archivo a la impresora local."""
    if dry_run:
        print(f"  [dry-run] Se imprimiria: {file_path}")
        return

    system = platform.system()
    file_path = Path(file_path)

    if system == "Windows":
        # SumatraPDF se descarga con Iniciar_Cliente.bat y no necesita instalacion.
        if SUMATRA_PATH.exists():
            command = [str(SUMATRA_PATH), "-silent"]
            if printer:
                command += ["-print-to", printer]
            else:
                command += ["-print-to-default"]
            command.append(str(file_path))
            result = subprocess.run(command, timeout=180)
            if result.returncode != 0:
                errors = {
                    2: "No se pudo abrir el PDF",
                    3: "El PDF no permite imprimir",
                    4: "No hay impresora predeterminada o no existe",
                    5: "Fallo del controlador de la impresora",
                    6: "Impresion bloqueada por una politica de Windows",
                }
                raise RuntimeError(
                    errors.get(
                        result.returncode,
                        f"SumatraPDF fallo con codigo {result.returncode}",
                    )
                )
            return

        # Sin SumatraPDF: TXT con Notepad y el resto con el visor predeterminado.
        if file_path.suffix.lower() == ".txt":
            subprocess.run(["notepad.exe", "/p", str(file_path)], check=True)
            return

        os.startfile(str(file_path), "print")
        return

    command = ["lp"]
    if printer:
        command += ["-d", printer]
    command.append(str(file_path))
    subprocess.run(command, check=True)


def run_agent(server, token, printer, interval, dry_run):
    base_url = server.rstrip("/")
    headers = {"X-Agent-Token": token}

    print(f"Agente conectado a {base_url}")
    print(f"Impresora: {printer or 'predeterminada'} | intervalo: {interval}s")
    if dry_run:
        print("MODO PRUEBA: no se enviara nada a la impresora.")
    print("Esperando trabajos... (Ctrl+C para salir)\n")

    while True:
        try:
            response = requests.get(
                f"{base_url}/api/jobs/next", headers=headers, timeout=30
            )

            if response.status_code == 401:
                print("ERROR: token de agente invalido. Revisa AGENT_TOKEN.")
                return

            response.raise_for_status()

            if response.status_code == 204:
                time.sleep(interval)
                continue

            job = response.json()
            print(f"Trabajo #{job['id']}: {job['filename']}")

            download = requests.get(
                job["download_url"], headers=headers, timeout=60
            )
            download.raise_for_status()

            suffix = Path(job["filename"]).suffix or ".bin"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp:
                temp.write(download.content)
                temp_path = Path(temp.name)

            status = "printed"
            error = ""

            try:
                send_to_printer(temp_path, printer, dry_run)
                print("  -> enviado a la impresora")
            except Exception as exc:  # noqa: BLE001 - se reporta al servidor
                status = "failed"
                error = str(exc)
                print(f"  -> ERROR al imprimir: {exc}")
            finally:
                temp_path.unlink(missing_ok=True)

            requests.post(
                f"{base_url}/api/jobs/{job['id']}/status",
                headers=headers,
                json={"status": status, "error": error},
                timeout=30,
            )

        except requests.RequestException as exc:
            print(f"Sin conexion con el servidor: {exc}")

        time.sleep(interval)


def main():
    parser = argparse.ArgumentParser(description="Agente de impresion remoto")
    parser.add_argument("--server", required=True, help="URL publica del servidor")
    parser.add_argument("--token", required=True, help="Token del agente (AGENT_TOKEN)")
    parser.add_argument(
        "--printer",
        default="",
        help="Nombre exacto de la impresora (Linux/macOS; en Windows usa la predeterminada)",
    )
    parser.add_argument(
        "--interval", type=int, default=5, help="Segundos entre consultas (default: 5)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="No imprime, solo muestra los trabajos recibidos",
    )
    args = parser.parse_args()

    try:
        run_agent(args.server, args.token, args.printer, args.interval, args.dry_run)
    except KeyboardInterrupt:
        print("\nAgente detenido.")


if __name__ == "__main__":
    main()
