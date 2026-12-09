# Guía del equipo — Servidor de Impresión

Esta guía explica cómo conectarse y usar el servidor desplegado en Render.

## 1. Datos de acceso

| Dato | Valor |
|---|---|
| URL pública | `https://servidor-impresion-noez.onrender.com` |
| Usuario administrador | `admin` / `admin123` |
| Cliente remoto 1 (Integrante 3) | `cliente1` / `cliente123` |
| Cliente remoto 2 (Integrante 4) | `cliente2` / `cliente123` |
| Token del agente (Integrante 1) | `token-agente-123` |

> El administrador (Integrante 2) debe reemplazar estos valores por unos propios en Render antes de la entrega. Se configuran en **Environment → Environment Variables** con los nombres `APP_USERS` y `AGENT_TOKEN`.

> La primera vez que se abre la URL, el plan gratuito de Render puede tardar hasta 1 minuto en despertar el servicio. Esperar y recargar.

## 2. Integrante 1 — PC con la impresora física

### Requisitos

- Windows 10 u 11.
- Python 3.10 o superior instalado, marcando **Add Python to PATH** durante la instalación.
- Impresora instalada y configurada como predeterminada en Windows.
- El equipo encendido y con internet durante la práctica.

### Inicio rápido

1. Descargar el repositorio (botón **Code → Download ZIP**) y descomprimirlo.

2. Hacer doble clic en `Iniciar_Cliente.bat`.

   - La primera vez crea el entorno virtual, instala las dependencias y puede tardar 1-2 minutos.
   - Al terminar se abre la ventana **Cliente de impresion** y se conecta sola al servidor.

3. En la ventana debe aparecer `Estado: Esperando trabajos`. No hay que escribir nada: la URL y el token ya vienen configurados.

4. Cuando un cliente suba un documento, el registro mostrará el trabajo y `Enviado a la impresora`. La hoja debe salir por la impresora predeterminada.

5. Dejar la ventana abierta durante toda la demo. El botón **Detener** pausa el cliente y **Iniciar** lo vuelve a conectar.

### Si no imprime

- Verificar que la impresora esté instalada y marcada como predeterminada en Windows.
- Revisar el registro de la ventana: si dice `Token invalido`, el token no coincide con Render.
- Si dice `Sin conexion`, esperar: el plan gratuito de Render puede tardar hasta 1 minuto en despertar.
- Si la ventana no abre, revisar el archivo `error.log` en la misma carpeta.

### Uso por consola (Linux/macOS o prueba sin impresora)

```bash
python agent.py --server https://servidor-impresion-noez.onrender.com --token token-agente-123 --dry-run
```

Para imprimir de verdad:

**Windows** (usa la impresora predeterminada):

```bash
python agent.py --server https://servidor-impresion-noez.onrender.com --token token-agente-123
```

**Linux/macOS** (indicar el nombre exacto de la impresora):

```bash
python agent.py --server https://servidor-impresion-noez.onrender.com --token token-agente-123 --printer "Nombre de la impresora"
```

Para ver el nombre en Linux: `lpstat -p -d`.

### Recomendaciones para la demo

- Dejar la ventana del cliente abierta y visible (sirve como evidencia en el video).
- Tener la impresora configurada como predeterminada en Windows, con papel y tinta.
- Si Render "duerme" el servicio, la primera consulta puede tardar ~30–60 segundos; luego se normaliza.
- Capturas que debe entregar al Integrante 4:
  1. IP fija del equipo (`ipconfig` / configuración de red).
  2. Impresora instalada y compartida.
  3. Cola de impresión con un trabajo en espera o pausado.
  4. Ventana del cliente mostrando un trabajo enviado a la impresora.

## 3. Integrantes 3 y 4 — Clientes remotos

1. Abrir la URL pública en el navegador.
2. Iniciar sesión con `cliente1` (Integrante 3) o `cliente2` (Integrante 4).
3. En **Subir documento**, seleccionar un PDF o TXT y pulsar **Enviar a la cola**.
4. La tabla se actualiza sola cada 8 segundos. Estados posibles:

   | Estado | Significado |
   |---|---|
   | En espera | El trabajo está en la cola, aún no lo toma el agente. |
   | Pausado | La cola está pausada; el agente no recoge trabajos. |
   | Imprimiendo | El agente ya descargó el archivo y lo envió a la impresora. |
   | Impreso | El agente confirmó el envío. |
   | Cancelado | Un usuario o el administrador canceló el trabajo. |
   | Fallido | Hubo un error al imprimir (ver el mensaje debajo del archivo). |

