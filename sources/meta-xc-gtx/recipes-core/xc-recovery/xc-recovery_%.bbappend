# XCONN X-CYBER only: no GTMedia/Combo names in the recovery. The C20 (GT Combo)
# variant is dropped; the receiver name, model id, multiboot folder, keymap and
# device tree id become XCONN X-CYBER / xcyber / xconn,x-cyber.
python xc_recovery_names() {
    import os, glob, re
    s = d.getVar('S')
    for name in glob.glob(os.path.join(s, 'c20*')) + [os.path.join(s, n) for n in ('make-images.sh', 'README.md')]:
        if os.path.exists(name):
            os.remove(name)
    rules = [
        (rb'GTMedia (?:GTX|XC|GT) Combo(?: C2[01])?', b'XCONN X-CYBER'),
        (rb'gtmedia,(?:gtx|xc)-combo', b'xconn,x-cyber'),
        (rb'GT_COMBO_C20', b'XC_LEGACY_C20'),
        (rb'gtxcombo|gtcombo', b'xcyber'),
        (rb'GTMedia', b'XCONN'),
    ]
    for root, dirs, files in os.walk(s):
        if '/.git' in root + '/':
            continue
        for n in files:
            p = os.path.join(root, n)
            if os.path.islink(p):
                continue
            data = open(p, 'rb').read()
            if b'\0' in data[:8192]:
                continue
            new = data
            for pattern, repl in rules:
                new = re.sub(pattern, repl, new)
            if new != data:
                open(p, 'wb').write(new)
    # The X-CYBER factory environment boots with "run storeboot" alone (the GTX
    # one starts with ddr_auto_fast_boot_check): accept it as the stock command.
    env = os.path.join(s, 'bootenv.py')
    data = open(env).read()
    stock = 'STOCK = b"ddr_auto_fast_boot_check 6 0 0 50;run storeboot"'
    if stock not in data:
        bb.fatal("bootenv.py: stock boot command not found")
    open(env, 'w').write(data.replace(stock, 'STOCK = b"run storeboot"'))
    # The X-CYBER system partition is 4263936 sectors (GTX: 3145728); env (4, 1286144)
    # and boot (11, 1564672) are at the same place. Measured from its Android.
    st = os.path.join(s, 'storage.py')
    data = open(st).read()
    gtx = '("system", 18, 2764800, 3145728)'
    if gtx not in data:
        bb.fatal("storage.py: factory layout not found")
    open(st, 'w').write(data.replace(gtx, '("system", 18, 2764800, 4263936)'))
    # Installing Enigma2 over Android on the internal eMMC stays off in released
    # recoveries (it replaces the factory system). A private build turns it on
    # with XC_EMMC_INSTALL = "1" in local.conf.
    em = os.path.join(s, 'emmcinstall.py')
    data = open(em).read()
    anchor = 'def checkReceiver(plan):\n'
    if anchor not in data:
        bb.fatal("emmcinstall.py: checkReceiver not found")
    enabled = d.getVar('XC_EMMC_INSTALL') == '1'
    gate = anchor + ('\tif not EMMC_INSTALL_ENABLED:\n'
                     '\t\traise ValueError("Installing on the internal eMMC is disabled in this recovery.")\n')
    data = data.replace(anchor, 'EMMC_INSTALL_ENABLED = %s\n\n\n' % enabled + gate, 1)
    open(em, 'w').write(data)
    # Online images come from the XC repository: json/xcyber lists them (same
    # format as images.mynonpublic.com), json/rescue and json/usbimage hold the
    # rescue image links, json/xcyber.json further distributions.
    repo = d.getVar('XC_IMAGES_URL')
    rs = os.path.join(s, 'rescueimage.py')
    data = open(rs).read()
    data = re.sub(rb'https://raw\.githubusercontent\.com/oe-alliance/bootmenu/master/\w+/rescue'.decode(), repo + 'rescue', data)
    data = re.sub(rb'https://raw\.githubusercontent\.com/oe-alliance/bootmenu/master/\w+/usbimage'.decode(), repo + 'usbimage', data)
    if repo + 'rescue' not in data or repo + 'usbimage' not in data:
        bb.fatal("rescueimage.py: rescue links not found")
    open(rs, 'w').write(data)
    fl = os.path.join(d.getVar('UNPACKDIR'), 'orm', 'src', 'flash.c')
    data = open(fl).read()
    for old_, new_ in (('#define OPENATV_FEED "https://images.mynonpublic.com/openatv/json/"', '#define OPENATV_FEED "%s"' % repo),
                       ('#define DISTRIBUTIONS "https://raw.githubusercontent.com/OpenATV/FlashImage/gh-pages/"', '#define DISTRIBUTIONS "%s"' % repo)):
        if old_ not in data:
            bb.fatal("flash.c: %s not found" % old_)
        data = data.replace(old_, new_)
    data = data.replace('strcpy(feed->name, "OpenATV");', 'strcpy(feed->name, "XC");')
    data = data.replace('find_feed(feeds, count, "OpenATV")', 'find_feed(feeds, count, "XC")')
    data = data.replace('strcasecmp(f.name, "OpenATV")', 'strcasecmp(f.name, "XC")')
    open(fl, 'w').write(data)
    # Slots on an SD card (mmcblk1+, never the internal mmcblk0) as on a USB drive.
    fu = os.path.join(s, 'full-usb-init.sh')
    data = open(fu).read()
    for a, b in (('    for candidate in /dev/sd*2; do\n', '    for candidate in /dev/sd*2 /dev/mmcblk[1-9]p2; do\n'),
                 ('in */usb*/*) ;; *) continue ;; esac', 'in */usb*/*|*/mmcblk[1-9]/mmcblk[1-9]p2) ;; *) continue ;; esac')):
        if a not in data:
            bb.fatal("full-usb-init.sh: %s not found" % a.strip())
        data = data.replace(a, b)
    open(fu, 'w').write(data)
    # "USB boot" also shows or hides the boot menu at startup (xc/usb-system-menu)
    ns = {}
    exec(open(os.path.join(d.getVar('UNPACKDIR'), 'xc-recovery-bootmenu.py')).read(), ns)
    # The recovery accepts the SD card boot command of xc-boot-env.
    for name, fn in (('recovery.py', 'patch'), ('bootenv.py', 'patchBootenv')):
        rp = os.path.join(s, name)
        try:
            data = ns[fn](open(rp).read())
        except ValueError as e:
            bb.fatal(str(e))
        open(rp, 'w').write(data)
    left = [p for p in glob.glob(os.path.join(s, '*')) if os.path.isfile(p) and re.search(rb'(?i)combo|gtmedia', open(p, 'rb').read())]
    if left:
        bb.fatal("Combo/GTMedia names left in the recovery: %s" % " ".join(left))
}
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI += "file://xc-recovery-bootmenu.py"
XC_EMMC_INSTALL ??= "0"
XC_IMAGES_URL ??= "https://raw.githubusercontent.com/3bdlios/xc-images/main/json/"
xc_recovery_names[vardeps] += "XC_IMAGES_URL"
xc_recovery_names[vardeps] += "XC_EMMC_INSTALL"
do_patch[postfuncs] += "xc_recovery_names"
do_install:append:xcyber() {
    rm -f ${D}${base_sbindir}/xcyber-recovery-init
}
