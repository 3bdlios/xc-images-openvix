# X-CYBER: a slot drive on the SD card (mmcblk1+) has the USB drive layout.
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI:append:xcyber = " file://xc-multiboot-sd.sed"
do_install:append:xcyber() {
    f=${D}${sysconfdir}/init.d/xc-multiboot
    sed -i -f ${UNPACKDIR}/xc-multiboot-sd.sed $f
    grep -q 'mmcblk\[1-9\]/mmcblk\[1-9\]p2)' $f
    grep -q 'pp=\$disk' $f
}
