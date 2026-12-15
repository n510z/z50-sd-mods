$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
& py -3.12 -B (Join-Path $PSScriptRoot 'console_xm.py')
