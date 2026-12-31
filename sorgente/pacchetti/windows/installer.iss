; Installer di Vigila Backup (Inno Setup 6). Uso: ISCC /DVersione=0.2.0-beta.1 pacchetti\windows\installer.iss
#ifndef Versione
  #error Manca /DVersione=
#endif
#define Nome "Vigila Backup"

[Setup]
AppId={{6E0B6C0E-6B0B-4B7E-9B5C-6F1D8F0C2A41}
AppName={#Nome}
AppVersion={#Versione}
AppVerName={#Nome} {#Versione} BETA
AppPublisher=wolmuti
AppPublisherURL=https://wolmuti.com
AppSupportURL=https://wolmuti.com
AppContact=support@wolmuti.com
AppCopyright=© 2026 wolmuti
DefaultDirName={autopf}\{#Nome}
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
SourceDir=..\..
OutputDir=dist\uscita
OutputBaseFilename=VigilaBackup_{#Versione}_x64-setup
SetupIconFile=pacchetti\icone\icona.ico
UninstallDisplayIcon={app}\vigila.exe
UninstallDisplayName={#Nome} BETA by wolmuti
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
CloseApplications=no

[Languages]
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"; LicenseFile: "dist\legal\CONDIZIONI-IT.txt"
Name: "en"; MessagesFile: "compiler:Default.isl"; LicenseFile: "dist\legal\CONDITIONS-EN.txt"

[Messages]
it.SetupWindowTitle=Installazione di %1 BETA · by wolmuti
en.SetupWindowTitle=Setup - %1 BETA · by wolmuti

[CustomMessages]
it.Avvio=Avvio di Vigila Backup…
en.Avvio=Starting Vigila Backup…
it.Apri=Apri Vigila Backup nel browser
en.Apri=Open Vigila Backup in the browser
it.Togli=Vuoi eliminare anche configurazione, password e storico delle mail?%n%nScegli No per conservarli: li ritroverai se reinstalli Vigila Backup.
en.Togli=Do you also want to delete configuration, passwords and mail history?%n%nChoose No to keep them: you will find them again if you reinstall Vigila Backup.

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\vigila\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "pacchetti\windows\attivita.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "legal\LICENZA-LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD-PARTY.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#Nome}"; Filename: "http://localhost:8420/"; IconFilename: "{app}\vigila.exe"
Name: "{autodesktop}\{#Nome}"; Filename: "http://localhost:8420/"; IconFilename: "{app}\vigila.exe"

[Run]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\attivita.ps1"" -Azione Attiva"; StatusMsg: "{cm:Avvio}"; Flags: runhidden
Filename: "http://localhost:8420/"; Description: "{cm:Apri}"; Flags: postinstall shellexec nowait skipifsilent

[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\attivita.ps1"" -Azione Togli"; Flags: runhidden; RunOnceId: "Attivita"

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  R: Integer;
begin
  { Aggiornamento: ferma la versione in funzione prima di sostituire i file. }
  Exec(ExpandConstant('{sys}\schtasks.exe'), '/End /TN "Vigila Backup"', '', SW_HIDE, ewWaitUntilTerminated, R);
  Sleep(2000);
  Result := '';
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
var
  Dati: String;
begin
  Dati := ExpandConstant('{commonappdata}\Vigila Backup');
  if (Step = usPostUninstall) and DirExists(Dati) and not UninstallSilent then
    if MsgBox(CustomMessage('Togli'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(Dati, True, True, True);
end;
