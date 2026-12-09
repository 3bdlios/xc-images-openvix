# XC: capture the GTX video frame at the end of its vsync (no mixed pictures).
FILESEXTRAPATHS:prepend := "${THISDIR}/aio-grab:"
SRC_URI:append:xcyber = " file://0001-GTX-capture-the-video-frame-at-the-end-of-its-vsync.patch"
PR:append:xcyber = ".xc3"
