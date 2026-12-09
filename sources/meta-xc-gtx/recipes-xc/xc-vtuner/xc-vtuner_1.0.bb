SUMMARY = "Virtual DVB inputs for the XC Combo"
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://COPYING;md5=801f80980d171dd6425610833a22dbe6"
COMPATIBLE_MACHINE = "^gtmedia-combo$"
inherit gitpkgv module
DEPENDS += "xc-media-modules"
SRC_URI = "git://github.com/oe-alliance-kernels/gtx-vtuner.git;protocol=https;branch=5.15.196"
SRCREV = "${AUTOREV}"
PV = "git"
PKGV = "git${GITPKGV}"
PR = "r1"
S = "${UNPACKDIR}/${BB_GIT_DEFAULT_DESTSUFFIX}"
EXTRA_OEMAKE += "XC_MEDIA_SYMBOLS=${STAGING_INCDIR}/xc-media-modules/Module.symvers"
KERNEL_MODULE_AUTOLOAD += "xc_vtuner"

# External Kbuild creates an intermediate ordering list beside the module.
do_install:append() {
    rm -f ${D}${nonarch_base_libdir}/modules/${KERNEL_VERSION}/extra/modules.order.*
}

# XC fork of gtx-vtuner (tools/fork-xc.py)
inherit xc-rename
PROVIDES += "gtx-vtuner"
RPROVIDES:${PN} += "gtx-vtuner"
RREPLACES:${PN} += "gtx-vtuner"
