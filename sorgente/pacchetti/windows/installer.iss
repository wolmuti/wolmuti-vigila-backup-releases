; Installer per Windows (Inno Setup 6). Uso: ISCC /DVersione=X.Y.Z-beta.N /DProcessore=x64 pacchetti\windows\installer.iss
#ifndef Versione
  #error Manca /DVersione=
#endif
#ifndef Processore
  #error Manca /DProcessore= (x64 oppure arm64)
#endif
#ifndef Cartella
  #define Cartella "dist\vigila"
#endif
#define Chip Processore == "x64" ? "Intel / AMD (x64)" : "ARM (ARM64)"
#if Processore == "x64"
  #define Adatto "x64os"
#else
  #define Adatto "arm64"
#endif
#define Nome "Wolmuti Vigila Backup"

[Setup]
AppId={{6E0B6C0E-6B0B-4B7E-9B5C-6F1D8F0C2A41}
AppName={#Nome}
AppVersion={#Versione}
AppVerName={#Nome} {#Versione} BETA
AppPublisher=wolmuti
AppPublisherURL=https://wolmuti.com
AppSupportURL=https://wolmuti.com
AppContact=support@wolmuti.com
AppCopyright=© 2026 Fly System di Toto Alex – wolmuti
DefaultDirName={autopf}\{#Nome}
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=admin
ArchitecturesAllowed={#Adatto}
ArchitecturesInstallIn64BitMode={#Adatto}
MinVersion=10.0.17763
SourceDir=..\..
OutputDir=dist\uscita
OutputBaseFilename=WolmutiVigilaBackup_{#Versione}_Windows_{#Processore}_setup
SetupIconFile=pacchetti\icone\icona.ico
UninstallDisplayIcon={app}\vigila.exe
UninstallDisplayName={#Nome} BETA
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
; chi aggiorna dalla 0.2.0 tiene la cartella che ha già
UsePreviousAppDir=yes
CloseApplications=no

[Languages]
; la prima è usata quando la lingua del computer non c'è / the first one is used when the computer's language is missing
Name: "en"; MessagesFile: "compiler:Default.isl"; LicenseFile: "dist\legal\CONDITIONS-EN.txt"
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"; LicenseFile: "dist\legal\CONDIZIONI-IT.txt"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"; LicenseFile: "dist\legal\CONDITIONS-FR.txt"
Name: "pt"; MessagesFile: "compiler:Languages\Portuguese.isl"; LicenseFile: "dist\legal\CONDICOES-PT.txt"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"; LicenseFile: "dist\legal\CONDICIONES-ES.txt"

[Messages]
en.SetupWindowTitle=Setup - %1 BETA
en.WindowsVersionNotSupported=This file needs Windows 10 (1809), Server 2019 or later on a computer with a {#Chip} processor. You can find the one for your computer on wolmuti.com.
it.SetupWindowTitle=Installazione di %1 BETA
it.WindowsVersionNotSupported=Questo file richiede Windows 10 (1809), Server 2019 o successivi e un processore {#Chip}. Su wolmuti.com trovi quello adatto al tuo computer.
fr.SetupWindowTitle=Installation de %1 BETA
fr.WindowsVersionNotSupported=Ce fichier demande Windows 10 (1809), Server 2019 ou ultérieur et un processeur {#Chip}. Vous trouverez sur wolmuti.com celui qui convient à votre ordinateur.
pt.SetupWindowTitle=Instalação de %1 BETA
pt.WindowsVersionNotSupported=Este ficheiro precisa do Windows 10 (1809), Server 2019 ou posterior e de um processador {#Chip}. Em wolmuti.com encontra o adequado ao seu computador.
es.SetupWindowTitle=Instalación de %1 BETA
es.WindowsVersionNotSupported=Este archivo necesita Windows 10 (1809), Server 2019 o posterior y un procesador {#Chip}. En wolmuti.com encuentras el adecuado para tu ordenador.

[CustomMessages]
en.Avvio=Starting Wolmuti Vigila Backup…
en.Apri=Open Wolmuti Vigila Backup in the browser
en.Togli=Do you also want to delete configuration, passwords and mail history?%n%nChoose No to keep them: you will find them again if you reinstall the program.
en.Ripristinata=The new version did not start, so the previous one was put back. Your data are safe.%n%nTry again later or write to support@wolmuti.com.
en.Ferma=The program was installed but does not answer yet. Your data are safe.%n%nRestart the computer. If it still does not work write to support@wolmuti.com.
en.NonPronta=The version in use could not be set aside, so nothing was changed. Close the program and try again.
it.Avvio=Avvio di Wolmuti Vigila Backup…
it.Apri=Apri Wolmuti Vigila Backup nel browser
it.Togli=Vuoi eliminare anche configurazione, password e storico delle mail?%n%nScegli No per conservarli: li ritroverai se reinstalli il programma.
it.Ripristinata=La nuova versione non è partita, quindi è tornata quella di prima. I tuoi dati sono al sicuro.%n%nRiprova più tardi o scrivi a support@wolmuti.com.
it.Ferma=Il programma è installato ma non risponde ancora. I tuoi dati sono al sicuro.%n%nRiavvia il computer. Se non funziona ancora scrivi a support@wolmuti.com.
it.NonPronta=Non è stato possibile mettere da parte la versione in uso, quindi non è cambiato nulla. Chiudi il programma e riprova.
fr.Avvio=Démarrage de Wolmuti Vigila Backup…
fr.Apri=Ouvrir Wolmuti Vigila Backup dans le navigateur
fr.Togli=Voulez-vous supprimer aussi la configuration, les mots de passe et l'historique des mails ?%n%nChoisissez Non pour les conserver : vous les retrouverez si vous réinstallez le programme.
fr.Ripristinata=La nouvelle version n'a pas démarré, la précédente a donc été remise. Vos données sont en sécurité.%n%nRéessayez plus tard ou écrivez à support@wolmuti.com.
fr.Ferma=Le programme est installé mais ne répond pas encore. Vos données sont en sécurité.%n%nRedémarrez l'ordinateur. Si cela ne fonctionne toujours pas, écrivez à support@wolmuti.com.
fr.NonPronta=La version utilisée n'a pas pu être mise de côté, rien n'a donc été modifié. Fermez le programme et réessayez.
pt.Avvio=A iniciar o Wolmuti Vigila Backup…
pt.Apri=Abrir o Wolmuti Vigila Backup no navegador
pt.Togli=Quer eliminar também a configuração, as palavras-passe e o histórico dos e-mails?%n%nEscolha Não para os conservar: volta a encontrá-los se reinstalar o programa.
pt.Ripristinata=A nova versão não arrancou, por isso foi reposta a anterior. Os seus dados estão seguros.%n%nTente mais tarde ou escreva para support@wolmuti.com.
pt.Ferma=O programa está instalado mas ainda não responde. Os seus dados estão seguros.%n%nReinicie o computador. Se continuar sem funcionar, escreva para support@wolmuti.com.
pt.NonPronta=Não foi possível guardar à parte a versão em uso, por isso nada foi alterado. Feche o programa e tente de novo.
es.Avvio=Iniciando Wolmuti Vigila Backup…
es.Apri=Abrir Wolmuti Vigila Backup en el navegador
es.Togli=¿Quieres eliminar también la configuración, las contraseñas y el historial de correos?%n%nElige No para conservarlos: los encontrarás de nuevo si reinstalas el programa.
es.Ripristinata=La nueva versión no ha arrancado, así que ha vuelto la anterior. Tus datos están a salvo.%n%nInténtalo más tarde o escribe a support@wolmuti.com.
es.Ferma=El programa está instalado pero todavía no responde. Tus datos están a salvo.%n%nReinicia el ordenador. Si sigue sin funcionar, escribe a support@wolmuti.com.
es.NonPronta=No se ha podido apartar la versión en uso, así que no se ha cambiado nada. Cierra el programa e inténtalo de nuevo.

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
; nomi usati fino alla 0.2.0
Type: files; Name: "{autoprograms}\Vigila Backup.url"
Type: files; Name: "{autodesktop}\Vigila Backup.url"

[Files]
Source: "{#Cartella}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "pacchetti\windows\attivita.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "legal\LICENZA-LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD-PARTY.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#Nome}"; Filename: "http://localhost:8420/"; IconFilename: "{app}\vigila.exe"
Name: "{autodesktop}\{#Nome}"; Filename: "http://localhost:8420/"; IconFilename: "{app}\vigila.exe"

[Run]
Filename: "http://localhost:8420/"; Description: "{cm:Apri}"; Flags: postinstall shellexec nowait skipifsilent

[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\attivita.ps1"" -Azione Togli"; Flags: runhidden; RunOnceId: "Attivita"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\precedente"

[Code]
const
  Voce = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6E0B6C0E-6B0B-4B7E-9B5C-6F1D8F0C2A41}_is1';
var
  VecchioNome, VecchiaVersione: String;
  Esito: Integer;

function Attivita(Script, Azione: String): Integer;
begin
  if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'), '-NoProfile -ExecutionPolicy Bypass -File "' + Script
      + '" -Azione ' + Azione + ' -App "' + ExpandConstant('{app}') + '"', '', SW_HIDE, ewWaitUntilTerminated, Result) then
    Result := 1;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  { Aggiornamento: ferma la versione in funzione e la tiene da parte prima di sostituire i file. }
  Result := '';
  RegQueryStringValue(HKLM64, Voce, 'DisplayName', VecchioNome);
  RegQueryStringValue(HKLM64, Voce, 'DisplayVersion', VecchiaVersione);
  ExtractTemporaryFile('attivita.ps1');
  if Attivita(ExpandConstant('{tmp}\attivita.ps1'), 'Prepara') <> 0 then
    Result := CustomMessage('NonPronta');
end;

procedure CurStepChanged(Step: TSetupStep);
begin
  if Step = ssPostInstall then
  begin
    WizardForm.StatusLabel.Caption := CustomMessage('Avvio');
    Esito := Attivita(ExpandConstant('{app}\attivita.ps1'), 'Attiva');
    Log(Format('Attivazione: %d', [Esito]));
    if Esito = 3 then
      SuppressibleMsgBox(CustomMessage('Ripristinata'), mbError, MB_OK, IDOK)
    else if Esito <> 0 then
      SuppressibleMsgBox(CustomMessage('Ferma'), mbError, MB_OK, IDOK);
  end;
  if (Step = ssDone) and (Esito = 3) and (VecchiaVersione <> '') then
  begin
    RegWriteStringValue(HKLM64, Voce, 'DisplayName', VecchioNome);
    RegWriteStringValue(HKLM64, Voce, 'DisplayVersion', VecchiaVersione);
  end;
end;

function GetCustomSetupExitCode: Integer;
begin
  Result := 0;
  if Esito <> 0 then
    Result := 20 + Esito;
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
