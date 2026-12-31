# Prova su GitHub: aggiornamento dalla 0.2.0, versione guasta che torna indietro, processore sbagliato, disinstallazione.
$ErrorActionPreference = "Stop"
$setup = (Get-Item dist/uscita/*_setup.exe).FullName
$version = [regex]::Match((Get-Content vigila/__init__.py -Raw), '"(.+)"').Groups[1].Value
$data = "$env:ProgramData\Vigila Backup"
$menu = "$env:ProgramData\Microsoft\Windows\Start Menu\Programs"
$voce = "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{6E0B6C0E-6B0B-4B7E-9B5C-6F1D8F0C2A41}_is1"

function Lancia([string]$File, [string]$Lingua = "it") {
  $r = Start-Process (Resolve-Path $File) "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LANG=$Lingua /LOG=$env:TEMP\setup.log" -Wait -PassThru
  Write-Host "$File -> $($r.ExitCode)"
  return $r.ExitCode
}
function Versione { foreach ($i in 1..40) { try { return (Invoke-RestMethod http://localhost:8420/health).version } catch { Start-Sleep 1 } } }
function Controlla([bool]$Ok, [string]$Testo) {
  if ($Ok) { Write-Host "ok: $Testo" } else { Get-Content $env:TEMP\setup.log -Tail 80 -ErrorAction SilentlyContinue; throw "NO: $Testo" }
}

Controlla ((Lancia dist/prove/sbagliata.exe) -ne 0) "il processore sbagliato è rifiutato"
Controlla (Select-String "wolmuti.com" $env:TEMP\setup.log -Quiet) "e il messaggio dice dove scaricare quello giusto"

Controlla ((Lancia dist/vecchia/vecchia-setup.exe) -eq 0) "0.2.0 installata"
Controlla ((Versione) -eq "0.2.0-beta.1") "0.2.0 in funzione"
Add-Content "$data\config.yaml" "# segno"

Controlla ((Lancia $setup) -eq 0) "aggiornamento riuscito"
Controlla ((Versione) -eq $version) "in funzione la $version"
Controlla ((Invoke-WebRequest http://localhost:8420/ -UseBasicParsing).Content.Contains("Wolmuti Vigila Backup BETA</title>")) "pagina con il nome nuovo"
Controlla ([bool](Select-String "# segno" "$data\config.yaml" -Quiet)) "configurazione conservata"
Controlla (Test-Path "$data\vigila.db.v0.bak") "copia dell'archivio prima del cambio di formato"
Controlla ((Test-Path "$menu\Wolmuti Vigila Backup.url") -and -not (Test-Path "$menu\Vigila Backup.url")) "un solo collegamento nel menu"
$app = (Get-ItemProperty $voce).InstallLocation.TrimEnd("\")
$task = Get-ScheduledTask "Vigila Backup"
Controlla ($task.Principal.UserId -eq "SYSTEM" -and $task.State -eq "Running") "attività di Windows"
Controlla (-not ((icacls $data) -match "Users|Everyone")) "dati leggibili solo dagli amministratori"
Controlla (-not (Test-Path "$app\precedente")) "nessun resto della versione di prima"

Controlla ((Lancia dist/prove/guasta.exe "en") -eq 23) "la versione guasta è riconosciuta"
Controlla ((Versione) -eq $version) "è tornata la $version"
Controlla ((Get-ItemProperty $voce).DisplayVersion -eq $version) "e Windows mostra quella"
Controlla ([bool](Select-String "# segno" "$data\config.yaml" -Quiet)) "configurazione ancora al suo posto"

foreach ($l in "fr", "pt", "es") { Controlla ((Lancia $setup $l) -eq 0) "installer in lingua $l" }

Start-Process "$app\unins000.exe" "/VERYSILENT /SUPPRESSMSGBOXES" -Wait
Start-Sleep 5
Controlla (-not (Get-ScheduledTask "Vigila Backup" -ErrorAction SilentlyContinue)) "attività tolta"
Controlla (-not (Test-Path "$app\vigila.exe")) "programma tolto"
Controlla (Test-Path "$data\config.yaml") "dati conservati senza una scelta diversa"
exit 0
