[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
if ((Get-TimeZone).Id -ne 'E. South America Standard Time') {
    throw 'Configure o fuso do Windows como Brasilia antes de instalar a tarefa.'
}
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$script = Join-Path $PSScriptRoot 'aula_ftv.py'
if (!(Test-Path -LiteralPath $python) -or !(Test-Path -LiteralPath (Join-Path $PSScriptRoot '.env'))) {
    throw 'Prepare o ambiente virtual e o .env primeiro.'
}
$action = New-ScheduledTaskAction -Execute $python -Argument ('"' + $script + '" --agendado') -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Saturday,Sunday,Monday,Tuesday -At '23:59'
$settings = New-ScheduledTaskSettingsSet -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName 'Elite Futevolei' -Action $action -Trigger $trigger -Settings $settings -Description 'Reserva Futevolei K3+ no horario de Brasilia.'
