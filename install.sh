#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
base=/opt/lfs131
[[ $EUID == 0 && $(uname -m) == x86_64 ]] || { echo "Run as root on x86-64 Debian 13"; exit 1; }
source /etc/os-release
[[ $ID == debian && $VERSION_ID == 13 ]] || { echo "Expected Debian 13"; exit 1; }
if [[ -e $base && ! -f $base/.setup-pending ]]; then
  echo "$base already exists. Refusing to replace it. See README.md."
  exit 1
fi
if [[ ! -d $base ]]; then mkdir "$base"; touch "$base/.setup-pending"; fi
exec 7>"$base/install.lock"
flock -n 7 || exit 1
apt-get update
apt-get install -y ca-certificates wget git debootstrap e2fsprogs util-linux procps
cp build.sh configure.sh queue.sh md5sums sha256sums "$base/"
bash download.sh "$base/sources"
cd "$base"
if ! grep -qs 'Base system installed successfully' bootstrap.log; then
  debootstrap --variant=minbase \
    --include=ca-certificates,build-essential,bison,gawk,texinfo,git,xsltproc,libxml2-utils,docbook-xml,docbook-xsl,sudo,wget,python3,libncurses-dev,bc,rsync,flex,libelf-dev,libssl-dev,cpio,kmod,file,locales,libxml2-dev,libxslt1-dev,libarchive-tools,time \
    trixie host https://deb.debian.org/debian 2>&1 | tee bootstrap.log
fi
mkdir -p host/home/builder
checkout() {
  local dir=host/home/builder/$1
  if [[ ! -d $dir/.git ]]; then git clone --no-checkout "https://git.linuxfromscratch.org/$2.git" "$dir"; fi
  git -C "$dir" checkout --detach "$3"
  test "$(git -C "$dir" rev-parse HEAD)" = "$3"
}
checkout book lfs 2e45031d5a2c1fe9e77239667f70631580eebfc3
checkout jhalfs jhalfs 1b9ba6bec58e8b89469c343950fa4c745b172aed
mv .setup-pending .setup-complete
echo 'Watch the build in Status.cmd. Leave this window open.'
exec bash queue.sh
