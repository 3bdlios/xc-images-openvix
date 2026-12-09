# XC device tree, built with the kernel's other Amlogic device trees.
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI:append:xcyber = " file://sm1_s905x3_xcyber.dts"

do_configure:append:xcyber() {
    install -m 0644 ${UNPACKDIR}/sm1_s905x3_xcyber.dts ${S}/arch/arm64/boot/dts/amlogic/
    grep -q sm1_s905x3_xcyber.dtb ${S}/arch/arm64/boot/dts/amlogic/Makefile || \
        echo 'dtb-y += sm1_s905x3_xcyber.dtb' >> ${S}/arch/arm64/boot/dts/amlogic/Makefile
}
