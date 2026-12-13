@echo off
wsl.exe -d Debian -u root --cd /opt/lfs131 -- bash queue.sh
if errorlevel 1 echo Check Status.cmd for details.
pause
