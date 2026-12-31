# Usato dall'installer: crea o toglie l'attività che avvia Vigila Backup con Windows (account SYSTEM).
# Used by the installer: creates or removes the task that starts Vigila Backup with Windows (SYSTEM account).
param([Parameter(Mandatory)][ValidateSet("Attiva", "Togli")][string]$Azione)
$ErrorActionPreference = "Stop"
$name = "Vigila Backup"
$app = $PSScriptRoot
$exe = Join-Path $app "vigila.exe"
$data = Join-Path $env:ProgramData "Vigila Backup"
$config = Join-Path $data "config.yaml"

if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
  Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
  Unregister-ScheduledTask -TaskName $name -Confirm:$false
}
Get-Process vigila -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe } | Stop-Process -Force
if ($Azione -eq "Togli") { exit 0 }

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
  -Settings $settings -Principal $principal -Description "Vigila Backup BETA by wolmuti" -Force | Out-Null
Start-ScheduledTask -TaskName $name

# Aspetta che la dashboard risponda, così il browser non si apre su una pagina vuota.
foreach ($i in 1..40) {
  try { Invoke-RestMethod http://127.0.0.1:8420/health -TimeoutSec 2 | Out-Null; exit 0 } catch { Start-Sleep -Milliseconds 500 }
}
exit 0
