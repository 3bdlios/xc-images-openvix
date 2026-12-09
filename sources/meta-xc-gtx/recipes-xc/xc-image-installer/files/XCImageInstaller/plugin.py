# XC Image Installer: installs an XC image (OpenATV, OpenBH) from the XC image
# list on a multiboot slot of the XC X-CYBER, never on the running one.
from bz2 import BZ2Decompressor
from errno import EIO, EUCLEAN
from json import loads
from os import listdir, makedirs, remove, rename, rmdir, stat, statvfs, sync, unlink
from os.path import basename, exists, getsize, isdir, islink, ismount, join, realpath
from concurrent.futures import ThreadPoolExecutor
from os import cpu_count
from re import finditer, findall, search, sub
from subprocess import PIPE, Popen, call, check_output
from threading import Thread
from time import time
from urllib.request import Request, urlopen
from zipfile import ZipFile

from enigma import addFont, eListboxPythonMultiContent, eSize, eTimer, getDesktop, gFont, RT_HALIGN_LEFT, RT_HALIGN_RIGHT, RT_VALIGN_CENTER

from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList
from Components.MultiContent import MultiContentEntryText
from Plugins.Plugin import PluginDescriptor
from Screens.ChoiceBox import ChoiceBox
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.Standby import TryQuitMainloop

VERSION = "1.3"
IMAGES_URL = "https://raw.githubusercontent.com/3bdlios/xc-images/main/json/xcyber"
WORK = "/tmp/xc-image-installer"
USER_AGENT = "XC-Image-Installer/" + VERSION
SLOT_DIR = r"^linuxrootfs([1-8])$"
CORES = max(1, min(4, cpu_count() or 1))
CHANNEL_FILES = ("lamedb", "lamedb5", "blacklist", "whitelist")
NETWORK_FILES = ("/etc/network/interfaces", "/etc/wpa_supplicant.conf", "/etc/wpa_supplicant.wlan0.conf", "/etc/resolv.conf")

# Colours, 0xRRGGBB for the lists and #AARRGGBB for the skin.
WHITE = 0xF0F6FC
GREY = 0x8B949E
BLUE = 0x58A6FF
GREEN = 0x3FB950
AMBER = 0xD29922
DIM = 0x484F58

FHD = getDesktop(0).size().width() >= 1920
try:
	addFont("/usr/share/fonts/Roboto-Bold.ttf", "XCIBold", 100, False)
	BOLD = "XCIBold"
except Exception:
	BOLD = "Regular"


