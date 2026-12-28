[Setup]
AppId={{8F3C1B7A-52D4-4E0B-9C61-7A2E5D94B1F3}
AppName=VEYRA
AppVersion=1.0.0
AppPublisher=Yumeth Wijesooriya
AppPublisherURL=https://github.com/yumethwijesooriya
DefaultDirName={autopf}\VEYRA
DisableProgramGroupPage=yes
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=output
OutputBaseFilename=VEYRA-Setup-1.0.0
SetupIconFile=..\app\assets\logo.ico
UninstallDisplayIcon={app}\VEYRA.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\VEYRA\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\VEYRA"; Filename: "{app}\VEYRA.exe"; AppUserModelID: "YumethWijesooriya.VEYRA"
Name: "{autodesktop}\VEYRA"; Filename: "{app}\VEYRA.exe"; AppUserModelID: "YumethWijesooriya.VEYRA"; Tasks: desktopicon

[Registry]
; startup entry is created by the app; remove it (and the old name) cleanly
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "VEYRA"; Flags: uninsdeletevalue dontcreatekey
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "ActivityTracker"; Flags: deletevalue dontcreatekey

[Run]
Filename: "{app}\VEYRA.exe"; Description: "Open VEYRA"; Flags: nowait postinstall skipifsilent
