# XC keymap: both XC handsets and the GTX Combo handset.
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"


# The AO firmware wakes on one NEC power key. X-CYBER: the original XCONN handset,
# extended NEC address 44 9B, command 0B (on the wire: 44 9B 0B F4).
do_configure:prepend:xcyber() {
    sed -i 's/u32 power_key = 0xee11fc03;/u32 power_key = 0xf40b9b44;/' ${S}/xc-ir-wake.c
    grep -q 'power_key = 0xf40b9b44' ${S}/xc-ir-wake.c
}

# Held-key repeat as on the earlier XC image: first repeat after 250 ms, then every 50 ms.
do_install:append:xcyber() {
    sed -i 's|^/usr/bin/ir-keytable -s "$rc" -c -p nec -w /etc/rc_keymaps/xcyber.toml \|\| exit 1$|&\n/usr/bin/ir-keytable -s "$rc" -D 250 -P 50 \|\| true|' ${D}${sbindir}/xc-ir-keymap
    grep -q -- '-D 250 -P 50' ${D}${sbindir}/xc-ir-keymap
}
