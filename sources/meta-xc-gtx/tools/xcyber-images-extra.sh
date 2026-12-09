    # XC U-Boot keeps its stock environment: on "reboot update" it runs
    # aml_autoscript from USB 0:1, which chains cfgload -> cfgload_env -> xc/bootmenu.scr.
    install -m 0644 ${XC_BOOT_ENTRY_DIR}/aml_autoscript ${XC_BOOT_ENTRY_DIR}/cfgload ${XC_BOOT_ENTRY_DIR}/cfgload_env usbboot/
