# Usato dall'installer: ferma il programma, tiene da parte la versione in uso, crea o toglie l'attività che lo avvia
# con Windows (account SYSTEM). Se la nuova versione non parte rimette quella di prima ed esce con 3.
# Used by the installer: stops the program, keeps a copy of the version in use, creates or removes the task that starts
# it with Windows (SYSTEM account). If the new version does not start it puts the previous one back and exits with 3.
param([Parameter(Mandatory)][ValidateSet("Prepara", "Attiva", "Togli")][string]$Azione, [string]$App)
$ErrorActionPreference = "Stop"
if (-not $App) { $App = $PSScriptRoot }  # non come valore iniziale: con -File in PowerShell 5.1 sarebbe vuoto
$name = "Vigila Backup"
$old = Join-Path $App "precedente"
$exe = Join-Path $App "vigila.exe"
$data = Join-Path $env:ProgramData "Vigila Backup"
$config = Join-Path $data "config.yaml"

if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
  Disable-ScheduledTask -TaskName $name | Out-Null
  Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
  if ($Azione -ne "Prepara") { Unregister-ScheduledTask -TaskName $name -Confirm:$false }
}
Get-Process vigila -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe } | Stop-Process -Force
if ($Azione -eq "Togli") { exit 0 }
if ($Azione -eq "Prepara") {
  if (-not (Test-Path $exe)) { exit 0 }
  foreach ($i in 1..20) {  # i file si liberano poco dopo la chiusura del programma
    try {
      if (Test-Path $old) { Remove-Item $old -Recurse -Force }
      New-Item -ItemType Directory $old | Out-Null
      Copy-Item $exe, "$App\_internal" $old -Recurse -Force
      exit 0
    } catch { Start-Sleep -Milliseconds 500 }
  }
  Enable-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue | Start-ScheduledTask
  exit 1
}

# La cartella dei dati contiene password e mail: la leggono solo gli amministratori e SYSTEM.
New-Item -ItemType Directory -Force $data | Out-Null
icacls $data /inheritance:r /grant:r "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-18:(OI)(CI)F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "icacls: $LASTEXITCODE" }

$action = New-ScheduledTaskAction -Execute $exe -Argument "--config `"$config`" run" -WorkingDirectory $data
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
  -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
  -StartWhenAvailable -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId "S-1-5-18" -LogonType ServiceAccount -RunLevel Highest
Register-ScheduledTask -TaskName $name -Action $action -Trigger (New-ScheduledTaskTrigger -AtStartup) `
  -Settings $settings -Principal $principal -Description "Wolmuti Vigila Backup BETA" -Force | Out-Null

# Aspetta che risponda proprio questa versione: così il browser non si apre su una pagina vuota.
function Avvia([int]$Secondi) {
  $version = (Get-Item $exe).VersionInfo.ProductVersion
  Start-ScheduledTask -TaskName $name
  $end = (Get-Date).AddSeconds($Secondi)
  while ((Get-Date) -lt $end) {
    try { if ((Invoke-RestMethod http://127.0.0.1:8420/health -TimeoutSec 2).version -eq $version) { return $true } } catch { }
    Start-Sleep -Milliseconds 500
  }
  return $false
}
if (Avvia 60) {
  if (Test-Path $old) { Remove-Item $old -Recurse -Force }
  exit 0
}
if (-not (Test-Path "$old\vigila.exe")) { exit 2 }
Stop-ScheduledTask -TaskName $name
Get-Process vigila -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe } | Stop-Process -Force
Start-Sleep 2
Remove-Item "$App\vigila.exe", "$App\_internal" -Recurse -Force
Move-Item "$old\vigila.exe", "$old\_internal" $App
Remove-Item $old -Recurse -Force
Avvia 60 | Out-Null
exit 3
