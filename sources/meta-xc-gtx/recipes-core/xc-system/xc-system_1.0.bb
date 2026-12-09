SUMMARY = "XCONN X-CYBER system fixes: reboot to the boot drive, Android once, boot options, DHCP address kept, plugin audio on HDMI, SD card start, deep standby wake"
PR = "r12"
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
COMPATIBLE_MACHINE = "^xcyber$"
PACKAGE_ARCH = "${MACHINE_ARCH}"
SRC_URI = "file://xc-reboot-update file://xc-reboot file://xc-plugin-audio file://enigma2_pre_start.sh file://xc-boot-default file://xc-boot-env file://xc-dhcp-keep file://XCBootMenu file://xc-alsa-hdmi.c file://xc-jitterbuf file://xc-dm.conf file://xc-standby-cpus file://xc-rtc-wakeup"
DEPENDS = "alsa-lib"
S = "${UNPACKDIR}"
# plugin audio from ALSA device 0 (SPDIF-B) to HDMI with the receiver volume,
# preloaded into enigma2 (enigma2.sh)
do_compile() {
    ${CC} ${CFLAGS} ${LDFLAGS} -fPIC -shared -o libxc-alsa-hdmi.so ${S}/xc-alsa-hdmi.c -ldl
}
do_install() {
    install -Dm0755 ${B}/libxc-alsa-hdmi.so ${D}${libdir}/libxc-alsa-hdmi.so
    install -Dm0755 ${S}/xc-reboot-update ${D}${sbindir}/xc-reboot-update
    install -Dm0755 ${S}/xc-reboot ${D}${sysconfdir}/init.d/xc-reboot
    install -Dm0755 ${S}/xc-plugin-audio ${D}${sbindir}/xc-plugin-audio
    install -Dm0755 ${S}/xc-jitterbuf ${D}${bindir}/xc-jitterbuf
    install -Dm0644 ${S}/xc-dm.conf ${D}${sysconfdir}/modules-load.d/xc-dm.conf
    install -Dm0755 ${S}/xc-boot-default ${D}${sbindir}/xc-boot-default
    install -Dm0755 ${S}/xc-boot-env ${D}${sbindir}/xc-boot-env
    install -Dm0755 ${S}/xc-dhcp-keep ${D}${sysconfdir}/init.d/xc-dhcp-keep
    install -Dm0755 ${S}/enigma2_pre_start.sh ${D}${bindir}/enigma2_pre_start.sh
    install -d ${D}${sysconfdir}/rc6.d ${D}${sysconfdir}/rc0.d ${D}${sysconfdir}/rcS.d
    ln -sf ../init.d/xc-dhcp-keep ${D}${sysconfdir}/rc0.d/K79xc-dhcp-keep
    # deep standby: the wake alarm for the next timer, and the secondary cores off
    # (the stock standby firmware missed the remote power key otherwise)
    install -Dm0755 ${S}/xc-rtc-wakeup ${D}${sysconfdir}/init.d/xc-rtc-wakeup
    install -Dm0755 ${S}/xc-standby-cpus ${D}${sysconfdir}/init.d/xc-standby-cpus
    ln -sf ../init.d/xc-rtc-wakeup ${D}${sysconfdir}/rc0.d/S35xc-rtc-wakeup
    ln -sf ../init.d/xc-standby-cpus ${D}${sysconfdir}/rc0.d/S36xc-standby-cpus
    ln -sf ../init.d/xc-dhcp-keep ${D}${sysconfdir}/rc6.d/K79xc-dhcp-keep
    install -d ${D}${libdir}/enigma2/python/Plugins/SystemPlugins/XCBootMenu
    install -m 0644 ${S}/XCBootMenu/*.py ${D}${libdir}/enigma2/python/Plugins/SystemPlugins/XCBootMenu/
    ln -sf ../init.d/xc-reboot ${D}${sysconfdir}/rc6.d/S30xc-reboot-prepare
    ln -sf ../init.d/xc-reboot ${D}${sysconfdir}/rc6.d/S89xc-reboot
}
FILES:${PN} = "${sbindir} ${bindir} ${sysconfdir} ${libdir}/enigma2/python/Plugins/SystemPlugins/XCBootMenu ${libdir}/libxc-alsa-hdmi.so"
FILES_SOLIBSDEV = ""
INSANE_SKIP:${PN} += "dev-so"
# AudioShift picture delay in RAM: device-mapper snapshot (not in the 20261203 image)
RDEPENDS:${PN} = "python3-core python3-ctypes python3-json kernel-module-dm-mod kernel-module-dm-snapshot"
pkg_postinst_ontarget:${PN}() {
    # enigma2.sh of an enigma2 built before xc-system r7: preload the plugin audio library
    # (OpenATV: before the passthrough helper; OpenBH: before the sync after LIBS)
    if [ -f ${bindir}/enigma2.sh ] && ! grep -q libxc-alsa-hdmi ${bindir}/enigma2.sh; then
        if grep -q '^#check for receiver specific passthrough helper lib' ${bindir}/enigma2.sh; then
            sed -i '/^#check for receiver specific passthrough helper lib/i # XC: plugin audio from ALSA device 0 to HDMI (device 2), with the receiver volume\nif [ -e /usr/lib/libxc-alsa-hdmi.so ]; then\n\tLIBS="$LIBS /usr/lib/libxc-alsa-hdmi.so"\nfi\n' ${bindir}/enigma2.sh || true
        elif [ "$(grep -c '^sync$' ${bindir}/enigma2.sh)" = 1 ]; then
            sed -i '/^sync$/i # XC: plugin audio from ALSA device 0 to HDMI (device 2), with the receiver volume\nif [ -e /usr/lib/libxc-alsa-hdmi.so ]; then\n\tLIBS="$LIBS /usr/lib/libxc-alsa-hdmi.so"\nfi\n' ${bindir}/enigma2.sh || true
        fi
    fi
    modprobe -a dm-mod dm-snapshot 2>/dev/null || true
    ${sbindir}/xc-plugin-audio || true
    ${sbindir}/xc-boot-default reset || true
    ${sbindir}/xc-boot-default menu-default || true
    # A restart from Android comes back to the XC boot drive (SD card, then USB).
    # On USB only the USB drive is checked: an empty SD slot stops a wake from deep standby.
    if [ "$(${sbindir}/xc-boot-env status)" = off ]; then ${sbindir}/xc-boot-env enable || true; else ${sbindir}/xc-boot-env fix || true; fi
    # A system on an SD card: the SD card first at power on (as OpenATV's GT Combo).
    ${sbindir}/xc-boot-env sdfirst || true
}
