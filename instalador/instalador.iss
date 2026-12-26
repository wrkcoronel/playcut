#define Nome "Playcut"
#define Programa "Playcut.exe"

[Setup]
AppId={{3C0E9A54-7D1B-4F0E-8E52-B6A1D94F7C23}
AppName={#Nome}
AppVersion={#Versao}
AppPublisher=wrkcoronel
DefaultDirName={autopf}\Playcut
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#Programa}
UninstallDisplayName={#Nome}
SetupIconFile=..\icones\programa.ico
OutputDir=..\dist
OutputBaseFilename=Playcut-Setup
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
Source: "..\dist\Playcut\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Registry]
Root: HKCU; Subkey: "Software\wrkcoronel\Playcut"; Flags: dontcreatekey uninsdeletekey

[Icons]
Name: "{autoprograms}\{#Nome}"; Filename: "{app}\{#Programa}"
Name: "{autodesktop}\{#Nome}"; Filename: "{app}\{#Programa}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#Programa}"; Description: "{cm:LaunchProgram,{#Nome}}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#Programa}"; Flags: nowait; Check: DeveAbrir

[Code]
{ O Playcut passa /ABRIR=1 quando se atualiza sozinho, para voltar aberto. }
function DeveAbrir: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:ABRIR|0}') = '1');
end;
