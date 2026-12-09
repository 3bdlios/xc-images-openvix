PR:append:openvix:xcyber = ".xc1"
RDEPENDS:${PN}:append:openvix:xcyber = " enigma2-plugin-systemplugins-videoenhancement enigma2-plugin-systemplugins-xcvideosetup"
do_compile:append:openvix:xcyber() {
    for feed in ${FEEDS}; do
        case "$feed" in
            all|aarch64|xcyber)
                printf 'src/gz xc-openvix-%s https://raw.githubusercontent.com/3bdlios/xc-images-openvix/main/feed/%s\n' "$feed" "$feed" > ${S}${sysconfdir}/opkg/${feed}-feed.conf ;;
            *) printf '# XC OpenViX: static packages use the architecture feed.\n' > ${S}${sysconfdir}/opkg/${feed}-feed.conf ;;
        esac
    done
}
