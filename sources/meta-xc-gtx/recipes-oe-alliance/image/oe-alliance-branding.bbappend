# XC: the branding sources have no X-CYBER picture yet; use the GTX Combo one.
do_install:prepend:xcyber() {
    [ -f ${S}/BoxBranding/boxes/xcyber.png ] || cp ${S}/BoxBranding/boxes/gtxcombo.png ${S}/BoxBranding/boxes/xcyber.png
}
