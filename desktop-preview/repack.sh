#!/bin/bash
set -euo pipefail

if (( $# != 2 )); then
    printf 'Usage: %s BASE_ISO OUTPUT_ISO\n' "$0" >&2
    exit 2
fi
base=$(realpath "$1")
output=$(realpath -m "$2")
if [[ ! -f $base || -e $output || ! -d ${output%/*} ]]; then
    printf 'Supply an existing base ISO and a new output path.\n' >&2
    exit 2
fi

source_dir=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
iso=$work/iso
root=$work/root
ram=$work/ram
mkdir -p "$iso/boot/grub" "$iso/live" "$ram"

for path in boot/vmlinuz boot/initrd.gz live/desktop.sfs; do
    xorriso -osirrox on -indev "$base" -extract "/$path" "$iso/$path"
done
unsquashfs -no-progress -d "$root" "$iso/live/desktop.sfs"
(cd "$ram" && gzip -dc "$iso/boot/initrd.gz" | cpio -idm --quiet --no-absolute-filenames)

cp "$source_dir/boot/grub.cfg" "$iso/boot/grub/"
cp "$source_dir/boot/"{init,live-setup,modules} "$ram/"
cp "$source_dir/installer/installer.py" "$ram/"
cp "$source_dir/desktop/"{apps.py,panel.py} "$ram/"
cp -a "$source_dir/desktop/icons/." "$root/opt/desk/icons/"
install -m 755 "$source_dir/desktop/"{apps.py,live-client,manage,session,splash,start} "$root/opt/desk/"
install -m 644 "$source_dir/desktop/"{panel.py,dusk.png,jwmrc} "$root/opt/desk/"
cp "$source_dir/desktop/Welcome.txt" "$root/home/live/"
cp "$source_dir/desktop/20-preview.conf" "$root/etc/NetworkManager/conf.d/"
cp "$source_dir/desktop/49-preview-network.rules" "$root/etc/polkit-1/rules.d/"
cp "$source_dir/sources.list" "$root/etc/apt/"

(cd "$ram" && find . -print0 | cpio --null -o -H newc --quiet | gzip -1) >"$iso/boot/initrd.gz"
mksquashfs "$root" "$iso/live/desktop.sfs" -noappend -no-progress -processors 4 -comp zstd
grub-mkrescue -V LFS131_PREVIEW5 -o "$output" "$iso"
sha256sum "$output"
