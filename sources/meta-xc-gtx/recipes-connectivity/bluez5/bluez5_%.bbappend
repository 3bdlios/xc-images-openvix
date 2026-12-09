# XC: the GTMedia bluetooth init waits up to 15 s for hci0 and D-Bus before
# bluetoothd, in the boot sequence; without a Bluetooth adapter Enigma2 started
# 15 s later (OpenBH: 39 s -> 24 s). Wait in the background instead.
xc_bluetooth_background() {
    f=${D}${sysconfdir}/init.d/bluetooth
    [ -f "$f" ] || return 0
    grep -q 'for attempt in $(seq 1 15); do' "$f" || return 0
    grep -q 'XC: wait for them in the background' "$f" && return 0
    sed -i \
        -e 's|^\tfor attempt in $(seq 1 15); do$|\t# XC: wait for them in the background, so a receiver without a Bluetooth\n\t# adapter (hci0) does not hold the start of Enigma2 for 15 seconds.\n\t(\n\tfor attempt in $(seq 1 15); do|' \
        -e 's|^\tstart-stop-daemon --start --background $SSD_OPTIONS$|\tstart-stop-daemon --start --background $SSD_OPTIONS\n\t) </dev/null >/dev/null 2>\&1 \&|' \
        "$f"
    grep -q 'XC: wait for them in the background' "$f"
}
do_install[postfuncs] += "${@'xc_bluetooth_background' if d.getVar('MACHINE') == 'xcyber' else ''}"
