#!/bin/bash
# stops my own plays (snaps.sh and the play of ts.plan), nothing else
powershell -Command "Get-CimInstance Win32_Process | Where-Object { \$_.CommandLine -match '(^|[ \"])snaps.sh|play.py ts.plan' -and \$_.CommandLine -notmatch 'shell-snapshots' -and \$_.Name -match 'python|bash' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }"
