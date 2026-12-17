# Linux From Scratch 13.1 on Windows

Build an x86-64 Linux system from source in Debian on WSL 2. Boot it in an offline QEMU virtual machine with a serial console, systemd and Linux 7.1.8. Windows keeps its existing partitions and bootloader.

## Desktop Preview 5

The bootable x86-64 desktop preview uses Debian 13 packages. It includes a graphical desktop and disk installer, Ethernet and Wi-Fi, Chromium, Mousepad, a file manager, Settings, Software, and Cedar AI.

- [Bootable ISO, checksums and tagged source](https://github.com/unrealeg4825/linux-from-scratch-wsl/releases/tag/desktop-preview-5)
- [Installation and networking guide](desktop-preview/INSTALL.md)
- [Desktop source and build notes](desktop-preview/README.md)

![Preview 5 desktop with the taskbar and application menu](desktop-preview/screenshots/desktop.png)

[First boot](desktop-preview/screenshots/first-boot.png) · [Network Connections](desktop-preview/screenshots/network.png)

## Linux From Scratch build for WSL

The WSL project builds a command-line Linux From Scratch system from upstream sources. The original build reached GCC pass 1. The fresh setup, final image and first boot still need end-to-end testing.

## Download the source

[Download the project ZIP](https://github.com/unrealeg4825/linux-from-scratch-wsl/archive/refs/heads/main.zip) and extract it, or use Git in PowerShell.

```powershell
git clone https://github.com/unrealeg4825/linux-from-scratch-wsl.git
cd linux-from-scratch-wsl
```

The ZIP includes the build scripts, kernel configuration for reference, source URLs and checksums. The installer fetches the [LFS book](https://www.linuxfromscratch.org/lfs/view/13.1-systemd/) and [jhalfs](https://www.linuxfromscratch.org/alfs/) at the commits pinned in [install.sh](install.sh). It downloads 94 upstream source archives and patches separately, about 628 MiB.

To download **only the packages**, run these commands inside Linux from the extracted folder. You need Bash, wget, awk, coreutils and CA certificates. No root access is required for this step.

```bash
bash download.sh
cd sources
sha256sum -c ../sha256sums
```

The downloader tries the OSUOSL LFS mirror and then the [upstream URLs](wget-list-systemd). It checks locally recorded SHA-256 hashes and the book's [MD5 list](https://www.linuxfromscratch.org/lfs/view/13.1-systemd/md5sums). Rerun it to reuse verified files. The installer maintains a separate cache in Debian.

## Install and build

Use an x86-64 Windows PC. Plan for at least 50 GiB of free space, four CPU cores and 8 GiB of RAM available to WSL. Compilation can take many hours. Keep the machine awake.

1. Install [WSL 2 and Debian](https://learn.microsoft.com/windows/wsl/install). On a new system, open administrator PowerShell and run `wsl --install -d Debian`. Restart if prompted, then open Debian to finish setup. Use a dedicated Debian 13 instance named **Debian**. Check with `wsl -l -v` and `wsl -d Debian -- cat /etc/os-release`.
2. Install [QEMU for Windows](https://www.qemu.org/download/#windows). Add its installation folder to PATH. Open a fresh PowerShell and check `qemu-img --version` and `qemu-system-x86_64 --version`.
3. Review the scripts before running them. They install Debian dependencies as root and create a second Debian filesystem under `/opt/lfs131`. The temporary builder has passwordless sudo inside that chroot. A chroot shares the host kernel and devices. Use a trusted installation and trusted source files.
4. Open PowerShell **in the extracted project folder** and run the following command. Leave that window open until the build finishes.

```powershell
wsl.exe -d Debian -u root -- bash ./install.sh
```

5. Open **Status.cmd** to check progress after setup. For live logs, use a second PowerShell window.

```powershell
wsl -d Debian -u root -- tail -f /opt/lfs131/build.log
```

6. Wait for **Image ready**. Open **Boot.cmd** and choose the guest root password when asked. The first run imports the 16 GiB sparse ext4 image into `%LOCALAPPDATA%\LFS-13.1\disk.qcow2`. Later runs reuse that disk. QEMU loads the kernel directly without GRUB.
7. Log in as `root`. Check the installed system and shut down cleanly.

```bash
cat /etc/os-release
uname -r
findmnt /
systemctl --failed
systemctl poweroff
```

Expect Linux From Scratch, a 7.1.8 kernel, and an ext4 root on /dev/vda. The VM has no network adapter. Check [errata](https://www.linuxfromscratch.org/lfs/errata/stable-systemd/) and [security advisories](https://www.linuxfromscratch.org/advisories/) before enabling networking.

## Recovery and customization

- If a download fails during setup, rerun the install command. It refuses to replace an existing build. Do not delete an existing /opt/lfs131 directory to force a retry.
- If compilation stops, inspect build.log and the newest package log under `/opt/lfs131/host/mnt/lfs/jhalfs/logs`. After resolving the error, run **Resume.cmd**. Some interrupted stages need manual cleanup or remounting. Resume cannot initialize a new installation.
- The installer copies the scripts into Debian. Changes to the Windows folder do not affect a running build. Before installing, edit [configure.sh](configure.sh) for the hostname, Pacific time zone, US locale or four parallel jobs. [build.sh](build.sh) generates the kernel configuration from the Linux source.
- The WSL build targets QEMU. Upstream projects retain their respective licenses.
