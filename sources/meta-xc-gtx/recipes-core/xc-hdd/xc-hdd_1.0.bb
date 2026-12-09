SUMMARY = "Mount the XC multiboot data partition at /media/hdd"
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
COMPATIBLE_MACHINE = "^xcyber$"
PACKAGE_ARCH = "${MACHINE_ARCH}"
inherit update-rc.d
SRC_URI = "file://xc-hdd"
S = "${UNPACKDIR}"
INITSCRIPT_NAME = "xc-hdd"
INITSCRIPT_PARAMS = "start 42 S ."
do_install() {
    install -Dm0755 ${S}/xc-hdd ${D}${sysconfdir}/init.d/xc-hdd
}
