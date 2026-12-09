SUMMARY = "XC Image Installer: install OpenATV or OpenBH on another multiboot slot of the XC X-CYBER"
DESCRIPTION = "Lists the XC images, installs one on a slot that is not running, starts a slot, \
and copies the channels, the tuner setup and the network of the running image to another slot."
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
PV = "1.3"
PR = "r3"
PACKAGE_ARCH = "all"
inherit allarch
SRC_URI = "file://XCImageInstaller"
S = "${UNPACKDIR}"
P_DIR = "${libdir}/enigma2/python/Plugins/Extensions/XCImageInstaller"
do_install() {
    install -d ${D}${P_DIR}
    install -m0644 ${S}/XCImageInstaller/__init__.py ${S}/XCImageInstaller/plugin.py \
        ${S}/XCImageInstaller/plugin.png ${S}/XCImageInstaller/plugin-fhd.png ${D}${P_DIR}/
}
FILES:${PN} = "${P_DIR}"
PKG:${PN} = "enigma2-plugin-extensions-xcimageinstaller"
RPROVIDES:${PN} += "xc-image-installer"
DESCRIPTION:${PN} = "Installs OpenATV or OpenBH on another slot, starts slots and copies channels, tuner and network (XC Image Installer)."
RDEPENDS:${PN} = "python3-compression python3-core python3-json python3-netclient python3-threading"
