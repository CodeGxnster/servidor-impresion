"""Cliente de escritorio para la PC con la impresora."""

import os
import queue
import tempfile
import threading
import time
import traceback
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

import requests

from agent import send_to_printer

SERVER_POR_DEFECTO = os.environ.get(
    "PRINT_SERVER", "https://servidor-impresion-noez.onrender.com"
)
TOKEN_POR_DEFECTO = os.environ.get("PRINT_TOKEN", "token-agente-123")
INTERVALO = 3
DRY_RUN = os.environ.get("PRINT_DRY_RUN") == "1"


class ClienteApp:
    def __init__(self, root):
        self.root = root
        self.cola = queue.Queue()
        self.detener_evento = threading.Event()
        self.hilo = None

        root.title("Cliente de impresion")
        root.geometry("640x430")
        root.minsize(540, 360)
        root.protocol("WM_DELETE_WINDOW", self.cerrar)

        marco = ttk.Frame(root, padding=12)
        marco.pack(fill="both", expand=True)
        marco.columnconfigure(1, weight=1)
        marco.rowconfigure(4, weight=1)

        self.servidor_var = tk.StringVar(value=SERVER_POR_DEFECTO)
        self.token_var = tk.StringVar(value=TOKEN_POR_DEFECTO)
        self.estado_var = tk.StringVar(value="Detenido")

        ttk.Label(marco, text="Servidor").grid(row=0, column=0, sticky="w", pady=4)
        self.servidor_entry = ttk.Entry(marco, textvariable=self.servidor_var)
        self.servidor_entry.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=4)

        ttk.Label(marco, text="Token").grid(row=1, column=0, sticky="w", pady=4)
        self.token_entry = ttk.Entry(marco, textvariable=self.token_var)
        self.token_entry.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=4)

        botones = ttk.Frame(marco)
        botones.grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 6))

        self.boton_iniciar = ttk.Button(botones, text="Iniciar", command=self.iniciar)
        self.boton_iniciar.pack(side="left")
        self.boton_detener = ttk.Button(
            botones, text="Detener", command=self.detener, state="disabled"
        )
        self.boton_detener.pack(side="left", padx=(8, 0))

        ttk.Label(marco, textvariable=self.estado_var).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(0, 6)
        )

        self.registro = scrolledtext.ScrolledText(
            marco, height=12, state="disabled", font=("Consolas", 9), wrap="word"
        )
        self.registro.grid(row=4, column=0, columnspan=2, sticky="nsew")

        self.root.after(100, self.procesar_cola)
        self.root.after(300, self.iniciar)

    def iniciar(self):
        if self.hilo is not None and self.hilo.is_alive():
            return

        servidor = self.servidor_var.get().strip()
        token = self.token_var.get().strip()
        if not servidor or not token:
            self.registrar("Completa servidor y token")
            return

        self.detener_evento.clear()
        self.boton_iniciar.config(state="disabled")
        self.boton_detener.config(state="normal")
        self.servidor_entry.config(state="disabled")
        self.token_entry.config(state="disabled")
        self.estado_var.set("Conectando...")

        self.hilo = threading.Thread(
            target=self.trabajar, args=(servidor, token), daemon=True
        )
        self.hilo.start()

    def detener(self):
        if self.hilo is not None and self.hilo.is_alive():
            self.detener_evento.set()
            self.estado_var.set("Deteniendo...")
            self.boton_detener.config(state="disabled")

    def trabajar(self, servidor, token):
        base = servidor.rstrip("/")
        headers = {"X-Agent-Token": token}
        sin_conexion = False

        try:
            while not self.detener_evento.is_set():
                try:
                    respuesta = requests.get(
                        f"{base}/api/jobs/next", headers=headers, timeout=45
                    )

                    if respuesta.status_code == 401:
                        self.registrar("Token invalido")
                        return

                    respuesta.raise_for_status()

                    if sin_conexion:
                        self.registrar("Conexion restablecida")
                        sin_conexion = False

                    if respuesta.status_code == 204:
                        self.cambiar_estado("Esperando trabajos")
                        if self.detener_evento.wait(INTERVALO):
                            break
                        continue

                    trabajo = respuesta.json()
                    self.cambiar_estado("Imprimiendo")
                    self.registrar(
                        f"Trabajo #{trabajo['id']} {trabajo['filename']}"
                    )

                    descarga = requests.get(
                        trabajo["download_url"], headers=headers, timeout=90
                    )
                    descarga.raise_for_status()

                    sufijo = Path(trabajo["filename"]).suffix or ".bin"
                    with tempfile.NamedTemporaryFile(
                        delete=False, suffix=sufijo
                    ) as temporal:
                        temporal.write(descarga.content)
                        ruta = Path(temporal.name)

                    estado, error = "printed", ""
                    try:
                        send_to_printer(ruta, "", DRY_RUN)
                        self.registrar("Enviado a la impresora")
                    except Exception as exc:  # noqa: BLE001
                        estado, error = "failed", str(exc)
                        self.registrar(f"Error: {exc}")
                    finally:
                        ruta.unlink(missing_ok=True)

                    requests.post(
                        f"{base}/api/jobs/{trabajo['id']}/status",
                        headers=headers,
                        json={"status": estado, "error": error},
                        timeout=30,
                    )

                    self.cambiar_estado("Esperando trabajos")
                    if self.detener_evento.wait(INTERVALO):
                        break

                except requests.RequestException:
                    if not sin_conexion:
                        self.registrar("Sin conexion")
                        sin_conexion = True
                    self.cambiar_estado("Reintentando")
                    if self.detener_evento.wait(5):
                        break
                except Exception as exc:  # noqa: BLE001
                    self.registrar(f"Error: {exc}")
                    if self.detener_evento.wait(5):
                        break
        finally:
            self.cola.put(("fin", None))

    def registrar(self, texto):
        self.cola.put(("log", texto))

    def cambiar_estado(self, texto):
        self.cola.put(("estado", texto))

    def procesar_cola(self):
        try:
            while True:
                tipo, valor = self.cola.get_nowait()
                if tipo == "log":
                    self.registro.config(state="normal")
                    self.registro.insert(
                        "end", f"{time.strftime('%H:%M:%S')} {valor}\n"
                    )
                    self.registro.see("end")
                    self.registro.config(state="disabled")
                elif tipo == "estado":
                    self.estado_var.set(valor)
                elif tipo == "fin":
                    self.hilo = None
                    self.boton_iniciar.config(state="normal")
                    self.boton_detener.config(state="disabled")
                    self.servidor_entry.config(state="normal")
                    self.token_entry.config(state="normal")
                    self.estado_var.set("Detenido")
        except queue.Empty:
            pass

        self.root.after(100, self.procesar_cola)

    def cerrar(self):
        self.detener_evento.set()
        self.root.destroy()


def main():
    root = tk.Tk()
    ClienteApp(root)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        archivo = Path(__file__).resolve().with_name("error.log")
        archivo.write_text(traceback.format_exc(), encoding="utf-8")
        try:
            ventana = tk.Tk()
            ventana.withdraw()
            messagebox.showerror("Error", "No se pudo abrir el cliente. Revisa error.log")
            ventana.destroy()
        except Exception:
            pass
