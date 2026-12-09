# Servidor de Impresión Remoto

Práctica de Arquitectura de Mantenimiento — **Integrante 2: Desarrollador y Encargado del Despliegue en Render**.

Servidor central en Flask que permite a los integrantes subir documentos (PDF/TXT) desde cualquier PC, ver el estado de la cola y enviar los trabajos a la impresora física del Integrante 1 mediante un agente local.

## Características

- Login con usuario y contraseña (permisos básicos).
- Subida de archivos PDF o TXT (máximo 10 MB).
- Cola con estados: en espera, imprimiendo, impreso, cancelado y fallido.
- Pausar / reanudar la cola y cancelar trabajos.
- API protegida por token para el agente de impresión.
- Agente en Python que descarga y envía los trabajos a la impresora local.
- Cliente de escritorio (Tkinter) para Windows con instalador `.bat`.

## Estructura

```
app.py              Servidor Flask + API del agente
agent.py            Agente por consola (Linux/macOS o uso avanzado)
agente_gui.pyw      Cliente de escritorio para Windows (Tkinter)
Iniciar_Cliente.bat Instala dependencias y abre el cliente en Windows
templates/          Interfaz web (login y cola)
requirements.txt    Dependencias
Procfile            Comando de arranque para Render
GUIA_EQUIPO.md      Guía de conexión y uso para los integrantes
docs/               Diagrama de arquitectura e informe técnico de una página
```

## Ejecutar localmente

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Abrir `http://localhost:5000`. Usuarios por defecto: `admin/admin123`, `cliente1/cliente123`, `cliente2/cliente123`.

Probar el agente sin impresora:

```bash
python agent.py --server http://localhost:5000 --token token-agente-123 --dry-run
```

## Cliente para Windows (PC de la impresora)

1. Descargar el repositorio y descomprimirlo.
2. Doble clic en `Iniciar_Cliente.bat`.

La primera vez crea el entorno virtual, instala las dependencias y descarga SumatraPDF portátil para imprimir los PDF; después abre la ventana del cliente y se conecta automáticamente. Requiere Python 3.10 o superior instalado con la opción **Add Python to PATH**.

## Despliegue en Render

Servidor en producción: **https://servidor-impresion-noez.onrender.com**

1. Subir el proyecto a GitHub (este repositorio).
2. En Render: **New → Web Service** y conectar el repositorio.
3. Configuración:
   - Runtime: `Python 3`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT`
   - Plan: `Free`
4. Variables de entorno:
   - `SECRET_KEY`: una cadena larga y aleatoria.
   - `AGENT_TOKEN`: token secreto que usará el agente.
   - `APP_USERS`: usuarios en formato `admin:clave,cliente1:clave,cliente2:clave`.
5. Crear el servicio y copiar la URL pública (`https://...onrender.com`).

> Si el repositorio no está conectado a la GitHub App de Render, los cambios subidos a GitHub no se despliegan solos: usar **Manual Deploy → Deploy latest commit** en el panel de Render.

> Nota: el plan gratuito de Render usa disco efímero. La cola y los archivos se reinician si el servicio se reinicia o se vuelve a desplegar. Es suficiente para la práctica, pero hay que subir los documentos de nuevo después de un reinicio.

## Documentación

La guía paso a paso para los cuatro integrantes está en [`GUIA_EQUIPO.md`](GUIA_EQUIPO.md).

En [`docs/`](docs/) están las fuentes y los entregables de arquitectura:

- Diagrama: `arquitectura.svg` (editable), con `arquitectura.png` y `arquitectura.pdf` generados.
- Informe de una página: `informe_tecnico.md` (editable) e `informe_tecnico.pdf` generado.

Para regenerar el PNG y los PDF:

```bash
pip install -r docs/requirements.txt
python docs/generar_documentos.py
```
