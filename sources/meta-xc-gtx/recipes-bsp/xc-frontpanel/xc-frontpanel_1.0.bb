SUMMARY = "XCONN X-CYBER front panel: FD650 clock/channel display and power-off LED"
DESCRIPTION = "xc-fpd drives the 4-digit FD650 panel (GPIOA_15/14) from early boot and replaces \
the bootloader text; the XC Front Panel plugin chooses clock or channel name. At power off the \
digits go dark and the red standby LED lights."
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
COMPATIBLE_MACHINE = "^xcyber$"
PACKAGE_ARCH = "${MACHINE_ARCH}"
inherit update-rc.d
SRC_URI = "file://xc-fpd file://xc-frontpanel.init file://xc-poweroff.init file://xc-frontpanel.conf \
    file://XCFrontPanel/__init__.py file://XCFrontPanel/plugin.py file://XCFrontPanel/plugin.png file://XCFrontPanel/plugin-fhd.png"
S = "${UNPACKDIR}"

INITSCRIPT_PACKAGES = "${PN}"
INITSCRIPT_NAME:${PN} = "xc-frontpanel"
INITSCRIPT_PARAMS:${PN} = "start 04 S . stop 20 0 6 ."

do_install() {
    install -Dm0755 ${S}/xc-fpd ${D}${sbindir}/xc-fpd
    install -Dm0755 ${S}/xc-frontpanel.init ${D}${sysconfdir}/init.d/xc-frontpanel
    install -Dm0755 ${S}/xc-poweroff.init ${D}${sysconfdir}/init.d/xc-poweroff
    install -d ${D}${sysconfdir}/rc0.d
    ln -sf ../init.d/xc-poweroff ${D}${sysconfdir}/rc0.d/K35xc-poweroff
    install -Dm0644 ${S}/xc-frontpanel.conf ${D}${sysconfdir}/xc-frontpanel.conf
    P=${D}${libdir}/enigma2/python/Plugins/SystemPlugins/XCFrontPanel
    install -d $P
    install -m0644 ${S}/XCFrontPanel/__init__.py ${S}/XCFrontPanel/plugin.py ${S}/XCFrontPanel/plugin.png ${S}/XCFrontPanel/plugin-fhd.png $P/
}
CONFFILES:${PN} = "${sysconfdir}/xc-frontpanel.conf"
FILES:${PN} += "${libdir}/enigma2/python/Plugins/SystemPlugins/XCFrontPanel"
RDEPENDS:${PN} = "python3-core"
