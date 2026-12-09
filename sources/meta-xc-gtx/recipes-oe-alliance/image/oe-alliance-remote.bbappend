# XC: the remote sources have no X-CYBER front picture yet; use the GTX Combo one.
# The X-CYBER handset picture and button positions (RCNAME xcyber) come from this layer.
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI:append:xcyber = " file://xcyber-rc.png file://xcyber-rc.xml"
do_install:prepend:xcyber() {
    [ -f ${S}/boxes/xcyber.png ] || cp ${S}/boxes/gtxcombo.png ${S}/boxes/xcyber.png
    install -m 0644 ${UNPACKDIR}/xcyber-rc.png ${S}/png/xcyber.png
    install -m 0644 ${UNPACKDIR}/xcyber-rc.xml ${S}/xml/xcyber.xml
}
