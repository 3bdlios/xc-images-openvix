SUMMARY = "Configure the XC HDMI framebuffer for Enigma2 and recovery"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"
COMPATIBLE_MACHINE = "^gtmedia-combo$"
PACKAGE_ARCH = "${MACHINE_ARCH}"
SRC_URI = "file://xc-hdmimode.c"
S = "${UNPACKDIR}"
DEPENDS = "libdrm"
CPPFLAGS:append:gtcombo = " -DGT_COMBO_C20"
PR:gtcombo = "r1"
inherit pkgconfig

RREPLACES:${PN} = "xc-fbconsole"
RCONFLICTS:${PN} = "xc-fbconsole"
RPROVIDES:${PN} = "xc-fbconsole"

do_compile() {
    ${CC} ${CPPFLAGS} ${CFLAGS} xc-hdmimode.c -o xc-hdmimode ${LDFLAGS} $(pkg-config --cflags --libs libdrm)
}

do_install() {
    install -Dm0755 xc-hdmimode ${D}${sbindir}/xc-hdmimode
}

# XC fork of gtx-hdmimode (tools/fork-xc.py)
inherit xc-rename
PROVIDES += "gtx-hdmimode"
RPROVIDES:${PN} += "gtx-hdmimode"
RREPLACES:${PN} += "gtx-hdmimode"
