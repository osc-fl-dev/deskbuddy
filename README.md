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
- **OCR con Tesseract**: detección automática en PATH y rutas típicas, con
  estado visible en Ajustes.
- **URL del navegador** por UI Automation en Chrome, Edge, Brave, Vivaldi, Opera
  y Firefox.
- **Memoria persistente** de conversación (12 mensajes), borrado manual y
  sugerencia automática de tono.
- **Configuración** en JSON con migración de configs viejas y **API key cifrada
  con DPAPI**.
- **Probar conexión** de API desde el consentimiento y desde Ajustes.
- **Logs rotativos** en `~/.deskbuddy.log`.
- **Diagnóstico por consola**: `py diagnose.py`, `--api` y `--voice`.
- **Empaquetado**: PyInstaller onefile sin consola, instalador Inno Setup por
  usuario, firma con `.pfx` o certificado autofirmado.
- **Tests** automatizados de formas, privacidad, URL, memoria, configuración y
  proveedores.

## Requisitos

- Windows (probado en Windows 10/11)
- Python 3.11+ (probado con 3.14)
- Tesseract instalado para el OCR de privacidad (la app lo detecta solo)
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

La primera vez aparece una ventana de consentimiento para elegir proveedor y
pegar la API Key. Todos los proveedores soportados necesitan una key. Tanto en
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
- El **OCR** requiere el binario de Tesseract. La app lo busca en el PATH y en
  las rutas típicas de Windows, y muestra su estado en
  **Ajustes → Privacidad**. En esta máquina ya quedó instalado a nivel usuario
  (`%LOCALAPPDATA%\Programs\Tesseract-OCR`) y verificado.
- La **URL del navegador** se lee con UI Automation en Chrome, Edge, Brave,
  Vivaldi, Opera y Firefox. Probado con navegadores Chromium y con Firefox 159.
  Si un navegador no expone la barra de direcciones, el filtro sigue funcionando
  con título, proceso y OCR.

## Memoria y personalización

- En **Ajustes → Identidad y memoria** podés poner tu nombre y un perfil de tono
  (ej. "cercano, breve, con voseo"). Eso se agrega al system prompt. El botón
  **Sugerir** deduce el tono a partir de tus mensajes guardados.
- El historial corto de conversación se guarda en
  `~/.deskbuddy_memory.json` para mantener continuidad entre sesiones. Se puede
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
deskbuddy.spec       # empaquetado PyInstaller
build.ps1            # script de build del .exe (con firma opcional)
sign.ps1             # firma digital con .pfx o certificado autofirmado
installer.iss        # instalador para Inno Setup
build_installer.ps1  # script para generar el instalador
```

## Tests

```powershell
py -m pip install -r requirements-dev.txt
py -m pytest -q
```

Actualmente pasan **39 tests** (shapes, privacidad, URL, memoria, configuración y
proveedores). También se verificó el build con PyInstaller, el OCR real con
Tesseract, la lectura de URL en Chromium/Firefox y la instalación/desinstalación
del instalador.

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

En esta máquina ya se generaron y firmaron (con el certificado autofirmado de
prueba) ambos artefactos:

- `dist\DeskBuddy.exe` (~89 MB)
- `dist\DeskBuddy-Setup.exe` (~90 MB)

El instalador es por usuario (`PrivilegesRequired=lowest`), así no necesita
permisos de administrador. Se probó una instalación silenciosa en una carpeta
temporal y la desinstalación, ambas con código de salida 0.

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
4. **Tesseract para distribución**: en esta máquina quedó instalado a nivel
   usuario, pero el instalador todavía no incluye el binario. Falta empaquetarlo
   o instalarlo automáticamente para que el OCR funcione en equipos limpios.
5. **Probar el instalador en una PC limpia** sin Python ni dependencias, para
   confirmar que el onefile arranca y que Tesseract/red se detectan bien.
