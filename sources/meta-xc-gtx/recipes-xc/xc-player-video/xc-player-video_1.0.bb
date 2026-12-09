SUMMARY = "SM1 main video decoder for Enigma2 file players"
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://COPYING;md5=801f80980d171dd6425610833a22dbe6"
COMPATIBLE_MACHINE = "^gtmedia-combo$"
PACKAGE_ARCH = "${MACHINE_ARCH}"
inherit gitpkgv module
DEPENDS += "xc-media-modules"
SRC_URI = "git://github.com/oe-alliance-kernels/gtx-player-video.git;protocol=https;branch=5.15.196"
SRCREV = "${AUTOREV}"
PV = "git"
PKGV = "git${GITPKGV}"
PR = "r1"
S = "${UNPACKDIR}/${BB_GIT_DEFAULT_DESTSUFFIX}"
EXTRA_OEMAKE += "XC_MEDIA_SYMBOLS=${STAGING_INCDIR}/xc-media-modules/Module.symvers MEDIA_SRC=${STAGING_INCDIR}/xc-media-modules"
KERNEL_MODULE_AUTOLOAD += "xc_player_video"

do_install:append() {
    rm -f ${D}${nonarch_base_libdir}/modules/${KERNEL_VERSION}/extra/modules.order.*
}

# XC fork of gtx-player-video (tools/fork-xc.py)
inherit xc-rename
PROVIDES += "gtx-player-video"
RPROVIDES:${PN} += "gtx-player-video"
RREPLACES:${PN} += "gtx-player-video"
