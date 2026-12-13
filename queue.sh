#!/bin/bash
set -eu
cd /opt/lfs131
exec 8>queue.lock
flock -n 8 || { echo 'Build already active'; exit 1; }
exec >>build.log 2>&1
trap 'echo "Stopped at line $LINENO with code $?"' ERR
echo "$(date) Waiting for Debian tools"
until grep -q 'Base system installed successfully' bootstrap.log; do
  if grep -q '^E:' bootstrap.log || ! pgrep -f '^bash bootstrap/usr/sbin/debootstrap' >/dev/null; then
    tail bootstrap.log
    exit 1
  fi
  sleep 15
done
if ! test -f compiled; then
  unshare --mount --propagation private bash build.sh
fi
test -f compiled
test ! -e lfs.ext4
cd host/mnt/lfs
cp boot/vmlinuz-* /opt/lfs131/vmlinuz
mkdir -p /opt/lfs131/stage
set -o pipefail
tar --one-file-system --exclude=./sources --exclude=./jhalfs --exclude=./tools -cf - . | tar -C /opt/lfs131/stage -xf -
cd /opt/lfs131
truncate -s 16G pending.ext4
mkfs.ext4 -q -L LFS -d stage pending.ext4
e2fsck -fn pending.ext4
mv pending.ext4 lfs.ext4
echo 'Image ready. Use Boot.cmd.'
