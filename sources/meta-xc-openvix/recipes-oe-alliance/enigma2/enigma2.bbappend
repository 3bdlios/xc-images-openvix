FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRCREV:openvix = "755a1d378fecbf31625cf0d658b5ab1a64552211"
SRC_URI:append:openvix:xcyber = " file://0001-xc-openvix-hardware-support.patch"
PR:append:openvix:xcyber = ".xc1"

# XC Amlogic picture controls, native OpenViX Setup UI.
SRC_URI:append:openvix:xcyber = " file://videoenhancement/VideoEnhancement.py;subdir=xc-videoenhancement file://videoenhancement/plugin.py;subdir=xc-videoenhancement file://videoenhancement/__init__.py;subdir=xc-videoenhancement"
PKGR:enigma2-plugin-systemplugins-videoenhancement:openvix:xcyber = "${PR}.xcve1"
RDEPENDS:enigma2-plugin-systemplugins-videoenhancement:append:openvix:xcyber = " python3-compile"
do_install:append:openvix:xcyber() {
    install -m 0644 ${UNPACKDIR}/xc-videoenhancement/*.py ${D}${libdir}/enigma2/python/Plugins/SystemPlugins/VideoEnhancement/
    rm -f ${D}${libdir}/enigma2/python/Plugins/SystemPlugins/VideoEnhancement/*.pyc
    ${PYTHON} -m compileall -q -b -f ${D}${libdir}/enigma2/python/Plugins/SystemPlugins/VideoEnhancement
}