def s(value):  # The skin is drawn for 1920x1080, HD skins get two thirds.
	return int(value if FHD else value * 2 // 3)


def run(cmd):
	try:
		return check_output(cmd, text=True, stderr=PIPE).strip()
	except Exception:
		return ""


def readText(path):
	try:
		with open(path) as f:
			return f.read()
	except Exception:
		return ""


def imageInfo(root):
	"""(name, date) of the image in root, ("", "") when the slot is empty."""
	text = readText(join(root, "etc/image-version"))
	if not text:
		return ("", "") if not exists(join(root, "usr/bin/enigma2")) else ("Enigma2", "")
	info = {}
	for line in text.splitlines():
		if "=" in line:
			key, value = line.split("=", 1)
			info.setdefault(key.strip().lower(), value.strip())
	distro = {"openatv": "OpenATV", "openbh": "OpenBH"}.get(info.get("distro", "").lower(), info.get("distro", "") or info.get("creator", "Enigma2"))
	name = ("%s %s" % (distro, info.get("imageversion", "") or info.get("version", ""))).strip()
	build = info.get("imagebuild", "") or info.get("compile-date", "")
	date = "%s-%s-%s" % (build[:4], build[4:6], build[6:8]) if len(build) >= 8 and build[:8].isdigit() else ""
	return (name, date)


def mountOf(device):
	for line in readText("/proc/mounts").splitlines():
		parts = line.split()
		if len(parts) > 1 and parts[0] == device:
			return parts[1].replace("\\040", " ")
	return ""


def diskOf(partition):  # /dev/sda2 -> sda, /dev/mmcblk0p2 -> mmcblk0
	name = basename(partition)
	return sub(r"p?\d+$", "", name) if name.startswith(("mmcblk", "nvme")) else sub(r"\d+$", "", name)


class Boot:
	"""The XC boot partition (XCBOOT) of the running image and its STARTUP_N slots."""

	def __init__(self):
		self.error = ""
		self.mounts = []
		self.path = ""
		self.slots = []
		self.rootDevice = ""
		self.rootPath = ""
		cmdline = readText("/proc/cmdline")
		match = search(r"root=UUID=(\S+)", cmdline)
		self.rootDevice = run(["blkid", "-U", match.group(1)]) if match else ""
		if not self.rootDevice:
			self.error = "The partition of the running image was not found."
			return
		disk = diskOf(self.rootDevice)
		boot = ""
		for line in run(["blkid"]).splitlines():
			if 'LABEL="XCBOOT"' in line and diskOf(line.split(":", 1)[0]) == disk:
				boot = line.split(":", 1)[0]
		if not boot:
			self.error = "This receiver does not start from an XC multiboot drive."
			return
		self.path = mountOf(boot) or self.mount(boot, "boot", "vfat")
		self.rootPath = self.mount(self.rootDevice, "root", None)
		if not self.path or not self.rootPath:
			self.error = "The XC boot drive could not be mounted."
			return
		running = stat("/")
		for n in range(1, 9):
			line = readText(join(self.path, "STARTUP_%d" % n)).strip()
			sub_ = search(r"rootsubdir=(\S+)", line)
			if not line or not sub_ or not search(SLOT_DIR, sub_.group(1)) or "root=UUID=%s" % match.group(1) not in line:
				continue
			root = join(self.rootPath, sub_.group(1))
			isRunning = False
			if isdir(root):
				st = stat(root)
				isRunning = (st.st_dev, st.st_ino) == (running.st_dev, running.st_ino)
			name, date = imageInfo(root) if isdir(root) else ("", "")
			self.slots.append({"slot": n, "dir": sub_.group(1), "root": root, "running": isRunning, "name": name, "date": date})
		if not self.slots:
			self.error = "No multiboot slots were found on the XC boot drive."

	def mount(self, device, name, fstype):
		path = join(WORK, name)
		makedirs(path, exist_ok=True)
		while ismount(path):  # Left over when Enigma2 stopped while the installer was open.
			if call(["umount", path]) != 0:
				break
		cmd = ["mount"] + (["-t", fstype] if fstype else []) + [device, path]
		if call(cmd) == 0:
			self.mounts.append(path)
			return path
		return ""

	def close(self):
		sync()
		for path in reversed(self.mounts):
			call(["umount", path])
			try:
				rmdir(path)
			except OSError:
				pass
		self.mounts = []

	def setDefault(self, slot):
		"""The next start boots slot, as Boot another slot of Enigma2."""
		data = readText(join(self.path, "STARTUP_%d" % slot))
		with open(join(self.path, "STARTUP"), "w") as f:
			f.write(data)
		config = join(self.path, "bootconfig.txt")
		text = readText(config)
		if text:
			with open(config, "w") as f:
				f.write(sub(r"(?m)^default=\d+", "default=%d" % (slot - 1), text))
		sync()

	def keepBootable(self, slot):
		"""After slot is emptied: when it was the default start, the running image becomes the default."""
		if readText(join(self.path, "STARTUP")).strip() == readText(join(self.path, "STARTUP_%d" % slot)).strip():
			running = [x["slot"] for x in self.slots if x["running"]]
			if running:
				self.setDefault(running[0])

	def setTitle(self, slot, title):
		"""The name of slot in the XC boot menu."""
		config = join(self.path, "bootconfig.txt")
		lines = readText(config).splitlines(True)
		for i, line in enumerate(lines):
			if line.startswith("cmd=") and "rootsubdir=linuxrootfs%d " % slot in line + " " and i and lines[i - 1].startswith("["):
				lines[i - 1] = "[%s]\n" % title
				with open(config, "w") as f:
					f.write("".join(lines))
				sync()
				return


# What BLUE on a slot copies from the running image.
COPY_CHANNELS, COPY_TUNER, COPY_NETWORK, COPY_SETTINGS, COPY_SOFTCAM, COPY_PLUGINS = "channels", "tuner", "network", "settings", "softcam", "plugins"
COPY_PARTS = (
	(COPY_CHANNELS, "Channels and bouquets", "All satellites, bouquets and the satellite list"),
	(COPY_TUNER, "Tuner setup", "Dish, DiSEqC and motor positions"),
	(COPY_NETWORK, "Network", "LAN, WLAN and DNS"),
	(COPY_SETTINGS, "All other settings", "Every Enigma2 setting, the skin only when the other image has it"),
	(COPY_SOFTCAM, "OSCam", "The program, its settings and the active softcam"),
	(COPY_PLUGINS, "Plugins", "The plugins you added, with what they need"),
)
COPY_DEFAULT = (COPY_CHANNELS, COPY_TUNER, COPY_NETWORK)
PLUGIN_DIRS = ("usr/lib/enigma2/python/Plugins/Extensions", "usr/lib/enigma2/python/Plugins/SystemPlugins")
OPKG = "var/lib/opkg"
NOT_COPIED = ("AmlFRQ", "AtileHD", "MyMetrixLite", "QuadPip", "RecoveryManager", "TranscodingSettings", "XCImageInstaller")


def readStatus(root):
	"""{package: stanza} of the opkg status of the image in root ("/" for the running one)."""
	packages = {}
	for stanza in readText(join(root, OPKG, "status")).split("\n\n"):
		match = search(r"(?m)^Package: (\S+)", stanza)
		if match and "install ok installed" in stanza:
			packages[match.group(1)] = stanza.strip("\n")
	return packages


def field(stanza, name):
	match = search(r"(?m)^%s: (.*)$" % name, stanza)
	return match.group(1) if match else ""


def names(value):  # "a (>= 1), b | c" -> [a, b]
	return [part.split("|")[0].split("(")[0].strip() for part in value.split(",") if part.strip()]


FEED_ALL = "https://raw.githubusercontent.com/3bdlios/xc-images/main/feed/all"
PACKAGE = "enigma2-plugin-extensions-xcimageinstaller"


def versionKey(version):
	return [int(x) for x in findall(r"\d+", version)]


def installedVersion():
	stanza = readStatus("/").get(PACKAGE, "")
	return field(stanza, "Version") if stanza else VERSION


def latestVersion():
	"""(version, file) of the plugin in the XC feed, None when it is not newer than the installed one."""
	from gzip import decompress
	data = decompress(urlopen(Request(FEED_ALL + "/Packages.gz?t=%d" % time(), headers={"User-Agent": USER_AGENT}), timeout=15).read()).decode(errors="replace")
	for stanza in data.split("\n\n"):
		if field(stanza, "Package") == PACKAGE:
			version, file = field(stanza, "Version"), field(stanza, "Filename")
			if versionKey(version) > versionKey(installedVersion()):
				return (version, file)
	return None


class Updater(Thread):
	"""Downloads the newer plugin from the XC feed and installs it with opkg."""

	def __init__(self, version, file):
		Thread.__init__(self)
		self.daemon = True
		self.version, self.file = version, file
		self.step = "Updating XC Image Installer to %s..." % version
		self.progress = 0
		self.detail = ""
		self.error = ""
		self.done = False
		self.writing = True
		self.slot = None

	def run(self):
		path = "/tmp/xc-image-installer-update.ipk"
		try:
			data = urlopen(Request(FEED_ALL + "/" + self.file, headers={"User-Agent": USER_AGENT}), timeout=60).read()
			with open(path, "wb") as f:
				f.write(data)
			self.progress = 50
			result = Popen(["opkg", "install", "--force-reinstall", path], stdout=PIPE, stderr=PIPE)
			out, err = result.communicate()
			if result.returncode != 0:
				raise Exception((err or out).decode(errors="replace").strip().splitlines()[-1] if (err or out) else "opkg failed")
			self.progress = 100
		except Exception as e:
			self.error = str(e) or e.__class__.__name__
		try:
			remove(path)
		except OSError:
			pass
		self.done = True


def pluginCandidates():
	"""(folder, name, package) of the plugins the user added to the running image and another image can run."""
	source = readStatus("/")
	info = join("/", OPKG, "info")
	owners = {}
	for name in listdir(info):
		if name.endswith(".list"):
			for line in readText(join(info, name)).splitlines():
				for folder in PLUGIN_DIRS:
					if line.startswith("/" + folder + "/"):
						owners.setdefault(line[len(folder) + 2:].split("/")[0], name[:-5])
	# Installed after the image itself (most packages share its install time).
	times = [field(stanza, "Installed-Time") for stanza in source.values()]
	base = int(max(set(times), key=times.count) or 0) if times else 0
	added = lambda package: package in source and int(field(source[package], "Installed-Time") or 0) > base + 3600
	plugins = []
	for folder in PLUGIN_DIRS:
		for name in sorted(listdir("/" + folder)):
			if name in NOT_COPIED or name.startswith((".", "__")) or not isdir(join("/", folder, name)):
				continue
			owner = owners.get(name)
			if owner and not added(owner):  # Part of this image, the other image has its own.
				continue
			if owner and search(r"(?m)^(OE: enigma2|Source: enigma2\.bb)$", readText(join(info, owner + ".control"))):
				continue  # Built with the Enigma2 of this image, it does not run with another one.
			plugins.append((folder, name, owner))
	return plugins


class Copier(Thread):
	"""Copies channels, tuner and network, all settings, the softcam and the plugins of the running image to a slot."""

	def __init__(self, root, parts, selected=()):
		Thread.__init__(self)
		self.daemon = True
		self.root = root
		self.parts = parts
		self.selected = list(selected)
		self.step = "Copying..."
		self.progress = 0
		self.detail = ""
		self.error = ""
		self.done = False
		self.copied = []

	def run(self):
		try:
			saveSettings()
			if COPY_SETTINGS in self.parts:
				self.step = "Copying all settings..."
				self.settings()
			small = [x for x in (COPY_CHANNELS, COPY_TUNER, COPY_NETWORK) if x in self.parts]
			if small:
				self.step = "Copying %s..." % ", ".join(label(x).lower() for x in small)
				copySettings(self.root, small)
				self.copied += [label(x).lower() for x in small]
			self.progress = 20
			if COPY_SOFTCAM in self.parts:
				self.step = "Copying OSCam..."
				self.softcam()
			self.progress = 30
			if COPY_PLUGINS in self.parts and self.selected:
				self.plugins()
			sync()
			self.progress = 100
		except Exception as e:
			self.error = str(e) or e.__class__.__name__
		self.done = True

	def settings(self):
		lines = readText("/etc/enigma2/settings").splitlines(True)
		skin = search(r"(?m)^config\.skin\.primary_skin=(\S+)/", "".join(lines))
		if skin and not isdir(join(self.root, "usr/share/enigma2", skin.group(1))):  # A skin the other image does not have.
			lines = [line for line in lines if not line.startswith("config.skin.")]
		makedirs(join(self.root, "etc/enigma2"), exist_ok=True)
		with open(join(self.root, "etc/enigma2/settings"), "w") as f:
			f.write("".join(lines))
		self.copied.append("all settings")

	def softcam(self):
		if isdir("/etc/tuxbox/config"):
			makedirs(join(self.root, "etc/tuxbox/config"), exist_ok=True)
			call(["cp", "-a", "/etc/tuxbox/config/.", join(self.root, "etc/tuxbox/config/")])
		cams = [n for n in listdir("/usr/bin") if n.lower().startswith(("oscam", "ncam"))]
		for name in cams:
			call(["cp", "-a", join("/usr/bin", name), join(self.root, "usr/bin", name)])
		scripts = [n for n in listdir("/etc/init.d") if n.startswith("softcam.") and n != "softcam.None"]
		for name in scripts:
			call(["cp", "-a", join("/etc/init.d", name), join(self.root, "etc/init.d", name)])
		active = realpath("/etc/init.d/softcam")
		if basename(active) in scripts:  # The same softcam starts in the other image.
			link = join(self.root, "etc/init.d/softcam")
			if islink(link) or exists(link):
				unlink(link)
			call(["ln", "-s", basename(active), link])
		self.copied.append("OSCam (%s)" % ", ".join(cams) if cams else "OSCam settings")

	def plugins(self):
		source, target = readStatus("/"), readStatus(self.root)
		provided = set(target)
		for stanza in target.values():
			provided.update(names(field(stanza, "Provides")))
		info = join("/", OPKG, "info")
		plugins = [x for x in pluginCandidates() if x[1] in self.selected and not exists(join(self.root, x[0], x[1]))]
		# The packages of the plugins with what they need and the other image does not have.
		todo = [owner for folder, name, owner in plugins if owner and owner not in provided]
		packages = []
		while todo:
			package = todo.pop(0)
			if package in packages or package in provided or package not in source:
				continue
			packages.append(package)
			todo += names(field(source[package], "Depends"))
		total = len(packages) + len(plugins) or 1
		count = 0
		for package in packages:
			self.step = "Copying %s..." % package
			for line in readText(join(info, package + ".list")).splitlines():
				path = line.split("\t")[0].strip()
				if path.startswith("/") and (islink(path) or exists(path)) and not (islink(join(self.root, path[1:])) or exists(join(self.root, path[1:]))):
					makedirs(join(self.root, path[1:].rsplit("/", 1)[0]), exist_ok=True)
					call(["cp", "-a", path, join(self.root, path[1:])])
			for name in listdir(info):  # opkg of the other image knows the package, so it can update or remove it.
				if name.startswith(package + "."):
					call(["cp", "-a", join(info, name), join(self.root, OPKG, "info", name)])
			with open(join(self.root, OPKG, "status"), "a") as f:
				f.write("\n" + source[package] + "\n")
			count += 1
			self.progress = 30 + 70 * count // total
		for folder, name, owner in plugins:  # Plugins installed without opkg.
			if not owner:
				call(["cp", "-a", join("/", folder, name), join(self.root, folder, name)])
			count += 1
			self.progress = 30 + 70 * count // total
		self.copied.append("%d plugins" % len(plugins))
		self.plugins_ = [name for folder, name, owner in plugins]


def label(part):
	return dict((key, name) for key, name, info in COPY_PARTS)[part]


def saveSettings():
	try:  # Enigma2 keeps changed settings in memory until it stops.
		from Components.config import configfile
		configfile.save()
	except Exception:
		pass


class Deleter(Thread):
	"""Empties a slot that is not running (the same checks as before an install)."""

	def __init__(self, slot, rootPath):
		Thread.__init__(self)
		self.daemon = True
		self.slot = slot
		self.installer = Installer(None, slot, rootPath, [])
		self.step = "Deleting slot %d..." % slot["slot"]
		self.progress = 0
		self.detail = ""
		self.error = ""
		self.done = False
		self.writing = True
		self.damaged = ""

	def run(self):
		try:
			self.installer.wipe()
			self.damaged = self.installer.damaged
			sync()
			self.progress = 100
		except Exception as e:
			self.error = str(e) or e.__class__.__name__
		self.done = True


class ParallelFailed(Exception):
	pass


def unpackStream(data, a, b):
	"""One whole bzip2 stream, None when the cut was not at a stream start."""
	bz = BZ2Decompressor()
	try:
		out = bz.decompress(data[a:b])
	except Exception:
		return None
	return out if bz.eof and not bz.unused_data else None


class Installer(Thread):
	"""Downloads, checks and writes one image on a slot that is not running."""

	def __init__(self, image, slot, rootPath, copyParts, copyPlugins=()):
		Thread.__init__(self)
		self.daemon = True
		self.image = image
		self.slot = slot
		self.rootPath = rootPath
		self.copyParts = copyParts
		self.copyPlugins = copyPlugins
		self.step = "Connecting..."
		self.progress = 0
		self.detail = ""
		self.error = ""
		self.done = False
		self.cancel = False
		self.writing = False
		self.damaged = ""

	def run(self):
		try:
			self.install()
		except Exception as e:
			self.error = str(e) or e.__class__.__name__
		self.done = True

	def install(self):
		folder = join(self.rootPath, "images")
		makedirs(folder, exist_ok=True)
		zipPath = join(folder, basename(self.image["file"]))
		size = self.image["size"]
		vfs = statvfs(self.rootPath)
		need = size * 5  # The zip and the unpacked image, which is about four times as big.
		if vfs.f_bavail * vfs.f_frsize < need:
			raise Exception("Not enough free space: %d MB needed." % (need // 1048576))
		if not exists(zipPath) or getsize(zipPath) != size:
			self.download(zipPath, size)
		if self.cancel:
			return
		self.step = "Checking the image..."
		self.progress = 0
		with ZipFile(zipPath) as z:
			members = [i for i in z.infolist() if i.filename.endswith("rootfs.tar.bz2")]
			if len(members) != 1 or not any(i.filename.endswith("kernel.bin") for i in z.infolist()):
				raise Exception("This zip file is not a multiboot image.")
			self.writing = True
			self.wipe()
			self.extract(z, members[0])
		if self.copyParts:
			copier = Copier(self.slot["root"], self.copyParts, self.copyPlugins)
			copier.run()
			if copier.error:
				raise Exception("The image is installed, but copying failed: %s" % copier.error)
		self.step = "Finishing..."
		sync()
		try:
			remove(zipPath)
		except OSError:
			pass
		self.progress = 100

	def download(self, path, size):
		self.step = "Downloading %s" % self.image["title"]
		part = path + ".part"
		response = urlopen(Request(self.image["link"], headers={"User-Agent": USER_AGENT}), timeout=30)
		got = 0
		start = time()
		with open(part, "wb") as f:
			while not self.cancel:
				block = response.read(262144)
				if not block:
					break
				f.write(block)
				got += len(block)
				self.progress = got * 100 // size if size else 0
				speed = got / max(time() - start, 0.1)
				left = (size - got) / speed if speed else 0
				self.detail = "%d / %d MB   %.1f MB/s   %d:%02d left" % (got // 1048576, size // 1048576, speed / 1048576, left // 60, left % 60)
		if self.cancel:
			unlink(part)
			return
		if size and got != size:
			unlink(part)
			raise Exception("The download is incomplete (%d of %d MB)." % (got // 1048576, size // 1048576))
		call(["mv", "-f", part, path])
		self.detail = ""

	def wipe(self):
		root = self.slot["root"]
		real = realpath(root)
		running = stat("/")
		if not search(SLOT_DIR, basename(real)) or realpath(join(real, "..")) != realpath(self.rootPath):
			raise Exception("Refused: %s is not a slot folder." % real)
		if isdir(real):
			st = stat(real)
			if (st.st_dev, st.st_ino) == (running.st_dev, running.st_ino):
				raise Exception("Refused: slot %d is the running image." % self.slot["slot"])
		self.step = "Clearing slot %d..." % self.slot["slot"]
		self.progress = 0
		makedirs(real, exist_ok=True)
		try:
			for name in listdir(real):
				path = join(real, name)
				if isdir(path) and not islink(path):
					call(["rm", "-rf", "--", path])
				else:
					unlink(path)
			left = listdir(real)
		except OSError as e:
			if e.errno not in (EUCLEAN, EIO):
				raise
			left = True
		if left:  # Damaged files the drive refuses to delete: the whole folder goes aside, the image goes into a new one.
			aside = join(self.rootPath, ".xc-damaged-%s-%d" % (basename(real), time()))
			rename(real, aside)
			makedirs(real)
			self.damaged = aside

	def extract(self, z, member):
		self.step = "Writing %s on slot %d..." % (self.image["title"], self.slot["slot"])
		with z.open(member) as f:
			data = f.read()
		try:
			self.extractParallel(data)
		except ParallelFailed:
			self.wipe()
			self.step = "Writing %s on slot %d..." % (self.image["title"], self.slot["slot"])
			self.extractStream(z, member)
		if not exists(join(self.slot["root"], "usr/bin/enigma2")):
			raise Exception("The written image has no Enigma2.")
		self.detail = ""

	def extractParallel(self, data):
		"""Images packed in parallel (pbzip2/lbzip2) hold one bzip2 stream per block, so all cores unpack."""
		starts = [m.start() for m in finditer(rb"BZh[1-9]1AY&SY", data)]
		if len(starts) < 8 or starts[0] != 0:
			raise ParallelFailed()
		bounds = list(zip(starts, starts[1:] + [len(data)]))
		tar = Popen(["tar", "-xf", "-", "-C", realpath(self.slot["root"])], stdin=PIPE, stderr=PIPE)
		done = 0
		try:
			with ThreadPoolExecutor(max_workers=CORES) as pool:
				pending = []
				index = 0
				while index < len(bounds) or pending:
					while index < len(bounds) and len(pending) < CORES * 2:
						a, b = bounds[index]
						pending.append((b - a, pool.submit(unpackStream, data, a, b)))
						index += 1
					size, future = pending.pop(0)
					out = future.result()
					if out is None:
						raise ParallelFailed()
					tar.stdin.write(out)
					done += size
					self.progress = min(99, done * 100 // len(data))
					self.detail = "%d / %d MB" % (done // 1048576, len(data) // 1048576)
			tar.stdin.close()
		except (ParallelFailed, BrokenPipeError):
			tar.kill()
			tar.wait()
			raise ParallelFailed()
		error = tar.stderr.read().decode(errors="replace").strip()
		if tar.wait() != 0:
			raise Exception("Writing the image failed: %s" % (error.splitlines()[-1] if error else "tar"))

	def extractStream(self, z, member):
		tar = Popen(["tar", "-xf", "-", "-C", realpath(self.slot["root"])], stdin=PIPE, stderr=PIPE)
		bz = BZ2Decompressor()
		read = 0
		total = member.compress_size or 1
		try:
			with z.open(member) as f:
				while True:
					block = f.read(1048576)
					if not block:
						break
					read += len(block)
					while block:  # Images packed in parallel hold several bzip2 streams one after the other.
						if bz.eof:
							bz = BZ2Decompressor()
						tar.stdin.write(bz.decompress(block))
						block = bz.unused_data if bz.eof else b""
					self.progress = min(99, read * 100 // max(member.file_size, 1))
					self.detail = "%d / %d MB" % (read // 1048576, member.file_size // 1048576)
			tar.stdin.close()
		except BrokenPipeError:
			pass
		error = tar.stderr.read().decode(errors="replace").strip()
		if tar.wait() != 0:
			raise Exception("Writing the image failed: %s" % (error.splitlines()[-1] if error else "tar"))



def isChannelFile(name):
	return name in CHANNEL_FILES or name.endswith((".tv", ".radio"))


def copySettings(root, parts=COPY_DEFAULT):
	"""The channels and bouquets, the tuner setup and the network of the running image to the image in root."""
	makedirs(join(root, "etc/enigma2"), exist_ok=True)
	if COPY_CHANNELS in parts:
		for name in listdir(join(root, "etc/enigma2")):  # The same channel list as the running image, not a mix.
			if isChannelFile(name):
				unlink(join(root, "etc/enigma2", name))
		for name in [n for n in listdir("/etc/enigma2") if isChannelFile(n)]:
			call(["cp", "-p", join("/etc/enigma2", name), join(root, "etc/enigma2", name)])
		if exists("/etc/tuxbox/satellites.xml"):
			makedirs(join(root, "etc/tuxbox"), exist_ok=True)
			call(["cp", "-p", "/etc/tuxbox/satellites.xml", join(root, "etc/tuxbox/satellites.xml")])
	if COPY_TUNER in parts:
		# The tuner setup (dish, DiSEqC, motor positions) only, the rest of the settings stays as it is.
		nims = [line for line in readText("/etc/enigma2/settings").splitlines(True) if line.startswith("config.Nims.")]
		if nims:
			target = join(root, "etc/enigma2/settings")
			kept = [line for line in readText(target).splitlines(True) if not line.startswith("config.Nims.")]
			with open(target, "w") as f:
				f.write("".join(kept + nims))
	if COPY_NETWORK in parts:
		for path in NETWORK_FILES:
			if exists(path):
				makedirs(join(root, path[1:].rsplit("/", 1)[0]), exist_ok=True)
				call(["cp", "-p", path, join(root, path[1:])])


def accent(name):
	return {"OpenBH": 0xA371F7, "OpenATV": BLUE}.get(name.split(" ")[0], GREY)


def imageEntry(image):
	w = s(700)
	return [image,
		MultiContentEntryText(pos=(0, s(16)), size=(s(6), s(72)), font=0, text="", backcolor=accent(image["title"]), backcolor_sel=accent(image["title"])),
		MultiContentEntryText(pos=(s(28), s(12)), size=(w - s(56), s(44)), font=0, flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text=image["title"], color=WHITE, color_sel=WHITE),
		MultiContentEntryText(pos=(s(28), s(58)), size=(w - s(56), s(34)), font=1, flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text=image["subtitle"], color=GREY, color_sel=0xC9D1D9),
		MultiContentEntryText(pos=(w - s(230), s(12)), size=(s(200), s(44)), font=1, flags=RT_HALIGN_RIGHT | RT_VALIGN_CENTER, text=image["sizeText"], color=GREY, color_sel=0xC9D1D9),
	]


def slotEntry(slot):
	w = s(700)
	if slot["running"]:
		text, color, tag, tagColor = slot["name"] or "Enigma2", DIM, "RUNNING", AMBER
	elif slot["name"]:
		text, color, tag, tagColor = slot["name"], accent(slot["name"]), slot["date"], GREY
	else:
		text, color, tag, tagColor = "Empty", GREEN, "", GREY
	return [slot,
		MultiContentEntryText(pos=(s(28), 0), size=(s(130), s(55)), font=0, flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text="Slot %d" % slot["slot"], color=GREY if not slot["running"] else DIM, color_sel=WHITE),
		MultiContentEntryText(pos=(s(170), 0), size=(s(330), s(55)), font=0, flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text=text, color=color, color_sel=WHITE if not slot["running"] else DIM),
		MultiContentEntryText(pos=(s(500), 0), size=(s(172), s(55)), font=1, flags=RT_HALIGN_RIGHT | RT_VALIGN_CENTER, text=tag, color=tagColor, color_sel=tagColor),
	]


def choiceEntry(key, name, info, checked):
	w = s(900)
	box = BLUE if checked else 0x30363D
	return [key,
		MultiContentEntryText(pos=(s(28), s(27)), size=(s(30), s(30)), font=0, text="", backcolor=box, backcolor_sel=box),
		MultiContentEntryText(pos=(s(34), s(33)), size=(s(18), s(18)), font=0, text="", backcolor=0x0D1117 if not checked else BLUE, backcolor_sel=0x1F3A5F if not checked else BLUE),
		MultiContentEntryText(pos=(s(84), s(8)), size=(w - s(110), s(40)), font=0, flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text=name, color=WHITE if checked else GREY, color_sel=WHITE),
		MultiContentEntryText(pos=(s(84), s(46)), size=(w - s(110), s(32)), font=1, flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text=info, color=GREY if checked else DIM, color_sel=0xC9D1D9),
	]


class XCCopyChoice(Screen):
	"""Check what is copied from the running image: OK checks, GREEN accepts."""
	skin = """
	<screen name="XCCopyChoice" position="center,center" size="%(W)d,%(H)d" flags="wfNoBorder" backgroundColor="#000d1117">
		<eLabel position="0,0" size="%(W)d,%(H)d" backgroundColor="#000d1117" zPosition="-2" />
		<eLabel position="0,0" size="%(W)d,%(h4)d" backgroundColor="#002f81f7" />
		<widget name="title" position="%(m)d,%(ty)d" size="%(tw)d,%(th)d" font="%(B)s;%(f36)d" valign="center" foregroundColor="#00f0f6fc" backgroundColor="#000d1117" transparent="1" />
		<widget name="list" position="%(m)d,%(ly)d" size="%(lw)d,%(lh)d" backgroundColor="#000d1117" backgroundColorSelected="#001f3a5f" scrollbarMode="showOnDemand" />
		<eLabel position="%(m)d,%(fy)d" size="%(lw)d,%(h1)d" backgroundColor="#0030363d" />
		<widget name="key_red" position="%(k1)d,%(ky)d" size="%(kw)d,%(kh)d" font="Regular;%(f24)d" halign="center" valign="center" foregroundColor="#00e6edf3" backgroundColor="#000d1117" transparent="1" />
		<eLabel position="%(u1)d,%(uy)d" size="%(uw)d,%(h4)d" backgroundColor="#00f85149" />
		<widget name="key_green" position="%(k2)d,%(ky)d" size="%(kw)d,%(kh)d" font="Regular;%(f24)d" halign="center" valign="center" foregroundColor="#00e6edf3" backgroundColor="#000d1117" transparent="1" />
		<eLabel position="%(u2)d,%(uy)d" size="%(uw)d,%(h4)d" backgroundColor="#003fb950" />
		<widget name="key_yellow" position="%(k3)d,%(ky)d" size="%(kw)d,%(kh)d" font="Regular;%(f24)d" halign="center" valign="center" foregroundColor="#00e6edf3" backgroundColor="#000d1117" transparent="1" />
		<eLabel position="%(u3)d,%(uy)d" size="%(uw)d,%(h4)d" backgroundColor="#00d29922" />
	</screen>"""

	def __init__(self, session, title, checked, accept, items=COPY_PARTS):
		self.choices = list(items)
		W, m, row = s(1000), s(50), s(84)
		lh = row * max(1, min(7, len(self.choices)))
		H = s(120) + lh + s(140)
		kw = (W - 2 * m) // 3
		self.skin = XCCopyChoice.skin % {
			"W": W, "H": H, "m": m, "B": BOLD, "h1": s(1), "h4": s(4), "f24": s(24), "f36": s(36),
			"ty": s(30), "th": s(60), "tw": W - 2 * m, "ly": s(110), "lw": W - 2 * m, "lh": lh,
			"fy": s(110) + lh + s(20), "ky": H - s(96), "kh": s(52), "kw": kw, "uy": H - s(42), "uw": kw - s(80),
			"k1": m, "k2": m + kw, "k3": m + 2 * kw, "u1": m + s(40), "u2": m + kw + s(40), "u3": m + 2 * kw + s(40),
		}
		Screen.__init__(self, session)
		self.setTitle(title)
		self.checked = [key for key, name, info in self.choices if key in checked]
		self["title"] = Label(title)
		self["list"] = MenuList([], enableWrapAround=True, content=eListboxPythonMultiContent)
		self["list"].l.setFont(0, gFont(BOLD, s(30)))
		self["list"].l.setFont(1, gFont("Regular", s(22)))
		self["list"].l.setItemHeight(row)
		self["key_red"] = Label("Cancel")
		self["key_green"] = Label(accept)
		self["key_yellow"] = Label("")
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"ok": self.toggle,
			"cancel": lambda: self.close(None),
			"red": lambda: self.close(None),
			"green": lambda: self.close([key for key, name, info in self.choices if key in self.checked]),
			"yellow": self.all,
		}, -1)
		self.onLayoutFinish.append(self.build)

	def build(self):
		index = self["list"].getSelectionIndex() if self["list"].list else 0
		self["list"].setList([choiceEntry(key, name, info, key in self.checked) for key, name, info in self.choices])
		self["list"].moveToIndex(index)
		self["key_yellow"].setText("Check none" if len(self.checked) == len(self.choices) else "Check all")

	def toggle(self):
		item = self["list"].getCurrent()
		if item:
			key = item[0]
			self.checked = [x for x in self.checked if x != key] if key in self.checked else self.checked + [key]
			self.build()

	def all(self):
		self.checked = [] if len(self.checked) == len(self.choices) else [key for key, name, info in self.choices]
		self.build()


class XCImageInstaller(Screen):
	skin = """
	<screen name="XCImageInstaller" position="center,center" size="%(W)d,%(H)d" flags="wfNoBorder" backgroundColor="#00000000">
		<eLabel position="0,0" size="%(W)d,%(H)d" backgroundColor="#000d1117" zPosition="-2" />
		<eLabel position="0,0" size="%(W)d,%(h4)d" backgroundColor="#002f81f7" />
		<widget name="title" position="%(m)d,%(t1)d" size="%(tw)d,%(t1h)d" font="%(B)s;%(f46)d" foregroundColor="#00f0f6fc" backgroundColor="#000d1117" transparent="1" />
		<widget name="subtitle" position="%(m)d,%(t2)d" size="%(tw)d,%(t2h)d" font="Regular;%(f26)d" foregroundColor="#008b949e" backgroundColor="#000d1117" transparent="1" />
		<widget name="running" position="%(rx)d,%(t1)d" size="%(rw)d,%(t1h)d" font="Regular;%(f26)d" halign="right" valign="center" foregroundColor="#00d29922" backgroundColor="#000d1117" transparent="1" />

		<eLabel position="%(m)d,%(cy)d" size="%(cw)d,%(ch)d" backgroundColor="#00161b22" zPosition="-1" />
		<eLabel position="%(c2)d,%(cy)d" size="%(cw)d,%(ch)d" backgroundColor="#00161b22" zPosition="-1" />
		<widget name="step1" position="%(lx)d,%(hy)d" size="%(lw)d,%(hh)d" font="%(B)s;%(f30)d" valign="center" foregroundColor="#00f0f6fc" backgroundColor="#00161b22" />
		<widget name="step2" position="%(l2)d,%(hy)d" size="%(lw)d,%(hh)d" font="%(B)s;%(f30)d" valign="center" foregroundColor="#00f0f6fc" backgroundColor="#00161b22" />
		<widget name="line1" position="%(lx)d,%(uy)d" size="%(ul)d,%(h3)d" backgroundColor="#002f81f7" />
		<widget name="line2" position="%(l2)d,%(uy)d" size="%(ul)d,%(h3)d" backgroundColor="#002f81f7" />
		<widget name="images" position="%(ix)d,%(ly)d" size="%(iw)d,%(lh)d" backgroundColor="#00161b22" backgroundColorSelected="#001f3a5f" scrollbarMode="showOnDemand" transparent="0" />
		<widget name="slots" position="%(i2)d,%(ly)d" size="%(iw)d,%(lh)d" backgroundColor="#00161b22" backgroundColorSelected="#001f3a5f" scrollbarMode="showOnDemand" transparent="0" />
		<widget name="message" position="%(ix)d,%(my)d" size="%(iw)d,%(mh)d" font="Regular;%(f28)d" halign="center" valign="center" foregroundColor="#008b949e" backgroundColor="#00161b22" zPosition="2" />

		<widget name="status" position="%(m)d,%(sy)d" size="%(sw)d,%(sh)d" font="%(B)s;%(f30)d" valign="center" foregroundColor="#00f0f6fc" backgroundColor="#000d1117" transparent="1" />
		<widget name="percent" position="%(px)d,%(sy)d" size="%(pw)d,%(sh)d" font="%(B)s;%(f30)d" halign="right" valign="center" foregroundColor="#0058a6ff" backgroundColor="#000d1117" transparent="1" />
		<eLabel position="%(m)d,%(by)d" size="%(bw)d,%(bh)d" backgroundColor="#0021262d" />
		<widget name="progress" position="%(m)d,%(by)d" size="%(bw)d,%(bh)d" backgroundColor="#002f81f7" zPosition="1" />
		<widget name="detail" position="%(m)d,%(dy)d" size="%(bw)d,%(dh)d" font="Regular;%(f24)d" valign="center" foregroundColor="#008b949e" backgroundColor="#000d1117" transparent="1" />

		<eLabel position="%(m)d,%(fy)d" size="%(bw)d,%(h1)d" backgroundColor="#0030363d" />
		<widget name="key_red" position="%(k1)d,%(ty)d" size="%(kw)d,%(th)d" font="Regular;%(f24)d" halign="center" valign="center" foregroundColor="#00e6edf3" backgroundColor="#000d1117" transparent="1" />
		<eLabel position="%(u1)d,%(ky)d" size="%(uw)d,%(kh)d" backgroundColor="#00f85149" />
		<widget name="key_green" position="%(k2)d,%(ty)d" size="%(kw)d,%(th)d" font="Regular;%(f24)d" halign="center" valign="center" foregroundColor="#00e6edf3" backgroundColor="#000d1117" transparent="1" />
		<eLabel position="%(u2)d,%(ky)d" size="%(uw)d,%(kh)d" backgroundColor="#003fb950" />
		<widget name="key_yellow" position="%(k3)d,%(ty)d" size="%(kw)d,%(th)d" font="Regular;%(f24)d" halign="center" valign="center" foregroundColor="#00e6edf3" backgroundColor="#000d1117" transparent="1" />
		<eLabel position="%(u3)d,%(ky)d" size="%(uw)d,%(kh)d" backgroundColor="#00d29922" />
		<widget name="key_blue" position="%(k4)d,%(ty)d" size="%(kw)d,%(th)d" font="Regular;%(f24)d" halign="center" valign="center" foregroundColor="#00e6edf3" backgroundColor="#000d1117" transparent="1" />
		<eLabel position="%(u4)d,%(ky)d" size="%(uw)d,%(kh)d" backgroundColor="#0058a6ff" />
		<widget name="version" position="%(rx)d,%(t2)d" size="%(rw)d,%(t2h)d" font="Regular;%(f22)d" halign="right" valign="center" foregroundColor="#00484f58" backgroundColor="#000d1117" transparent="1" />
	</screen>"""

	def __init__(self, session):
		W, H, m = s(1640), s(940), s(50)
		cw = (W - 3 * m) // 2
		cy, ch = s(146), s(540)
		kw = (W - 2 * m) // 4
		keys = [m + i * kw for i in range(4)]
		values = {
			"W": W, "H": H, "m": m, "B": BOLD, "h1": s(1), "h3": s(3), "h4": s(4),
			"t1": s(28), "t1h": s(58), "t2": s(86), "t2h": s(36), "tw": s(900), "rx": W - m - s(640), "rw": s(640),
			"cy": cy, "cw": cw, "ch": ch, "c2": 2 * m + cw,
			"lx": m + s(30), "l2": 2 * m + cw + s(30), "lw": cw - s(60), "hy": cy + s(18), "hh": s(46), "uy": cy + s(70), "ul": s(64),
			"ix": m + s(10), "i2": 2 * m + cw + s(10), "iw": cw - s(20), "ly": cy + s(90), "lh": ch - s(100), "my": cy + s(160), "mh": s(200),
			"sy": cy + ch + s(20), "sh": s(46), "sw": W - 2 * m - s(160), "px": W - m - s(160), "pw": s(160),
			"by": cy + ch + s(74), "bh": s(8), "bw": W - 2 * m, "dy": cy + ch + s(90), "dh": s(38),
			"fy": H - s(96), "ty": H - s(84), "th": s(52), "ky": H - s(30), "kh": s(4), "kw": kw, "uw": kw - s(80),
			"k1": keys[0], "k2": keys[1], "k3": keys[2], "k4": keys[3],
			"u1": keys[0] + s(40), "u2": keys[1] + s(40), "u3": keys[2] + s(40), "u4": keys[3] + s(40),
			"f22": s(22), "f24": s(24), "f26": s(26), "f28": s(28), "f30": s(30), "f46": s(46),
		}
		self.skin = XCImageInstaller.skin % values
		Screen.__init__(self, session)
		self.setTitle("XC Image Installer")
		self["title"] = Label("XC Image Installer")
		self["subtitle"] = Label("Install an XC image on another slot. The running image stays as it is.")
		self["running"] = Label("")
		self["step1"] = Label("1   Choose an image")
		self["step2"] = Label("2   Choose a slot")
		self["line1"] = Label("")
		self["line2"] = Label("")
		self["images"] = MenuList([], enableWrapAround=True, content=eListboxPythonMultiContent)
		self["images"].l.setFont(0, gFont(BOLD, s(32)))
		self["images"].l.setFont(1, gFont("Regular", s(24)))
		self["images"].l.setItemHeight(s(104))
		self["slots"] = MenuList([], enableWrapAround=True, content=eListboxPythonMultiContent)
		self["slots"].l.setFont(0, gFont("Regular", s(28)))
		self["slots"].l.setFont(1, gFont("Regular", s(22)))
		self["slots"].l.setItemHeight(s(55))
		self["message"] = Label("Loading the image list...")
		self["status"] = Label("")
		self["percent"] = Label("")
		self["progress"] = Label("")
		self.barWidth = values["bw"]
		self.barHeight = values["bh"]
		self["detail"] = Label("")
		self["key_red"] = Label("Exit")
		self["key_green"] = Label("")
		self["key_yellow"] = Label("Reload")
		self["key_blue"] = Label("")
		self["version"] = Label("XC  v" + VERSION)
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions", "MenuActions"], {
			"menu": self.keyMenu,
			"ok": self.keyOk,
			"cancel": self.keyCancel,
			"red": self.keyCancel,
			"green": self.keyInstall,
			"yellow": self.reload,
			"blue": self.keyBlue,
			"left": lambda: self.focusColumn(0),
			"right": lambda: self.focusColumn(1),
			"up": lambda: self.move("up"),
			"down": lambda: self.move("down"),
		}, -1)
		self.boot = None
		self.imageList = []
		self.copyParts = list(COPY_DEFAULT)
		self.copyPlugins = []
		self.newVersion = None
		self.focus = 0
		self.installer = None
		self.lastProgress = -1
		self.timer = eTimer()
		self.timer.callback.append(self.poll)
		self.loadTimer = eTimer()
		self.loadTimer.callback.append(self.load)
		self.onLayoutFinish.append(self.started)
		self.onClose.append(self.closed)

	def started(self):
		self["slots"].selectionEnabled(False)
		self["line2"].hide()
		self.setBar(0)
		self.updateKeys()
		self.loadTimer.start(50, True)

	def setBar(self, percent):
		width = self.barWidth * max(0, min(100, percent)) // 100
		if self["progress"].instance:
			if width:
				self["progress"].instance.resize(eSize(width, self.barHeight))
				self["progress"].show()
			else:
				self["progress"].hide()

	def closed(self):
		self.timer.stop()
		if self.boot:
			self.boot.close()

	# The lists.
	def reload(self):
		if self.installer:
			return
		self["message"].setText("Loading the image list...")
		self["message"].show()
		self["images"].setList([])
		self.loadTimer.start(50, True)

	def load(self):
		if self.boot:
			self.boot.close()
		self.boot = Boot()
		if self.boot.error:
			self["message"].setText(self.boot.error)
			self["status"].setText("")
			return
		self.showSlots()
		try:
			data = loads(urlopen(Request(IMAGES_URL + "?t=%d" % time(), headers={"User-Agent": USER_AGENT}), timeout=15).read())
		except Exception as e:
			self["message"].setText("The image list could not be loaded.\nCheck the internet connection, then press YELLOW.")
			self["status"].setText("")
			return
		images = []
		for category, files in data.items():
			for file, info in files.items():
				date = search(r"(20\d{2})(\d{2})(\d{2})", file)
				size = int(info.get("size", 0))
				kind = "Multiboot slot image" if "_multiboot" in file else "Image"
				images.append({
					"title": category, "file": file, "link": info["link"], "size": size,
					"subtitle": "%s   %s" % ("%s-%s-%s" % date.groups() if date else "", kind),
					"sizeText": "%d MB" % (size // 1048576),
				})
		self.imageList = [i for i in images if "_multiboot" in i["file"]]
		self["images"].setList([imageEntry(i) for i in self.imageList])
		if self.imageList:
			self["message"].hide()
		else:
			self["message"].setText("No images for this receiver yet.")
		self.focusColumn(0)
		self.showStatus()
		self.checkUpdate()

	def showSlots(self):
		slots = self.boot.slots
		running = [x for x in slots if x["running"]]
		self["running"].setText(("Running: slot %d  %s" % (running[0]["slot"], running[0]["name"])) if running else "")
		self["slots"].setList([slotEntry(x) for x in slots])
		free = [i for i, x in enumerate(slots) if not x["running"] and not x["name"]]
		other = [i for i, x in enumerate(slots) if not x["running"]]
		if free or other:
			self["slots"].moveToIndex((free or other)[0])

	def focusColumn(self, focus):
		if self.installer or not self.imageList:
			return
		self.focus = focus
		self["images"].selectionEnabled(focus == 0)
		self["slots"].selectionEnabled(focus == 1)
		self["line1"].setVisible(focus == 0)
		self["line2"].setVisible(focus == 1)
		self.showStatus()

	def move(self, direction):
		if self.installer:
			return
		lst = self["images"] if self.focus == 0 else self["slots"]
		step = lst.instance.moveUp if direction == "up" else lst.instance.moveDown
		lst.instance.moveSelection(step)
		if self.focus == 1:  # The running slot can not be chosen, step over it.
			slot = self.currentSlot(any_=True)
			if slot and slot["running"] and len(self.boot.slots) > 1:
				lst.instance.moveSelection(step)
		self.showStatus()

	def currentImage(self):
		item = self["images"].getCurrent()
		return item[0] if item else None

	def currentSlot(self, any_=False):
		item = self["slots"].getCurrent()
		slot = item[0] if item else None
		return slot if any_ or (slot and not slot["running"]) else None

	def showStatus(self):
		image, slot = self.currentImage(), self.currentSlot()
		if image and slot:
			target = "slot %d (%s)" % (slot["slot"], slot["name"] or "empty")
			self["status"].setText("%s  →  %s" % (image["title"], target))
		else:
			self["status"].setText("")
		if self.focus == 0:
			parts = [(("plugins: " + ", ".join(self.copyPlugins)) if x == COPY_PLUGINS else label(x).lower()) for x in self.copyParts]
			self["detail"].setText(("Copied to the new image: %s" % ", ".join(parts)) if parts else "The new image starts with its own default settings.")
		else:
			slot = self.currentSlot()
			self["detail"].setText("OK: start   GREEN: install here   BLUE: copy settings or plugins here   MENU: delete slot, update" if slot and slot["name"] else ("GREEN: install an image here   MENU: update" if slot else ""))
		self.updateKeys()

	def updateKeys(self):
		ready = not self.installer and self.currentImage() and self.currentSlot()
		self["key_green"].setText("Install" if ready else "")
		slot = self.currentSlot()
		if self.installer:
			blue = ""
		elif self.focus == 1:
			blue = ("Copy to slot %d" % slot["slot"]) if slot and slot["name"] else ""
		else:
			blue = "Copy: %d of %d" % (len(self.copyParts), len(COPY_PARTS))
		self["key_blue"].setText(blue)
		self["key_red"].setText("Cancel" if self.installer and not self.installer.writing else ("" if self.installer else "Exit"))

	# The keys.
	def keyOk(self):
		if self.installer:
			return
		if self.focus == 0:
			self.focusColumn(1)
			return
		slot = self.currentSlot()
		if slot and slot["name"]:
			self.session.openWithCallback(lambda answer: self.bootSlot(answer, slot["slot"]), MessageBox,
				"Restart the receiver into slot %d?\n\n%s" % (slot["slot"], slot["name"]), MessageBox.TYPE_YESNO)

	def keyMenu(self):
		if self.installer:
			return
		options = []
		slot = self.currentSlot()
		if self.focus == 1 and slot and slot["name"]:
			options.append(("Delete slot %d  (%s)" % (slot["slot"], slot["name"]), "delete"))
		options.append((("Update XC Image Installer to %s" % self.newVersion[0]) if self.newVersion else "Check for an update of XC Image Installer", "update"))
		options.append(("Reload the image list", "reload"))
		self.session.openWithCallback(self.menuChosen, ChoiceBox, title="XC Image Installer %s" % VERSION, list=options)

	def menuChosen(self, choice):
		if not choice:
			return
		slot = self.currentSlot()
		if choice[1] == "delete" and slot and slot["name"]:
			self.session.openWithCallback(lambda answer: answer and self.deleteSlot(slot), MessageBox,
				"Delete slot %d (%s)?\n\nEverything in slot %d is deleted and the slot becomes empty." % (slot["slot"], slot["name"], slot["slot"]), MessageBox.TYPE_YESNO, default=False)
		elif choice[1] == "update":
			self.checkUpdate(ask=True)
		elif choice[1] == "reload":
			self.reload()

	def checkUpdate(self, ask=False):
		try:
			self.newVersion = latestVersion()
		except Exception:
			self.newVersion = None
			if ask:
				self.session.open(MessageBox, "The XC feed could not be read. Check the internet connection.", MessageBox.TYPE_ERROR)
			return
		self["version"].setText(("Update %s available \u2013 MENU" % self.newVersion[0]) if self.newVersion else "XC  v" + VERSION)
		if not ask:
			return
		if not self.newVersion:
			self.session.open(MessageBox, "XC Image Installer %s is the newest version." % VERSION, MessageBox.TYPE_INFO, timeout=5)
			return
		self.session.openWithCallback(lambda answer: answer and self.run(Updater(*self.newVersion)), MessageBox,
			"Update XC Image Installer to %s now?" % self.newVersion[0], MessageBox.TYPE_YESNO)

	def deleteSlot(self, slot):
		self.run(Deleter(slot, self.boot.rootPath))

	def run(self, job):
		self.installer = job
		self["images"].selectionEnabled(False)
		self["slots"].selectionEnabled(False)
		self.lastProgress = -1
		job.start()
		self.updateKeys()
		self.timer.start(250)

	def keyBlue(self):
		if self.installer:
			return
		slot = self.currentSlot()
		if self.focus == 1 and slot and slot["name"]:
			title = "Copy to slot %d  \u2013  %s" % (slot["slot"], slot["name"])
			self.session.openWithCallback(lambda parts: parts and self.choosePlugins(parts, title, (), lambda chosen: self.copyTo(slot, parts, chosen)),
				XCCopyChoice, title, COPY_DEFAULT, "Next")
		elif self.focus == 0:
			self.session.openWithCallback(self.copyChosen, XCCopyChoice, "Copy to the new image", self.copyParts, "Next")

	def choosePlugins(self, parts, title, checked, done):
		"""With "Plugins" checked, the user picks the plugins themselves; nothing is copied unasked."""
		if COPY_PLUGINS not in parts:
			done(())
			return
		candidates = pluginCandidates()
		if not candidates:
			self.session.open(MessageBox, "This image has no added plugins to copy.", MessageBox.TYPE_INFO, timeout=5)
			done(())
			return
		items = [(name, name, owner or "Installed without a package") for folder, name, owner in candidates]
		self.session.openWithCallback(lambda chosen: chosen is not None and done(chosen), XCCopyChoice, "Plugins  \u2013  " + title, checked, "Copy" if "slot" in title else "Save", items)

	def copyChosen(self, parts):
		if parts is not None:
			def done(chosen):
				self.copyParts = [x for x in parts if x != COPY_PLUGINS or chosen]
				self.copyPlugins = list(chosen)
				self.showStatus()
			self.choosePlugins(parts, "the new image", self.copyPlugins, done)

	def copyTo(self, slot, parts, chosen=()):
		parts = [x for x in parts if x != COPY_PLUGINS or chosen]
		if not parts:
			return
		copier = Copier(slot["root"], parts, chosen)
		copier.writing = True
		copier.slot = slot
		self.run(copier)

	def keyInstall(self):
		image, slot = self.currentImage(), self.currentSlot()
		if self.installer or not image or not slot:
			return
		if slot["name"]:
			text = "Install %s on slot %d?\n\nEverything in slot %d (%s) is deleted." % (image["title"], slot["slot"], slot["slot"], slot["name"])
		else:
			text = "Install %s on the empty slot %d?" % (image["title"], slot["slot"])
		self.session.openWithCallback(lambda answer: answer and self.startInstall(image, slot), MessageBox, text, MessageBox.TYPE_YESNO, default=not slot["name"])

	def keyCancel(self):
		if not self.installer:
			self.close()
		elif not self.installer.writing:
			self.session.openWithCallback(self.cancelAnswer, MessageBox, "Stop the download?", MessageBox.TYPE_YESNO, default=False)

	def cancelAnswer(self, answer):
		if answer and self.installer and not self.installer.writing:
			self.installer.cancel = True

	# The installation.
	def startInstall(self, image, slot):
		self.installer = Installer(image, slot, self.boot.rootPath, self.copyParts, self.copyPlugins)
		self["images"].selectionEnabled(False)
		self["slots"].selectionEnabled(False)
		self.lastProgress = -1
		self.installer.start()
		self.updateKeys()
		self.timer.start(250)

	def poll(self):
		inst = self.installer
		self["status"].setText(inst.step)
		self["detail"].setText(inst.detail)
		if inst.progress != self.lastProgress:
			self.lastProgress = inst.progress
			self.setBar(inst.progress)
			self["percent"].setText("%d%%" % inst.progress)
		self.updateKeys()
		if not inst.done:
			return
		self.timer.stop()
		self.installer = None
		slot = inst.slot
		if isinstance(inst, Updater):
			self.focusColumn(self.focus)
			if inst.error:
				self["status"].setText("Not updated")
				self["detail"].setText(inst.error)
				self.session.open(MessageBox, "The update failed:\n%s" % inst.error, MessageBox.TYPE_ERROR)
			else:
				self.newVersion = None
				self["status"].setText("XC Image Installer %s is installed" % inst.version)
				self["version"].setText("Restart Enigma2 to use %s" % inst.version)
				self.session.openWithCallback(lambda answer: answer and self.session.open(TryQuitMainloop, 3), MessageBox,
					"XC Image Installer is updated to %s.\n\nRestart Enigma2 now?" % inst.version, MessageBox.TYPE_YESNO)
			return
		self.refreshSlots()
		self.focusColumn(1)
		if isinstance(inst, Deleter):
			self.setBar(0 if inst.error else 100)
			self["percent"].setText("" if inst.error else "100%")
			if inst.error:
				self["status"].setText("Not deleted")
				self["detail"].setText(inst.error)
				self.session.open(MessageBox, "Deleting failed:\n%s" % inst.error, MessageBox.TYPE_ERROR)
			else:
				self.boot.setTitle(slot["slot"], "Enigma2")
				self.boot.keepBootable(slot["slot"])
				self["status"].setText("Slot %d is empty" % slot["slot"])
				self["detail"].setText(("The drive has errors: the files were moved to %s. Check the drive (e2fsck) when you can." % basename(inst.damaged)) if inst.damaged else "")
			return
		if isinstance(inst, Copier):
			self.setBar(0 if inst.error else 100)
			self["percent"].setText("" if inst.error else "100%")
			if inst.error:
				self["status"].setText("Not copied")
				self["detail"].setText(inst.error)
				self.session.open(MessageBox, "Copying failed:\n%s" % inst.error, MessageBox.TYPE_ERROR)
			else:
				self["status"].setText("Copied to slot %d: %s" % (slot["slot"], ", ".join(inst.copied) or "channels, tuner and network"))
				plugins = getattr(inst, "plugins_", [])
				self["detail"].setText(("Plugins: " + ", ".join(plugins)) if plugins else "OK on slot %d restarts the receiver into it." % slot["slot"])
			return
		if inst.error:
			self["status"].setText("Not installed")
			self["percent"].setText("")
			self.setBar(0)
			self["detail"].setText(inst.error)
			hint = "\n\nThe drive has file system errors. Restart the receiver and try again; if it stays, the drive needs a check (e2fsck)." if "Structure needs cleaning" in inst.error or "Input/output error" in inst.error else ""
			self.session.open(MessageBox, "The installation failed:\n%s%s" % (inst.error, hint), MessageBox.TYPE_ERROR)
		elif inst.cancel:
			self["status"].setText("Download stopped")
			self["percent"].setText("")
			self.setBar(0)
			self["detail"].setText("")
		else:
			name, date = imageInfo(slot["root"])
			self.boot.setTitle(slot["slot"], "%s (%s)" % (name, date) if date else name)
			self["status"].setText("%s is installed on slot %d" % (name or inst.image["title"], slot["slot"]))
			self["detail"].setText(("The drive has errors: the old files of slot %d were moved to %s. Check the drive (e2fsck) when you can." % (slot["slot"], basename(inst.damaged))) if inst.damaged else "OK on slot %d restarts the receiver into it." % slot["slot"])

	def refreshSlots(self):
		for slot in self.boot.slots:
			if isdir(slot["root"]):
				slot["name"], slot["date"] = imageInfo(slot["root"])
		index = self["slots"].getSelectionIndex()
		self.showSlots()
		self["slots"].moveToIndex(index)

	def bootSlot(self, answer, slot):
		if answer:
			self.boot.setDefault(slot)
			self.boot.close()
			self.session.open(TryQuitMainloop, 2)


def main(session, **kwargs):
	session.open(XCImageInstaller)


def Plugins(**kwargs):
	return [PluginDescriptor(name="XC Image Installer", description="Install OpenATV or OpenBH on another slot", where=PluginDescriptor.WHERE_PLUGINMENU, icon="plugin-fhd.png" if FHD else "plugin.png", fnc=main),
		PluginDescriptor(name="XC Image Installer", description="Install OpenATV or OpenBH on another slot", where=PluginDescriptor.WHERE_EXTENSIONSMENU, fnc=main)]
