# Desktop Preview 5

This x86-64 Debian 13 desktop preview includes wired Ethernet and Wi-Fi in both the live USB session and the installed desktop.

## Connect to a network

- **Ethernet** · Plug in the cable. The desktop obtains an address automatically on networks that provide DHCP.
- **Wi-Fi** · Click the network icon in the taskbar, select your network, and enter its password when prompted.
- **Saved networks and advanced settings** · Open **Menu → Network Connections**.
- **If no Wi-Fi networks appear** · Make sure Wi-Fi is enabled in the network icon menu and check your computer’s airplane mode or wireless switch. The image includes firmware for many common adapters. Some adapters may require a different driver or firmware.

Live-session settings reset at reboot. On an installed system, saved network profiles persist.

## Install on a dedicated disk

**Installation erases the entire selected disk.** Back up the disk first. The installer uses a dedicated drive and creates a new partition table.

1. Write the ISO to a USB drive as a disk image. This erases the USB drive.
2. Boot from the USB on an x86-64 computer. Secure Boot support is unavailable.
3. Set the temporary live password, sign in and check that your network adapter works.
4. Choose **Menu → Install to Disk**, select the destination and review the proposed partitions. The destination must have at least 9 GiB.
5. Follow the confirmation prompt. When installation completes, shut down, remove the USB, start from the installed disk, and set a new password.
