# Prepara o ambiente, sobe os servicos e abre o painel.
# Uso: powershell -ExecutionPolicy Bypass -File visao\iniciar.ps1 [-Simular] [-ComPlaca] [-Ip 192.168.0.10]
# -ComPlaca abre o broker MQTT para o ESP32 na rede local. Sem ele, so este computador acessa.
param([switch]$Simular, [switch]$ComPlaca, [string]$Ip)

$ErrorActionPreference = 'Stop'
$pasta = $PSScriptRoot
$python = Join-Path $pasta '.venv\Scripts\python.exe'

$pronto = Join-Path $pasta '.venv\instalado.txt'

if (-not (Test-Path $pronto)) {
    Write-Host 'Primeira execucao: instalando as dependencias (cerca de 1,2 GB)...'
    $base = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    if (-not (Test-Path $base)) { $base = 'python' }
    & $base -m venv (Join-Path $pasta '.venv')
    if ($LASTEXITCODE) { throw 'Instale o Python 3.12 (winget install Python.Python.3.12).' }
    & $python -m pip install -q -r (Join-Path $pasta 'requirements.txt')
    if ($LASTEXITCODE) { throw 'Falha ao instalar as dependencias.' }
    Set-Content $pronto 'ok'
}

$env:GRUPO3_MQTT_BIND = if ($ComPlaca) { '0.0.0.0' } else { '127.0.0.1' }
docker compose -f (Join-Path $pasta '..\applications\compose.yaml') up -d
if ($LASTEXITCODE) { throw 'Abra o Docker Desktop e tente de novo.' }

$argumentos = @((Join-Path $pasta 'main.py'))
if ($Simular) { $argumentos += '--simular' }
if ($Ip) { $argumentos += @('--ip', $Ip) }
Start-Process 'http://localhost:1880/painel/'
& $python @argumentos
