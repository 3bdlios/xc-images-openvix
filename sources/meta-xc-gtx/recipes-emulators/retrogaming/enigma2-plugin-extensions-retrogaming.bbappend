# XC name of the GTMedia video player device.
do_install:append:xcyber() {
    grep -rlZ 'gtx-player-video0' ${D} 2>/dev/null | xargs -0 -r sed -i 's/gtx-player-video0/xc-player-video0/g'
}
