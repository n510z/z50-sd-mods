# Local-only monitor. Start after installing XL and enabling PLAY DEBUG.
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
& py -3.12 -B (Join-Path $PSScriptRoot 'monitor.py') --camera --seconds 600
