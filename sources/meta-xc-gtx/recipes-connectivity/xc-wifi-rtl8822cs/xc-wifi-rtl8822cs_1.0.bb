SUMMARY = "Realtek RTL8822CS SDIO wifi driver (88x2cs) for the XCONN X-CYBER"
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
COMPATIBLE_MACHINE = "^xcyber$"

inherit module update-rc.d

SRC_URI = "git://github.com/jethome-iot/rtl88x2cs.git;protocol=https;branch=tune_for_jethub \
           file://rtl88x2cs-xc.patch \
           file://xc-wireless"
SRCREV = "569cdf21f0f5129924e490ce9705d4b215fe138c"
S = "${UNPACKDIR}/${BB_GIT_DEFAULT_DESTSUFFIX}"

INITSCRIPT_NAME = "xc-wireless"
INITSCRIPT_PARAMS = "start 40 S ."

do_compile() {
    unset CFLAGS CPPFLAGS CXXFLAGS LDFLAGS
    oe_runmake ARCH=arm64 CROSS_COMPILE=${TARGET_PREFIX} KSRC=${STAGING_KERNEL_BUILDDIR} \
        KVER=${KERNEL_VERSION} CC="${KERNEL_CC}" LD="${KERNEL_LD}" modules
}

do_install() {
    install -Dm 0644 ${S}/88x2cs.ko ${D}${nonarch_base_libdir}/modules/${KERNEL_VERSION}/extra/88x2cs.ko
    install -Dm 0755 ${UNPACKDIR}/xc-wireless ${D}${sysconfdir}/init.d/xc-wireless
}

FILES:${PN} += "${sysconfdir}/init.d/xc-wireless"
