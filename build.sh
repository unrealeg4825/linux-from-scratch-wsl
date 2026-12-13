#!/bin/bash
set -euo pipefail
cd /opt/lfs131
exec 9>build.lock
flock -n 9 || { echo "Already building"; exit 1; }
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
unset LD_LIBRARY_PATH DEBOOTSTRAP_DIR
grep -q 'Base system installed successfully' bootstrap.log || { echo 'Debian host incomplete'; exit 1; }
mkdir -p host/mnt/lfs/sources
chmod 1777 host/mnt/lfs/sources
for d in sources mirror; do
  while read -r hash f; do
    if [[ -f $d/$f ]] && echo "$hash  $d/$f" | md5sum --status -c; then
      cp -n "$d/$f" host/mnt/lfs/sources/
    fi
  done < md5sums
done
(cd host/mnt/lfs/sources && sha256sum -c --quiet /opt/lfs131/sha256sums && md5sum -c /opt/lfs131/md5sums)
mount --rbind /dev host/dev
mount -t proc proc host/proc
mount -t sysfs sys host/sys
mount --bind host/mnt/lfs host/mnt/lfs
cp /etc/resolv.conf host/etc/resolv.conf
printf "127.0.0.1 localhost %s\n" "$(hostname)" >host/etc/hosts
test -d host/home/builder/book/.git
cp configure.sh host/root/
chroot host /usr/bin/env -i PATH="$PATH" HOME=/root TERM=xterm LC_ALL=C /bin/bash -e <<'INNER'
ln -sf bash /bin/sh
id builder >/dev/null 2>&1 || useradd -m -s /bin/bash builder
echo 'builder ALL=(ALL) NOPASSWD: ALL' >/etc/sudoers.d/lfs-builder
chmod 440 /etc/sudoers.d/lfs-builder
cd /home/builder
cp /root/configure.sh .
chown builder:builder /home/builder
chown -R builder:builder jhalfs book
if ! test -s kernel-config; then
  test -f extracted || tar -xf /mnt/lfs/sources/linux-7.1.8.tar.xz
  cd linux-7.1.8
  make x86_64_defconfig
  scripts/config -e VIRTIO -e VIRTIO_PCI -e VIRTIO_BLK -e EXT4_FS -e DEVTMPFS -e DEVTMPFS_MOUNT -e SERIAL_8250_CONSOLE -e CGROUPS -e CONFIGFS_FS -e EFIVAR_FS -e TMPFS_POSIX_ACL -e TMPFS_XATTR -e VIRTIO_CONSOLE -e AUTOFS_FS -e PSI
  make olddefconfig
  grep -qx CONFIG_VIRTIO_BLK=y .config
  cp .config ../kernel-config
  cd ..
fi
if ! test -f generated; then
  runuser -u builder -- bash configure.sh
  touch generated
fi
cd /mnt/lfs/jhalfs
runuser -u builder -- script -qec 'stty rows 40 cols 120; exec make' /dev/null </dev/null
INNER
test -s host/mnt/lfs/usr/bin/bash
ls host/mnt/lfs/boot/vmlinuz*
touch compiled
echo 'LFS build finished'
