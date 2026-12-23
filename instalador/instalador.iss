#define Nome "Editor de Vídeo"
#define Programa "EditorDeVideo.exe"

[Setup]
AppId={{3C0E9A54-7D1B-4F0E-8E52-B6A1D94F7C23}
AppName={#Nome}
AppVersion={#Versao}
AppPublisher=wrkcoronel
DefaultDirName={autopf}\Editor de Video
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#Programa}
UninstallDisplayName={#Nome}
SetupIconFile=..\icones\programa.ico
OutputDir=..\dist
OutputBaseFilename=Editor-de-Video-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\EditorDeVideo\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#Nome}"; Filename: "{app}\{#Programa}"
Name: "{autodesktop}\{#Nome}"; Filename: "{app}\{#Programa}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#Programa}"; Description: "{cm:LaunchProgram,{#Nome}}"; Flags: nowait postinstall skipifsilent
