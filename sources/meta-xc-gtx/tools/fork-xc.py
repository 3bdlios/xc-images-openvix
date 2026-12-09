#!/usr/bin/env python3
# Fork the GTMedia GTX recipes of meta-oe-alliance into this layer under XC names
# (gtx-foo -> xc-foo). Recipe text and helper files get the same rename as the
# sources (classes/xc-rename.bbclass); git URLs and patch files stay as upstream.
# Re-run after updating meta-oe-alliance: rm -rf recipes-xc classes/xcyber-images.bbclass.
import os, re, shutil, sys

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
oea = os.path.join(os.path.dirname(here), "meta-oe-alliance")
aml = os.path.join(oea, "meta-brands/meta-amlogic")
RECIPES = [
    (aml, "recipes-bsp/gtx-bootmenu/gtx-bootmenu_1.0.bb"),
    (aml, "recipes-bsp/gtx-bt-keymap/gtx-bt-keymap_1.0.bb"),
    (aml, "recipes-bsp/gtx-c21-assets/gtx-c21-assets_1.0.bb"),
    (aml, "recipes-bsp/gtx-dreamaudiod/gtx-dreamaudiod_1.0.bb"),
    (aml, "recipes-bsp/gtx-rc-keymap/gtx-rc-keymap_1.0.bb"),
    (aml, "recipes-core/gtx-hdmimode/gtx-hdmimode_1.0.bb"),
    (aml, "recipes-core/gtx-multiboot/gtx-multiboot_1.0.bb"),
    (aml, "recipes-core/gtx-recovery/gtx-recovery_1.0.bb"),
    (aml, "recipes-core/images/gtx-ramfs-image.bb"),
    (aml, "recipes-graphics/gtx-mali-fbdev/gtx-mali-fbdev_37.0.bb"),
    (aml, "recipes-kernel/gtx-mali/gtx-mali_44.0.bb"),
    (aml, "recipes-kernel/gtx-mosaic/gtx-mosaic_1.0.bb"),
    (aml, "recipes-kernel/gtx-player-video/gtx-player-video_1.0.bb"),
    (aml, "recipes-kernel/gtx-vtuner/gtx-vtuner_1.0.bb"),
    (aml, "recipes-kernel/media/gtx-dvb-frontends_1.0.bb"),
    (aml, "recipes-kernel/media/gtx-media-modules_1.0.bb"),
    (aml, "recipes-multimedia/gtx-transcode/gtx-transcode_1.0.bb"),
    (aml, "recipes-multimedia/gtx-venc/gtx-venc_1.0.bb"),
    (os.path.join(oea, "meta-oe"), "recipes-kernel/linux-firmwares/gtx-sat-firmware_1.0.bb"),
    (os.path.join(oea, "meta-oe"), "recipes-kernel/linux-firmwares/gtx-mt7610u-firmware_20250708.bb"),
]
RULES = [
    (re.compile(r'libgtx'), 'libxc'),
    (re.compile(r'-DGTX'), '-DXC'),
        (re.compile(r'(?:(?<=\\[nrt])|(?<![A-Za-z]))(?<!build-)gtx(?![-_]?combo)'), 'xc'),
    (re.compile(r'(?:(?<=\\[nrt])|(?<![A-Za-z]))Gtx(?![-_]?combo)'), 'Xc'),
    (re.compile(r'(?:(?<=\\[nrt])|(?<![A-Za-z]))GTX(?![a-z])'), 'XC'),
]
KEEP = re.compile(r'git://[^\s"]+|https?://[^\s"]+|file://[^\s";]+\.(?:patch|diff)|\$\{AMLOGIC_SOURCE_MIRROR\}/[^\s"]+')


def rename(text):
    kept = []
    def hold(m):
        url = m.group(0)
        if ";" in url:  # URL parameters (name=, destsuffix=) follow the recipe names
            head, params = url.split(";", 1)
            for pattern, repl in RULES:
                params = pattern.sub(repl, params)
            url = head + ";" + params
        kept.append(url)
        return "\0%d\0" % (len(kept) - 1)
    text = KEEP.sub(hold, text)
    for pattern, new in RULES:
        text = pattern.sub(new, text)
    return re.sub(r"\0(\d+)\0", lambda m: kept[int(m.group(1))], text)


