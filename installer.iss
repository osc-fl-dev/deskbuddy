; Instalador para DeskBuddy (Inno Setup 6+).
; 1) Generá el ejecutable con: powershell -ExecutionPolicy Bypass -File build.ps1
; 2) Compilá este archivo con Inno Setup: ISCC.exe installer.iss
;    (o abrí installer.iss en el IDE de Inno Setup y presioná Build)

#define AppName "DeskBuddy"
#define AppVersion "1.0"
#define AppExe "DeskBuddy.exe"

#ifndef BundleTesseract
  #define BundleTesseract 0
#endif

[Setup]
AppId={{8F3C2B1A-6E4D-4A7B-9C2E-0D15CB0DD001}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=DeskBuddy
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=DeskBuddy-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#AppExe}

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion
#if BundleTesseract
Source: "dist\Tesseract-OCR\*"; DestDir: "{app}\Tesseract-OCR"; Flags: ignoreversion recursesubdirs createallsubdirs
#endif

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Ejecutar {#AppName}"; Flags: nowait postinstall skipifsilent
