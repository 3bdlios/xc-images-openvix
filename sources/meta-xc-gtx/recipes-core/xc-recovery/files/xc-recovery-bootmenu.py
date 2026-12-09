# XC recovery: "USB boot" also shows or hides the boot menu (xc/usb-system-menu)
# and accepts the SD card boot command.
# Run by xc-recovery_%.bbappend: patch() for recovery.py, patchBootenv() for bootenv.py.
IMPORT_OLD = "from os import O_NONBLOCK, O_RDONLY, close, open as osOpen, read, scandir, uname\n"
IMPORT_NEW = "from os import O_NONBLOCK, O_RDONLY, close, makedirs, open as osOpen, read, scandir, uname, unlink\n"
FUNC_ANCHOR = "\n\ndef partitionName(name):\n"
FUNCS = '''

def bootMenuDrives():
	# XC boot drives: the XCBOOT partition of a USB drive or an SD card.
	names = [basename(x) for x in sorted(glob("/sys/class/block/sd*1") + glob("/sys/class/block/mmcblk[1-9]p1"))]
	return [x for x in names if run(["/sbin/blkid", "-p", "-s", "LABEL", "-o", "value", join("/dev", x)], capture_output=True, text=True).stdout.strip() == "XCBOOT"]


def bootMenuFlag(name, show=None):
	# xc/usb-system-menu shows the boot menu at every start; without it the
	# receiver starts the default system directly. Returns None for other drives.
	base = "/mnt/xc-bootmenu"
	makedirs(base, exist_ok=True)
	try:
		run(["/bin/busybox", "mount", "-t", "vfat", "-o", ("ro" if show is None else "rw") + ",nodev,nosuid,noexec", join("/dev", name), base], check=True, capture_output=True)
	except CalledProcessError:
		return None
	try:
		if not exists(join(base, "xc/raw-kernel-v1")):
			return None
		flag = join(base, "xc/usb-system-menu")
		if show is True and not exists(flag):
			with open(flag, "w") as target:
				target.write("XC boot menu\\n")
		elif show is False and exists(flag):
			unlink(flag)
		if show is not None:
			run(["/bin/busybox", "sync"], check=True)
		return exists(flag)
	finally:
		run(["/bin/busybox", "umount", base], check=True)


def bootMenuShown():
	states = [x for x in (bootMenuFlag(name) for name in bootMenuDrives()) if x is not None]
	return any(states) if states else None
'''
CHOICE_OLD = '''		if action is None:
			self.choose(status, ["Back"], detail)
			return
		if self.choose(f"{action}?", ["Cancel", action], detail) != 1:
			return
'''
CHOICE_NEW = '''		menuAction = shown = None
		if not imageSelector:
			shown = bootMenuShown()
			if shown is not None:
				menuAction = "Hide boot menu" if shown else "Show boot menu"
				detail += "\\nBoot menu: " + ("shown at every start." if shown else "hidden, the default system starts directly.")
		if action is None:
			if menuAction is None:
				self.choose(status, ["Back"], detail)
			elif self.choose(status, ["Back", menuAction], detail) == 1:
				self.bootMenuSetting(not shown)
			return
		choice = self.choose(status if menuAction else f"{action}?", ["Cancel", action] + ([menuAction] if menuAction else []), detail)
		if choice == 2:
			self.bootMenuSetting(not shown)
			return
		if choice != 1:
			return
'''
METHOD_ANCHOR = "\tdef enigmaImage(self):\n"
METHOD = '''	def bootMenuSetting(self, show):
		if not [name for name in bootMenuDrives() if bootMenuFlag(name, show) is not None]:
			raise ValueError("No XC boot drive found.")
		self.choose("Boot setting saved", ["Back"], ("The boot menu appears at every start." if show else "The receiver starts the default system directly.") + " The setting applies at the next start.")

'''
def patch(data):
	for old, new in ((IMPORT_OLD, IMPORT_NEW), (FUNC_ANCHOR, FUNCS + FUNC_ANCHOR), (CHOICE_OLD, CHOICE_NEW), (METHOD_ANCHOR, METHOD + METHOD_ANCHOR)):
		if data.count(old) != 1:
			raise ValueError("recovery.py: anchor not found: " + old.strip().splitlines()[0])
		data = data.replace(old, new, 1)
	return data


# bootenv.py: the recovery recognises the SD card boot command that xc-boot-env writes
# in Enigma2 for a system on an SD card; "Enable USB boot" adds the USB drive only
# (an empty SD slot stops a wake from deep standby).
SD_BOOT = ('SD_BOOT = b"if mmcinfo; then if fatsize mmc 0:1 xc/raw-kernel-v1; then if fatload mmc 0:1 06000000 xc/bootmenu.scr; then '
	'setenv xcdirect 1; setenv xcmenuif mmc; setenv xcmenudev 0:1; autoscr 06000000; setenv xcdirect; setenv xcmenuif; setenv xcmenudev; fi; fi; fi"\n')
ENV_EDITS = (
	('MENU_PREFIX = b"run xc_menu;"\n', SD_BOOT + 'MENU_PREFIX = b"run xc_menu;"\n'),
	('	validCommands = {STOCK, b"run xc_usb;run xc_stock", ', '	validCommands = {STOCK, b"run xc_sd;run xc_usb;run xc_stock", b"run xc_usb;run xc_stock", '),
	('	reserved = {b"xc_stock": STOCK, b"xc_usb": USB_BOOT, ', '	reserved = {b"xc_stock": STOCK, b"xc_usb": USB_BOOT, b"xc_sd": SD_BOOT, '),
)


def patchBootenv(data):
	for old, new in ENV_EDITS:
		if data.count(old) != 1:
			raise ValueError("bootenv.py: anchor not found: " + old.strip())
		data = data.replace(old, new, 1)
	return data
