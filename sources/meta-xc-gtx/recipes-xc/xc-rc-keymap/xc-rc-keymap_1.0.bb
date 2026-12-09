SUMMARY = "XC Combo NEC keymap and stock AO firmware IR wake configuration"
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
COMPATIBLE_MACHINE = "^gtxcombo$"
PACKAGE_ARCH = "${MACHINE_ARCH}"
require gtmedia-ir-keymap.inc

# XC fork of gtx-rc-keymap (tools/fork-xc.py)
inherit xc-rename
PROVIDES += "gtx-rc-keymap"
RPROVIDES:${PN} += "gtx-rc-keymap"
RREPLACES:${PN} += "gtx-rc-keymap"
