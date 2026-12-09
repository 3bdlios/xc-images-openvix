SUMMARY = "XC boot menu and USB recovery, copied to the boot drive on update"
PR = "r5"
DESCRIPTION = "Carries the boot menu (XCBOOT xc/) and the graphical recovery (XCORM xc/) so a \
software update also refreshes them on the receiver's USB boot drive."
LICENSE = "GPL-3.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-3.0-only;md5=c79ff39f19dfec6d293b95dea7b07891"
COMPATIBLE_MACHINE = "^xcyber$"
PACKAGE_ARCH = "${MACHINE_ARCH}"
inherit deploy python3native
SRC_URI = "file://xc-boot-files-update"
S = "${UNPACKDIR}"
B = "${WORKDIR}/build"

do_compile[depends] += "xc-ramfs-image:do_image_complete xc-recovery:do_deploy xc-bootmenu:do_deploy virtual/kernel:do_deploy"
do_compile[cleandirs] = "${B}"
do_compile() {
    tar -xf ${DEPLOY_DIR_IMAGE}/xc-ramfs-${MACHINE}.xcramfs orm.cpio.gz
    mkdir -p xc/menu-assets
    cp ${DEPLOY_DIR_IMAGE}/xc-bootmenu/bootmenu.bin ${DEPLOY_DIR_IMAGE}/xc-bootmenu/bootmenu.scr xc/menu-assets/
    cp ${DEPLOY_DIR_IMAGE}/sm1_s905x3_xcyber.dtb xc/xc.dtb
    PYTHONPATH=${DEPLOY_DIR_IMAGE}/xc-recovery ${PYTHON} -c "import gzip; d = open('${DEPLOY_DIR_IMAGE}/Image', 'rb').read(); assert d[56:60] == b'ARM\x64'; open('kernel.gz', 'wb').write(gzip.compress(d, compresslevel=9, mtime=0))"
    PYTHONPATH=${DEPLOY_DIR_IMAGE}/xc-recovery ${PYTHON} ${DEPLOY_DIR_IMAGE}/xc-recovery/imageparts.py orm orm.cpio.gz xc
}

do_install() {
    install -d ${D}${datadir}/xc-boot-files ${D}${sbindir}
    install -m 0644 ${B}/xc/menu-assets/bootmenu.bin ${B}/xc/menu-assets/bootmenu.scr ${B}/xc/xc.dtb ${B}/xc/recovery.img ${D}${datadir}/xc-boot-files/
    echo "${PV}-${PR} ${DATETIME}" > ${D}${datadir}/xc-boot-files/version
    install -m 0755 ${S}/xc-boot-files-update ${D}${sbindir}/xc-boot-files-update
}
do_install[vardepsexclude] = "DATETIME"

pkg_postinst_ontarget:${PN}() {
    ${sbindir}/xc-boot-files-update || true
}

FILES:${PN} = "${datadir}/xc-boot-files ${sbindir}/xc-boot-files-update"
RDEPENDS:${PN} = "util-linux-blkid"
