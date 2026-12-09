#!/bin/sh
# XC OpenViX video + dedicated feed setup. No kernel, boot or slot writes.
set -eu
[ "$(id -u)" = 0 ] || { echo 'Run as root.' >&2; exit 1; }
grep -qi '^distro=openvix$' /etc/image-version || { echo 'XC OpenViX only.' >&2; exit 1; }
[ "$(cat /etc/model 2>/dev/null)" = xcyber ] || { echo 'X-CYBER only.' >&2; exit 1; }
base=https://raw.githubusercontent.com/3bdlios/xc-images-openvix/main/feed
work=$(mktemp -d /tmp/xc-openvix-update.XXXXXX)
trap 'rm -rf "$work"' EXIT HUP INT TERM
cat > "$work/packages" <<'PACKAGES'
aff02b47c7df7eb3e53667e7ab09c671c1df22aa0d11938710f8825fe8bfdf10 xcyber enigma2-plugin-systemplugins-videoenhancement_6.9+git31693+755a1d30+755a1d378f-r1.xc1.xcve1_xcyber.ipk enigma2-plugin-systemplugins-videoenhancement
57d53377ff712d74ca0d9e669454f19992fa978e6458cc9ba704b32ebdd86875 xcyber enigma2-plugin-systemplugins-xcvideosetup_1.0-r0_xcyber.ipk enigma2-plugin-systemplugins-xcvideosetup
4d4c7491e00af12e9f661e1c9466b7d33468c5ec97a72680b368de34ff60067a xcyber oe-alliance-feeds-configs_1.0-r7.xc1_xcyber.ipk oe-alliance-feeds-configs
e9f06d5b86f8b2f1a2e208b8112454294923085768af5c0bf86aff51ea651be3 aarch64 python3-compile_3.14.9-r0_aarch64.ipk python3-compile
PACKAGES
set --
while read -r sha arch file package; do
    expected=${file#${package}_}
    expected=${expected%_${arch}.ipk}
    installed=$(opkg status "$package" 2>/dev/null | sed -n 's/^Version: //p' | head -1)
    if [ "$installed" = "$expected" ]; then
        echo "$package is already current."
        continue
    fi
    wget -qO "$work/$file" "$base/$arch/$file" || { echo "Download failed: $package" >&2; exit 1; }
    echo "$sha  $work/$file" | sha256sum -c - || exit 1
    set -- "$@" "$work/$file"
done < "$work/packages"
if [ "$#" -gt 0 ]; then
    opkg install "$@"
    echo 'XC OpenViX video settings and feed installed. Restarting the GUI.'
    sleep 2
    killall -TERM enigma2 || true
else
    echo 'XC OpenViX video settings and feed are already current.'
fi