def copy_tree(src, dst):
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        out = os.path.join(dst, rename(rel)) if rel != "." else dst
        os.makedirs(out, exist_ok=True)
        for name in files:
            data = open(os.path.join(root, name), "rb").read()
            if name.endswith((".patch", ".diff")):
                target = os.path.join(out, name)
            else:
                target = os.path.join(out, rename(name))
                if b"\0" not in data[:8192]:
                    data = rename(data.decode()).encode()
            open(target, "wb").write(data)
            shutil.copymode(os.path.join(root, name), target)


for base, rel in RECIPES:
    src = os.path.join(base, rel)
    srcdir = os.path.dirname(src)
    old = os.path.basename(src).split("_")[0].removesuffix(".bb")
    new = rename(old)
    outdir = os.path.join(here, "recipes-xc", new)
    os.makedirs(outdir, exist_ok=True)
    for entry in os.listdir(srcdir):
        path = os.path.join(srcdir, entry)
        if os.path.isdir(path) and entry in ("files", old):
            copy_tree(path, os.path.join(outdir, rename(entry)))
    for inc in [i for i in re.findall(r"^require\s+(\S+\.inc)", open(src).read(), re.M) if os.path.exists(os.path.join(srcdir, i))]:
        shutil.copy(os.path.join(srcdir, inc), outdir)
        p = os.path.join(outdir, inc)
        data = rename(open(p).read())
        open(p, "w").write(data)
    text = rename(open(src).read())
    text += '\n# XC fork of %s (tools/fork-xc.py)\ninherit xc-rename\nPROVIDES += "%s"\nRPROVIDES:${PN} += "%s"\nRREPLACES:${PN} += "%s"\n' % (old, old, old, old)
    open(os.path.join(outdir, rename(os.path.basename(src))), "w").write(text)
    print(old, "->", new)

cls = open(os.path.join(aml, "classes/gtxcombo-images.bbclass")).read()
cls = rename(cls)
anchor = "    echo 'XC dual USB v1' > usbboot/xc/usb-system-menu\n"
cls = cls.replace(anchor, "    # The boot menu stays hidden until the user shows it (xc/usb-system-menu).\n" + open(os.path.join(here, "tools/xcyber-images-extra.sh")).read())
cls = cls.replace("inherit python3native gtmedia-emmc-slots", "inherit python3native xc-emmc-slots")
cls = cls.replace("gtxcombo", "xcyber")
# The GTMedia Windows helper (USB-Start, client.jar, adb, START-HERE) prepares an Android
# GTX for USB start; the X-CYBER image does not carry it.
helper_start = "    cp -r board/windows/. usbboot/\n"
helper_end = "SHA256SUMS | xargs sha256sum > sums.tmp && mv sums.tmp SHA256SUMS)\n"
a = cls.index(helper_start)
b = cls.index(helper_end, a) + len(helper_end)
cls = cls[:a] + cls[b:]
standalone = "    cp -r board/windows/. standalone/\n    (cd standalone && sha256sum --strict -c SHA256SUMS)\n"
assert standalone in cls
cls = cls.replace(standalone, "")
cls += """
# pam_smbpass cannot load on this image (libcliauth-private-samba.so is not packaged) and
# the samba postinst writes it with "echo -e", which breaks passwd ("illegal module type: e").
ROOTFS_POSTPROCESS_COMMAND:append = " xc_pam_password"
xc_pam_password() {
    sed -i '/pam_smbpass\\.so/d' ${IMAGE_ROOTFS}${sysconfdir}/pam.d/common-password
}
"""
open(os.path.join(here, "classes/xcyber-images.bbclass"), "w").write(cls)
emmc = open(os.path.join(aml, "classes/gtmedia-emmc-slots.bbclass")).read()
open(os.path.join(here, "classes/xc-emmc-slots.bbclass"), "w").write(rename(emmc))
print("classes: xcyber-images, xc-emmc-slots")
