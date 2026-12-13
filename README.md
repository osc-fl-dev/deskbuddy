# DeskBuddy

Asistente de escritorio que **lee tu pantalla** y te acompaña mientras estudiás,
jugás o mirás películas. Puede escribir burbujas, hablar y dibujar formas
temporales sobre la pantalla. **Nunca mueve el mouse ni escribe por vos**: solo
observa y sugiere.

## Funcionalidades implementadas

- Captura de pantalla **multimonitor**: todas las pantallas o una específica.
- Comparación de frames para no llamar a la IA si la pantalla no cambió.
- Overlay **click-through** con burbujas, TTS y formas temporales (`circulo`,
  `flecha`, `camino`, `rect`, `texto`) usando coordenadas normalizadas 0-1.
- **5 proveedores con visión**: DeepSeek (por defecto), OpenRouter, Gemini, Grok
  y Claude, con reintentos y backoff para `429`/errores 5xx.
- Preguntas por **texto** y por **voz** (grabación + STT con Google), con
  respuestas por burbuja y voz.
- **Atajo global** configurable, bandeja del sistema, pausa y arranque
  automático con Windows.
- **Privacidad antes de enviar**: ventana activa, proceso, URL del navegador y
  OCR contra listas negras; aviso de bloqueo con cooldown.
- **OCR con Tesseract**: detección en PATH, rutas típicas o binario incluido
  junto al ejecutable, con estado visible en Ajustes.
- **URL del navegador** por UI Automation en Chrome, Edge, Brave, Vivaldi, Opera
  y Firefox.
- **Memoria persistente** de conversación (guarda 12 mensajes y envía los
  últimos 8 como contexto), borrado manual y sugerencia automática de tono.
- **Configuración** en JSON con migración de configs viejas y **API key cifrada
  con DPAPI**.
- **Probar conexión** de API desde el consentimiento y desde Ajustes.
- **Logs rotativos** en `~/.deskbuddy.log`.
- **Diagnóstico por consola**: `py diagnose.py`, `--api` y `--voice`.
- **Empaquetado**: PyInstaller onefile sin consola, instalador Inno Setup por
  usuario, firma con `.pfx` o certificado autofirmado.
- **Tests** automatizados de formas, privacidad, URL, memoria, configuración,
  cifrado de la API key y proveedores.

## Requisitos

