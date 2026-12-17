# Desktop Preview 5 source

This directory contains the custom components from the Debian 13 x86-64 desktop image.

| Path | Contents |
| --- | --- |
| `boot/` | GRUB menu, initramfs startup, boot modules and live installer setup |
| `desktop/` | Desktop session, applications, wallpaper, icons and NetworkManager configuration |
| `installer/` | GTK installer and disk partitioning logic |
| `debian-packages.tsv` | Installed Debian binary packages and their corresponding source package versions |
| `sources.list` | Debian repositories configured in the image |
| `screenshots/` | Captures from the bootable Preview 5 ISO |

## Build a customized ISO

Use a Debian 13 x86-64 build machine with the Preview 5 release ISO and at least 5 GiB of free space. Install `xorriso`, `squashfs-tools`, `cpio`, `grub-common`, `grub-pc-bin`, `grub-efi-amd64-bin`, and `mtools`. Run this command from the repository root in a disposable build environment.

```bash
sudo bash desktop-preview/repack.sh /path/to/preview5.iso /path/to/custom-preview5.iso
```

This process reuses the release kernel, initramfs dependencies, and Debian userspace packages. The script replaces the custom files with the checked-in versions. The resulting ISO can differ in metadata and compression from the release ISO.

To obtain Debian source for a package, find its source name and version in columns three and four of the package manifest. Enable Debian source repositories and use `apt source name=version`. Historical versions may be available from [Debian Snapshot](https://snapshot.debian.org/). Debian packages and bundled firmware retain their upstream licenses and notices.
