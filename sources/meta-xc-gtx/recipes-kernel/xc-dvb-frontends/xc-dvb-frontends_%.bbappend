# X-CYBER: no terrestrial antenna supply; its GPIOA_14 is the front panel data line
# (xc-frontpanel), so the antenna power driver must not load.
KERNEL_MODULE_AUTOLOAD:remove:xcyber = "xc_antenna_power"
