#!/bin/bash
# stops my own play on the bench (be.sh and the play of be.plan), nothing else
powershell -Command "Get-CimInstance Win32_Process | Where-Object { \$_.CommandLine -match 'play_b.py be.plan' -and \$_.CommandLine -notmatch 'shell-snapshots' -and \$_.Name -match 'python' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }"
