# XC: WireGuard is in the 5.15 kernel (like gtxcombo); no compat module.
RRECOMMENDS:${PN}:remove:xcyber = "wireguard-module"
RRECOMMENDS:${PN}:append:xcyber = " kernel-module-wireguard"
