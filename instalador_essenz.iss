[Setup]
AppName=Essenz
AppVersion=1.0
AppPublisher=Essenz
AppPublisherURL=https://project-26517f5a-c12f-4151-828.web.app
AppSupportURL=https://project-26517f5a-c12f-4151-828.web.app
AppUpdatesURL=https://project-26517f5a-c12f-4151-828.web.app
DefaultDirName={autopf}\Essenz
DefaultGroupName=Essenz
AllowNoIcons=yes
OutputDir=instalador_output
OutputBaseFilename=Essenz_Instalador_v1.0
SetupIconFile=
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear icono en el escritorio"; GroupDescription: "Iconos adicionales:"; Flags: unchecked

[Files]
Source: "dist\MiLegado\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Essenz"; Filename: "{app}\MiLegado.exe"
Name: "{group}\Desinstalar Essenz"; Filename: "{uninstallexe}"
Name: "{commondesktop}\Essenz"; Filename: "{app}\MiLegado.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MiLegado.exe"; Description: "Abrir Essenz ahora"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"