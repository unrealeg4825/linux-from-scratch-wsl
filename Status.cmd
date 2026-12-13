@echo off
wsl.exe -d Debian -u root --cd /opt/lfs131 -- bash -c "tail -4 bootstrap.log; tail -3 host/debootstrap/debootstrap.log 2>/dev/null; tail -10 build.log; ls -t host/mnt/lfs/jhalfs/logs 2>/dev/null | head -5; if test -s lfs.ext4; then echo Image ready; elif flock -n queue.lock true; then echo Build stopped; else echo Build active; fi"
pause
