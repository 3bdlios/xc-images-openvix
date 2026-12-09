SUMMARY = "XC support report: collect the receiver state and logs and send them to the XC support"
DESCRIPTION = "XC Support Report plugin and the xc-report tool (from the XC OpenBH image), for the XC X-CYBER \
OpenATV and OpenBH images: Enigma2 debug/crash logs of both naming styles, audio path, boot settings."
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
PR = "r8"
PACKAGE_ARCH = "all"
inherit allarch
SRC_URI = "file://xc-report file://report.conf file://XCReport"
S = "${UNPACKDIR}"
do_install() {
    install -Dm0755 ${S}/xc-report ${D}${bindir}/xc-report
    install -Dm0600 ${S}/report.conf ${D}${sysconfdir}/xc/report.conf
    install -d ${D}${libdir}/enigma2/python/Plugins/SystemPlugins/XCReport
    install -m0644 ${S}/XCReport/__init__.py ${S}/XCReport/plugin.py ${S}/XCReport/plugin.png ${S}/XCReport/xcreport.png \
        ${D}${libdir}/enigma2/python/Plugins/SystemPlugins/XCReport/
}
FILES:${PN} = "${bindir}/xc-report ${sysconfdir}/xc/report.conf ${libdir}/enigma2/python/Plugins/SystemPlugins/XCReport"
CONFFILES:${PN} = ""
# Download Plugins lists enigma2-plugin-<category>-<name> packages only
PKG:${PN} = "enigma2-plugin-systemplugins-xcreport"
RPROVIDES:${PN} += "xc-report"
RREPLACES:${PN} += "xc-report"
RCONFLICTS:${PN} += "xc-report"
DESCRIPTION:${PN} = "Sends the receiver state and logs to the XC support (XC Support Report)."
RDEPENDS:${PN} = "enigma2-plugin-extensions-openwebif python3-compression python3-core python3-json python3-netclient python3-threading"
