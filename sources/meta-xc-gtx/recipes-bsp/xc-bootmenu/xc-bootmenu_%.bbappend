# XC boot menu design (OpenATV logo, OpenATV blue accent) and the XCONN X-CYBER
# remote next to the GT Combo one; folder and parameter names stay as upstream.
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI:append:xcyber = " file://0001-xc-boot-menu-design-and-remote.patch;patchdir=${S} file://0002-xc-boot-menu-android-once.patch;patchdir=${S} file://openatv.rgb565"
COMPATIBLE_MACHINE:xcyber = "^xcyber$"

do_configure:prepend:xcyber() {
    cp ${UNPACKDIR}/openatv.rgb565 ${S}/openatv.rgb565
}
