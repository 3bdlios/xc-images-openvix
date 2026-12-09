SUMMARY = "XC HDR/SDR control in the native OpenViX video setup"
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
COMPATIBLE_MACHINE = "^xcyber$"
COMPATIBLE_DISTRO = "openvix"
PACKAGE_ARCH = "${MACHINE_ARCH}"
SRC_URI = "file://plugin.py file://__init__.py"
S = "${UNPACKDIR}"
inherit python3native
RDEPENDS:${PN} = "enigma2 python3-core python3-compile"
do_configure[noexec] = "1"
do_compile[noexec] = "1"
do_install() {
    install -d ${D}${libdir}/enigma2/python/Plugins/SystemPlugins/XCVideoSetup
    install -m 0644 ${S}/*.py ${D}${libdir}/enigma2/python/Plugins/SystemPlugins/XCVideoSetup/
    ${PYTHON} -m compileall -q -b ${D}${libdir}/enigma2/python/Plugins/SystemPlugins/XCVideoSetup
}
FILES:${PN} = "${libdir}/enigma2/python/Plugins/SystemPlugins/XCVideoSetup"
