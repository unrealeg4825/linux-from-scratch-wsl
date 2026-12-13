#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
dest=${1:-sources}
mkdir -p "$dest"
mirror=https://ftp.osuosl.org/pub/lfs/lfs-packages/13.1
while read -r hash file; do
  [[ $hash =~ ^[0-9a-f]{64}$ && $file =~ ^[a-zA-Z0-9_+.-]+$ ]] || exit 1
  target="$dest/$file"
  if [[ -f $target ]] && echo "$hash  $target" | sha256sum --check --status; then continue; fi
  upstream=$(awk -F/ -v f="$file" '$NF==f {print}' wget-list-systemd)
  tmp=$(mktemp "$dest/.download-XXXXXX")
  trap 'rm -f -- "$tmp"' EXIT
  for url in "$mirror/$file" "$upstream"; do
    if [[ $url == https://* ]] && wget --https-only -nv -T 45 -t 3 -O "$tmp" "$url" && echo "$hash  $tmp" | sha256sum -c --status; then
      mv -- "$tmp" "$target"
      break
    fi
  done
  [[ ! -e $tmp ]] || { echo "Download or hash check failed for $file" >&2; exit 1; }
  trap - EXIT
done < sha256sums
here=$PWD
(cd "$dest" && sha256sum -c "$here/sha256sums" && md5sum -c --quiet "$here/md5sums")