5. **Pausar / reanudar la cola:** botón dentro del panel **Cola de impresión**. Mientras está pausada aparece un aviso amarillo y los trabajos pendientes se muestran como **Pausado**.
6. **Cancelar un trabajo:** botón **Cancelar** en la fila del trabajo. Cada usuario puede cancelar sus propios trabajos; `admin` puede cancelar cualquiera.

### Prueba de acceso no autorizado (Integrante 3)

1. Abrir una ventana de incógnito.
2. Entrar a la URL: el servidor redirige al login.
3. Intentar subir un archivo sin sesión: el servidor también redirige al login.
4. Capturar la pantalla del login/bloqueo para el informe.

### Evidencias de cliente (Integrantes 3 y 4)

- Captura del formulario con el archivo seleccionado y el mensaje de confirmación.
- Captura de la cola mostrando el trabajo en espera / imprimiendo / impreso.
- Captura del intento sin permisos (solo Integrante 3).
- Video de 1 minuto: enviar el documento y mostrar la impresora imprimiendo (coordinar con el Integrante 1).

## 4. Integrante 2 — Administración y despliegue

### Desplegar en Render (si hay que recrearlo)

1. Entrar a [render.com](https://render.com) con la cuenta de GitHub.
2. **New → Web Service** y seleccionar el repositorio `servidor-impresion`.
3. Configurar:

   | Campo | Valor |
   |---|---|
   | Name | `servidor-impresion` |
   | Language | `Python 3` |
   | Branch | `main` |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `gunicorn app:app --bind 0.0.0.0:$PORT` |
   | Instance Type | `Free` |

4. En **Environment Variables** agregar:

   | Variable | Ejemplo | Uso |
   |---|---|---|
   | `SECRET_KEY` | cadena larga aleatoria | Firma de las sesiones. |
   | `AGENT_TOKEN` | `token-agente-123` | Autenticación del agente. |
   | `APP_USERS` | `admin:clave123,cliente1:clave123,cliente2:clave123` | Usuarios y contraseñas. |

5. **Create Web Service**. Esperar el estado `Live` y copiar la URL.

   > Si el repositorio no está enlazado con la GitHub App de Render, los nuevos commits no se despliegan automáticamente. En ese caso usar **Manual Deploy → Deploy latest commit** en el panel del servicio.
6. Compartir la URL y las credenciales con el equipo (actualizar esta guía).
7. Capturas para el informe:
   - Panel de Render con el servicio en estado **Live**.
   - Pestaña **Logs** mostrando peticiones (`GET / 200`, `GET /api/jobs/next 204`, etc.).
   - URL pública generada.

### API del agente (referencia)

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/jobs/next` | Devuelve el siguiente trabajo o `204` si no hay. |
| `GET` | `/api/jobs/<id>/download` | Descarga el archivo del trabajo. |
| `POST` | `/api/jobs/<id>/status` | Reporta `printed` o `failed`. |

Todas requieren el encabezado `X-Agent-Token: <AGENT_TOKEN>`.

## 5. Problemas comunes

| Problema | Solución |
|---|---|
| El agente muestra `Token de agente invalido` | El `--token` no coincide con `AGENT_TOKEN` en Render. Corregir y reiniciar el agente. |
| La página tarda en cargar | El servicio gratuito estaba dormido; esperar y recargar. |
| El trabajo queda en **En espera** | Verificar que la cola no esté pausada y que el agente esté corriendo. |
| El trabajo queda en **Imprimiendo** y no sale | El agente se cerró o la impresora falló. Revisar la consola; el administrador puede **Reintentar** si queda **Fallido**. |
| En Windows no imprime | La impresora debe ser la predeterminada y el PDF debe abrirse con un programa que soporte la acción *Imprimir* (Edge, Acrobat). |
| `Solo se permiten archivos PDF o TXT` | Convertir el documento a PDF antes de subirlo. |
| La cola se vació después de un rato | Render gratuito reinicia el disco; volver a subir los documentos durante la demo. |
| Error 413 | El archivo supera los 10 MB; comprimirlo o reducirlo. |

## 6. Lista de evidencias para el informe

- [ ] URL pública y captura del panel de Render en **Live**.
- [ ] Captura de logs de Render.
- [ ] Captura del login y de la cola desde cada cliente.
- [ ] Captura del bloqueo de acceso sin sesión.
- [ ] Captura de la consola del agente recibiendo un trabajo.
- [ ] Captura de la impresora física imprimiendo.
- [ ] Hoja de pruebas con latencia/observaciones (Integrante 3).
- [ ] Video continuo de 1 minuto (envío web → impresión física).
