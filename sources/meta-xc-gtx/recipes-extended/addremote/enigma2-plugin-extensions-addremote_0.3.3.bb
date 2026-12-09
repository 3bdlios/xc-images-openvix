SUMMARY = "Add Remote: learn any IR remote (Fares, MIT) with faster held-key repeat on XC"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"
SRC_URI = "file://enigma2-plugin-extensions-addremote_0.3.3_all.ipk;unpack=0 \
    file://xc-addremote-repeat file://keyflow.py file://xc-addremote-repeat.init"
S = "${UNPACKDIR}"
inherit update-rc.d
INITSCRIPT_NAME = "xc-addremote-repeat"
INITSCRIPT_PARAMS = "start 30 S ."
do_install() {
    cd ${WORKDIR}
    rm -rf ipk && mkdir ipk && cd ipk
    ar x ${S}/enigma2-plugin-extensions-addremote_0.3.3_all.ipk
    tar -xf data.tar.* -C ${D}
    chown -R root:root ${D}
    install -Dm0755 ${S}/xc-addremote-repeat ${D}${sbindir}/xc-addremote-repeat
    install -Dm0644 ${S}/keyflow.py ${D}${datadir}/xc-addremote-repeat/keyflow.py
    install -Dm0755 ${S}/xc-addremote-repeat.init ${D}${sysconfdir}/init.d/xc-addremote-repeat
}
FILES:${PN} = "/usr ${sysconfdir}"
RDEPENDS:${PN} = "enigma2 python3-core python3-json"
PACKAGE_ARCH = "${MACHINE_ARCH}"
COMPATIBLE_MACHINE = "^xcyber$"