- Windows (probado en Windows 10/11)
- Python 3.11+ (probado con 3.14 y 3.15)
- [uv](https://docs.astral.sh/uv/) (opcional, recomendado para desarrollo)
- Tesseract para el OCR de privacidad. El instalador lo incluye; para correr
  desde el código, instalalo (la app lo detecta solo)
- Internet para las llamadas a la IA y para el STT de Google
- Una **API Key** de alguno de los proveedores soportados:
  - **DeepSeek** (por defecto, modelo `deepseek-flash` con visión; API paga y barata)
  - **OpenRouter** (varios modelos gratuitos con visión)
  - **Gemini** (Google, plan gratuito)
  - **Grok** (xAI, pago)
  - **Claude** (Anthropic, pago)

Si querés empezar sin gastar, elegí **OpenRouter** o **Gemini**: ambos tienen
modelos con visión en su plan gratuito.

## Cómo correrlo

```powershell
py -m pip install -r requirements.txt
py main.py
```

Con uv (recomendado para desarrollo):

```powershell
uv sync --group dev
uv run python main.py
```

`uv.lock` deja el entorno reproducible y `uv run` ejecuta los comandos dentro
del `.venv` sin activarlo a mano.

Las dependencias deben instalarse antes de abrir la app; sin ellas no arranca ni
pasan los tests. La primera vez aparece una ventana de consentimiento para
elegir proveedor y pegar la API Key. Todos los proveedores soportados necesitan una key. Tanto en
el consentimiento como en **Ajustes** hay un botón **Probar conexión** que hace
una llamada mínima para validar la key, el modelo y la red antes de guardar.

## Controles

- **Bandeja del sistema**: Mostrar/Ocultar, Preguntar, Pausar, Ajustes,
  **Iniciar con Windows**, Salir.
- **Atajo global** (por defecto `Ctrl+Alt+D`): abre la ventana de preguntas.
- **Preguntas por texto**: escribís y ves la respuesta en la ventana y en una
  burbuja.
- **Preguntas por voz**: botón del micrófono; graba, transcribe (Google) y
  envía la pregunta.

## Cómo funciona

1. `screen_watcher.py` captura la pantalla cada N segundos (todas las pantallas
   o una en particular, configurable).
2. Compara una versión reducida contra el frame anterior; si no cambió lo
   suficiente, no hace nada.
3. **Gate de privacidad** (`utils/security.py`) antes de enviar nada:
   - ventana activa contra la lista negra del usuario
   - **nombre del proceso** activo contra la lista negra (ej. `keepass.exe`)
   - **URL del navegador** activo (UI Automation) contra las palabras clave
   - OCR de palabras clave sensibles (Tesseract instalado y verificado)
4. Si pasa, manda el PNG (máx. 1024px de ancho) al proveedor configurado.
5. El modelo responde JSON con `hablar`, `mensaje` y `dibujar`.
6. `overlay.py` dibuja burbuja, TTS opcional y formas con expiración (2-3s).
7. Hay un cooldown para no comentar de más, reintentos con backoff ante
   `429`/errores 5xx, y un historial corto de contexto **persistente** entre
   sesiones.

### Coordenadas de dibujo

La IA devuelve coordenadas **normalizadas de 0 a 1** (relativas a la imagen),
así funcionan igual en cualquier resolución. El overlay traduce esas
coordenadas al monitor capturado. Tipos soportados: `circulo`, `flecha`,
`camino`, `rect`, `texto`.

## Privacidad

- El filtro corre **antes** de llamar a la API: si la ventana/proceso está
  bloqueado, la URL o el OCR tienen una palabra sensible, la captura no sale de
  tu PC.
- La lista negra de apps, procesos y palabras se edita en
  **Ajustes → Privacidad**.
- La **API key** se guarda cifrada con DPAPI, no en texto plano.
- Las **palabras clave** se aplican al título, a la URL del navegador y al texto
  del OCR. Podés agregar dominios (ej. `mail.google.com`) a la misma lista.
- Limitación: detectar "contenido ilegal" de forma automática no es confiable.
  Eso queda a cargo del modelo (que puede negarse) y de los controles del
  usuario.
- El **OCR** requiere el binario de Tesseract. La app lo busca en el PATH, en
  las rutas típicas de Windows y en `Tesseract-OCR` junto al ejecutable. El
  instalador generado con `build_installer.ps1` lo incluye con `eng`, `osd` y
  `spa`. Si figura como no disponible, instalalo con
  `winget install UB-Mannheim.TesseractOCR` y reiniciá la app.
- La **URL del navegador** se lee con UI Automation en Chrome, Edge, Brave,
  Vivaldi, Opera y Firefox. Probado con navegadores Chromium y con Firefox 159.
  Si un navegador no expone la barra de direcciones, el filtro sigue funcionando
  con título, proceso y OCR.

## Memoria y personalización

- En **Ajustes → Identidad y memoria** podés poner tu nombre y un perfil de tono
  (ej. "cercano, breve, con voseo"). Eso se agrega al system prompt. El botón
  **Sugerir** deduce el tono a partir de tus mensajes guardados.
- El historial corto de conversación se guarda en
  `~/.deskbuddy_memory.json` (hasta 12 mensajes) para mantener continuidad entre
  sesiones. Al modelo se le envían como contexto los últimos 8. Se puede
  desactivar o borrar con **Borrar memoria guardada**.

## Configuración

Se guarda en `~/.deskbuddy_config.json` e incluye proveedor, modelo, API key,
nombre, tono, memoria, intervalo, cooldown, monitor, atajo, idioma de voz,
listas de privacidad y toggles de voz/dibujos.

La **API key se guarda cifrada con DPAPI de Windows** (`api_key_enc`), ligada al
usuario de Windows actual. En memoria se usa normal; en disco no queda en texto
plano. Las configuraciones viejas con la key en texto plano se migran solas al
volver a guardar.

## Logs

La app escribe un log rotativo en `~/.deskbuddy.log` (máx. 512 KB, 2 backups).
`py diagnose.py` muestra la ruta y las últimas líneas. Sirve para revisar errores
de la versión empaquetada, donde no hay consola.

## Diagnóstico

Sin abrir la interfaz:

```powershell
py diagnose.py
```

Comprueba proveedor/API key, OCR de Tesseract, URL del navegador activo,
micrófono, memoria y arranque automático. Para probar la API configurada:

```powershell
py diagnose.py --api
```

Para probar la voz de verdad:

```powershell
py diagnose.py --voice
```

Graba 6 segundos, transcribe con Google y muestra el resultado.

## Estructura

```
main.py              # bootstrap, bandeja, wiring
diagnose.py          # diagnóstico por consola (OCR, micrófono, URL, config)
overlay.py           # burbujas + formas click-through (multimonitor)
screen_watcher.py    # captura, diff, privacidad, llamadas a IA
speaker.py           # TTS en hilo aparte
hotkey.py            # atajo global (pynput)
voice.py             # grabación + transcripción (STT)
workers.py           # hilos de preguntas, voz y prueba de conexión
config.py            # configuración persistente + proveedores
providers/           # deepseek, openrouter, gemini, grok, anthropic
utils/security.py    # PrivacyGate (ventana + proceso + URL + OCR)
utils/browser_url.py # lectura de la URL del navegador (Chromium/Firefox)
utils/shapes.py      # normalización de formas devueltas por la IA
utils/memory.py      # memoria persistente + sugerencia de tono
utils/secret.py      # cifrado de la API key con DPAPI
utils/logging_setup.py # log rotativo en ~/.deskbuddy.log
utils/autostart.py   # arranque automático con Windows
ui/                  # consentimiento, ajustes, ventana de preguntas
tests/               # shapes, privacidad, URL, memoria, config, secret y proveedores
pyproject.toml       # dependencias, Ruff, pytest y cobertura
uv.lock              # lockfile reproducible de uv
.github/             # CI, CodeQL y Dependabot
deskbuddy.spec       # empaquetado PyInstaller
build.ps1            # script de build del .exe (con firma opcional)
sign.ps1             # firma digital con .pfx o certificado autofirmado
installer.iss        # instalador para Inno Setup
build_installer.ps1  # script para generar el instalador
```

## Tests y calidad

```powershell
uv sync --group dev
uv run pytest
```

Alternativa con pip:

```powershell
py -m pip install -r requirements-dev.txt
py -m pytest -q
```

`pytest` genera cobertura en `coverage.xml` y la muestra en consola. La
configuración de Ruff, pytest y cobertura vive en `pyproject.toml`.

Comandos útiles:

```powershell
uv run ruff check .
uv run ruff format .
uv run bandit -r . -x ./tests,./build,./dist,./.venv -ll
uv run pip-audit
```

Actualmente pasan **94 tests** (shapes, privacidad, URL, memoria, configuración,
cifrado de la API key, proveedores, arranque automático, logs y detección de
Tesseract). La cobertura global ronda el **35%**; no hay umbral que bloquee el
CI. En esta máquina también se validaron el build con PyInstaller, la generación
del instalador con Inno Setup y el OCR real con Tesseract 5.4
(`py diagnose.py`). En una máquina nueva conviene repetir `py diagnose.py` y
`build.ps1`.

## CI y seguridad

Los workflows están en `.github/workflows/`:

- `ci.yml`: en cada push y pull request corre Ruff, pytest con cobertura,
  Bandit, `pip-audit` sobre las dependencias resueltas y Gitleaks.
- `codeql.yml`: análisis estático de CodeQL para Python en push, pull request y
  una vez por semana.
- `dependabot.yml`: actualizaciones semanales de dependencias de Python y de
  GitHub Actions.

Las actions están fijadas por commit SHA. `pip-audit` cubre vulnerabilidades
conocidas en dependencias y Gitleaks evita subir credenciales; ninguna de las
dos garantiza que un paquete sea seguro por sí solo.

## Empaquetado

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

El ejecutable queda en `dist\DeskBuddy.exe`. El menú de la bandeja incluye
**Iniciar con Windows** (registro `HKCU\...\Run`, no requiere admin).

Para firmar el ejecutable con un certificado real (`.pfx`):

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1 -Sign -PfxPath C:\ruta\cert.pfx
```

También se puede firmar después, sin recompilar:

```powershell
powershell -ExecutionPolicy Bypass -File sign.ps1 -ExePath dist\DeskBuddy.exe -PfxPath C:\ruta\cert.pfx
```

Para probar el flujo de firma sin comprar un certificado:

```powershell
powershell -ExecutionPolicy Bypass -File sign.ps1 -SelfSigned -NoTimestamp
```

Ese modo crea un certificado **autofirmado** `CN=DeskBuddy Dev` en
`Cert:\CurrentUser\My`. La firma queda aplicada, pero Windows la marca como no
confiable (`UnknownError`) porque la raíz no está en el almacén de confianza.
Sirve para validar el pipeline, no para distribución: para evitar advertencias de
SmartScreen hace falta un certificado OV/EV emitido por una CA.

Para generar además un instalador (requiere [Inno Setup 6](https://jrsoftware.org/isdl.php)):

```powershell
powershell -ExecutionPolicy Bypass -File build_installer.ps1
```

El instalador queda en `dist\DeskBuddy-Setup.exe`.

`build_installer.ps1` detecta Tesseract en el PATH o en las rutas típicas y lo
copia a `dist\Tesseract-OCR` para incluirlo en el instalador, junto con
`spa.traineddata` (lo descarga si falta). Podés indicar otra ruta con
`-TesseractPath` u omitirlo con `-SkipTesseract`. Sin Tesseract el instalador se
genera igual, pero el OCR queda deshabilitado hasta instalarlo.

```powershell
powershell -ExecutionPolicy Bypass -File build_installer.ps1 -TesseractPath "C:\Program Files\Tesseract-OCR"
powershell -ExecutionPolicy Bypass -File build_installer.ps1 -SkipTesseract
```

Al ejecutar `build.ps1` se genera `dist\DeskBuddy.exe` (~89 MB). Tras correr
`build_installer.ps1` queda `dist\DeskBuddy-Setup.exe`; sin Tesseract ronda los
90 MB y con Tesseract incluido queda en ~132 MB, porque el binario y sus DLLs
suman ~176 MB antes de comprimir. Los artefactos no se versionan en el repo; hay
que regenerarlos en cada máquina. El `deskbuddy.spec` incluye las DLLs de
`uiautomation`, necesarias para leer la URL del navegador en el ejecutable
empaquetado. Tesseract y los datos de idioma se distribuyen bajo Apache 2.0.

El instalador es por usuario (`PrivilegesRequired=lowest`), así no necesita
permisos de administrador.

## Pendiente / próximos pasos

1. **Certificado de firma real**: el pipeline de firma y el instalador ya están
   implementados y probados con un certificado autofirmado. Falta comprar/emitir
   un certificado OV/EV y volver a firmar `DeskBuddy.exe` y
   `DeskBuddy-Setup.exe` para que SmartScreen deje de advertir.
2. **Prueba conversacional real por micrófono**: el pipeline de voz quedó
   verificado (micrófono, grabación y STT con audio generado por TTS). Para
   cerrarlo, ejecutá `py diagnose.py --voice` y hablá cuando lo indique.
3. **Configurar la API key**: el proveedor por defecto es DeepSeek y todavía no
   hay key guardada. Pegala en Ajustes y usá **Probar conexión** para validarla.
4. **Probar el instalador en una PC limpia** sin Python ni dependencias, para
   confirmar que el onefile arranca y que el Tesseract incluido y la red se
   detectan bien.
