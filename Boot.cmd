@echo off
setlocal
set "VM=%LOCALAPPDATA%\LFS-13.1"
set "SRC=\\wsl.localhost\Debian\opt\lfs131"
if not exist "%VM%" mkdir "%VM%" || goto fail
pushd "%VM%" || goto fail
if exist disk.qcow2 goto boot
wsl.exe -d Debian -u root --cd /opt/lfs131 -- test -s lfs.ext4
if errorlevel 1 (
  echo The image is not ready. Open Status.cmd for build progress.
  goto fail
)
echo Choose a root password for your new offline Linux VM.
wsl.exe -d Debian -u root --cd /opt/lfs131 -- unshare --mount --propagation private bash -ec "mkdir -p first-login; mount -o loop lfs.ext4 first-login; trap 'umount first-login' EXIT; chroot first-login /usr/bin/passwd root"
if errorlevel 1 goto fail
copy /b /y "%SRC%\vmlinuz" vmlinuz || goto fail
qemu-img.exe convert -p -f raw -O qcow2 "%SRC%\lfs.ext4" importing.qcow2 || goto fail
ren importing.qcow2 disk.qcow2 || goto fail
:boot
qemu-system-x86_64.exe -accel tcg -cpu max -m 2048 -smp 2 -nic none -kernel vmlinuz -drive file=disk.qcow2,if=virtio,format=qcow2 -append "root=/dev/vda rw rootwait console=ttyS0" -display none -serial stdio -monitor none
if errorlevel 1 goto fail
popd
exit /b 0
:fail
pause
exit /b 1
