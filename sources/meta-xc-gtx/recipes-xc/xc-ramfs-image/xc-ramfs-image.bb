SUMMARY = "Runtime files for the XC slot initramfs and graphical recovery"
LICENSE = "MIT"
COMPATIBLE_MACHINE = "^gtxcombo$"
inherit image python3native

# The distro uses one rootfs directory per machine. This recipe runs alongside Enigma2.
IMAGE_ROOTFS = "${WORKDIR}/rootfs"
IMAGE_NAME = "xc-ramfs-${MACHINE}"
IMAGE_LINK_NAME = ""
IMAGE_FEATURES = ""
IMAGE_LINGUAS = ""
IMAGE_FSTYPES = "xcramfs"
PACKAGE_INSTALL = "busybox util-linux-blkid kmod dosfstools ca-certificates python3-modules xc-rc-keymap xc-hdmimode xc-recovery"
PACKAGE_INSTALL += "linux-firmware-rtl-nic"

do_image_xcramfs[depends] += "xc-recovery:do_deploy python3-native:do_populate_sysroot"
IMAGE_CMD:xcramfs() {
    install -d ${WORKDIR}/ramdisks
    python3 ${DEPLOY_DIR_IMAGE}/xc-recovery/ramdisk.py "${IMAGE_ROOTFS}" "${WORKDIR}/ramdisks"
    tar -cf "${IMGDEPLOYDIR}/${IMAGE_NAME}.xcramfs" -C ${WORKDIR}/ramdisks orm.cpio.gz slot.cpio.gz
}

# XC fork of gtx-ramfs-image (tools/fork-xc.py)
inherit xc-rename
PROVIDES += "gtx-ramfs-image"
RPROVIDES:${PN} += "gtx-ramfs-image"
RREPLACES:${PN} += "gtx-ramfs-image"
