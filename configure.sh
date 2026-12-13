#!/bin/bash
set -eu
cd /home/builder/jhalfs
if [[ ! -d ../book/.git ]]; then
  git clone --branch r13.1 --depth 1 https://git.linuxfromscratch.org/lfs.git ../book
fi
test "$(git -C ../book rev-parse HEAD)" = 2e45031d5a2c1fe9e77239667f70631580eebfc3
echo '/dev/vda / ext4 defaults 1 1' > ../fstab
cat >seed <<'EOF'
BOOK_LFS_SYSD=y
WORKING_COPY=y
BOOK="/home/builder/book"
BUILDDIR="/mnt/lfs"
HOSTNAME="lfs"
LANG="en_US.UTF-8"
TIMEZONE="America/Los_Angeles"
ALL_CORES=n
N_PARALLEL=4
NO_PROGRESS_BAR=y
HAVE_FSTAB=y
FSTAB="/home/builder/fstab"
CONFIG_BUILD_KERNEL=y
CONFIG="/home/builder/kernel-config"
GETPKG=n
RUNMAKE=n
EOF
CONFIG_="" PYTHONPATH=menu python3 - <<'PY'
import kconfiglib
c=kconfiglib.Kconfig("Config.in")
c.load_config("seed")
c.write_config("configuration")
PY
grep -E '^(BOOK|INITSYS|N_PARALLEL|BUILDDIR|CONFIG|HOSTNAME|TEST)=' configuration
printf 'yes\nyes\n' | ./jhalfs run
test -s /mnt/lfs/jhalfs/Makefile
