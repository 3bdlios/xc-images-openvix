# SPDX-License-Identifier: GPL-3.0-only
# XC C21 release formats for the full and feedless distribution images.
inherit python3native xc-emmc-slots
IMAGE_FSTYPES += "tar.bz2"
# This is the main image, not the separate SmallBox companion excluded by OpenATV.
OPENATV_IMAGE_INFO_EXCLUDE:remove:openatv = "${IMAGE_NAME}_multiboot.zip"
# tar and mke2fs must see the target owners and device nodes in the staged slots.
PSEUDO_INCLUDE_PATHS .= ",${WORKDIR}/xc-images/slots"

ROOTFS_POSTPROCESS_COMMAND:append:openatv = " xc_remote_defaults"
xc_remote_defaults() {
    settings="${IMAGE_ROOTFS}${sysconfdir}/enigma2/settings"
    install -d "${IMAGE_ROOTFS}${sysconfdir}/enigma2"
    if [ ! -f "$settings" ] || ! grep -q '^config\.misc\.ButtonSetup\.mouse=' "$settings"; then
        printf '\nconfig.misc.ButtonSetup.mouse=Infobar/startTeletext\n' >> "$settings"
    fi
}

# Image composition belongs here; recovery support comes from its pinned recipe.
do_xc_images[depends] += "xc-ramfs-image:do_image_complete xc-bootmenu:do_deploy xc-recovery:do_deploy xc-c21-assets:do_deploy virtual/kernel:do_deploy \
    python3-native:do_populate_sysroot mtools-native:do_populate_sysroot dosfstools-native:do_populate_sysroot \
    util-linux-native:do_populate_sysroot e2fsprogs-native:do_populate_sysroot zip-native:do_populate_sysroot \
    unzip-native:do_populate_sysroot bzip2-native:do_populate_sysroot"
do_xc_images[cleandirs] = "${WORKDIR}/xc-images"
do_xc_images[dirs] = "${WORKDIR}/xc-images"

xc_image_parts() {
    ${PYTHON} "${DEPLOY_DIR_IMAGE}/xc-recovery/imageparts.py" "$@"
}


xc_image_checksums() {
    (cd orm/xc && sha256sum recovery.img xc.dtb menu-assets/* install/* > SHA256SUMS)
}

xc_image_multiboot() {
    # All three release formats use the same kernel and slot-1 root filesystem.
    xc_image_parts kernel "$kernel" "$dtb" "$ramfs/slot.cpio.gz"
    ln kernel.bin release/xcyber/kernel.bin
    cp --reflink=auto "$rootTar" release/xcyber/rootfs.tar.bz2
    printf '%s\n' "${IMAGE_VER_STRING}" > release/xcyber/imageversion
    (cd release && zip -q -6 "${name}_multiboot.zip" xcyber/kernel.bin xcyber/rootfs.tar.bz2 xcyber/imageversion)
}

xc_image_prepare_emmc() {
    tar --numeric-owner --xattrs -xjpf "$rootTar" -C slots/linuxrootfs1
    test -x slots/linuxrootfs1/usr/bin/enigma2
    test -x slots/linuxrootfs1/sbin/init.sysvinit
    test -x slots/linuxrootfs1/usr/sbin/xc-hdmimode
    test -L slots/linuxrootfs1/etc/rcS.d/S41xc-multiboot
    truncate -s 800M internal.ext4
    mkfs.ext4 -q -b 4096 -m 0 -L XCDATA -O ^orphan_file -d slots internal.ext4
    e2fsck -fn internal.ext4
    cp --sparse=always --reflink=auto internal.ext4 usb.ext4
    tune2fs -U random -L XC_OPENATV_USB usb.ext4
    truncate -s 1536M usb.ext4
    resize2fs usb.ext4
    e2fsck -fn usb.ext4

    internalUuid=$(blkid -p -s UUID -o value internal.ext4)
    usbUuid=$(blkid -p -s UUID -o value usb.ext4)
    if [ -z "$internalUuid" ] || [ -z "$usbUuid" ] || [ "$internalUuid" = "$usbUuid" ]; then
        bbfatal "The internal and USB root filesystems need distinct UUIDs"
    fi
    xc_image_slots startup "$internalUuid" /dev/mmcblk0p9 8 "$title" board/splash.bmp
    xc_image_slots usbboot "$usbUuid" /dev/sda4 3 "$title USB" board/splash.bmp
    echo "$internalUuid" > startup/xc/grow-internal-rootfs
    echo 'XC raw slot data v1' > usbboot/xc/grow-slot-data
    # The boot menu stays hidden until the user shows it (xc/usb-system-menu).
    # XC U-Boot keeps its stock environment: on "reboot update" it runs
    # aml_autoscript from USB 0:1, which chains cfgload -> cfgload_env -> xc/bootmenu.scr.
    install -m 0644 ${XC_BOOT_ENTRY_DIR}/aml_autoscript ${XC_BOOT_ENTRY_DIR}/cfgload ${XC_BOOT_ENTRY_DIR}/cfgload_env usbboot/
    echo 'bootcmd=run storeboot xc.android=1' > usbboot/STARTUP_ANDROID

    xc_image_fat startup.fat 32M 16 XCSTARTUP startup
    disk=compact.img
    truncate -s 1921M "$disk"
    sed 's/^start=2293760, type=/start=2293760, size=1638400, type=/' "$src/emmc-layout.sfdisk" > compact-layout.sfdisk
    sfdisk "$disk" < compact-layout.sfdisk
    # The transport root is 800 MiB; the installer extends it to the last usable LBA.
    truncate -s 1921M template.img
    sfdisk -d "$disk" > template-original.sfdisk
    sed -E '/^(device|first-lba|last-lba):/d; s/^compact\.img[0-9]+[[:space:]]*:[[:space:]]*//; /name="rootfs"/s/size=[ ]*[0-9]+/size=1640415/' template-original.sfdisk > template-layout.sfdisk
    sfdisk template.img < template-layout.sfdisk
    installDir=orm/xc/install
    dd if=template.img of="$installDir/gpt-head.bin" bs=512 count=34 status=none
    dd if=template.img of="$installDir/gpt-tail.bin" bs=512 skip=${@1921 * 2048 - 33} count=33 status=none
    xc_image_parts env "$installDir/env.txt"
    cp "$src/emmc-layout.sfdisk" board/bootloader.img "$installDir/"
    cp "$dtb" orm/xc/xc.dtb
    cp "$menu/bootmenu.bin" "$menu/bootmenu.scr" orm/xc/menu-assets/
    echo 'XC ORM 1' > orm/xc/orm-slot
    xc_image_parts orm "$ramfs/orm.cpio.gz" orm/xc
    xc_image_checksums
    xc_image_fat internal-orm.fat 64M 32 XCORM orm

    xc_image_write_partition "$disk" startup.fat 4
    xc_image_write_partition "$disk" board/logo.img 644
    xc_image_write_partition "$disk" internal-orm.fat 960
    xc_image_write_partition "$disk" kernel.bin 1056
    xc_image_write_partition "$disk" internal.ext4 1120
    sfdisk --verify "$disk"
    xc_image_parts plan "$disk" "$installDir" install-plan.json
    zip -q -6 openatv-xcyber-emmc-install.zip "$disk"
    xc_image_parts orm "$ramfs/orm.cpio.gz" orm/xc install-plan.json
    xc_image_checksums
    xc_image_fat usb-orm.fat 36M 16 XCORM orm
}

xc_image_recovery() {
    mkdir standalone
    cp -r orm/xc standalone/
    rm standalone/xc/orm-slot
    cp "$src/EMMC-INSTALL.txt" standalone/
    xc_image_fat rescue.fat 512M 32 XCRESCUE standalone
    truncate -s 513M recovery.img
    printf 'label: dos\nlabel-id: 0x58545247\nunit: sectors\n\nstart=2048, size=1048576, type=c, bootable\n' | sfdisk recovery.img
    xc_image_write_partition recovery.img rescue.fat 1
    sfdisk --verify recovery.img
    zip -q -6 "release/$name-recovery.zip" recovery.img
}

xc_image_usb_emmc() {
    truncate -s 412M usbboot.fat
    mkfs.vfat -F 32 -n XCBOOT usbboot.fat
    # Write the installer first, before any other FAT allocation.
    mcopy -i usbboot.fat openatv-xcyber-emmc-install.zip ::/
    mcopy -spi usbboot.fat usbboot/* ::/
    fsck.fat -n usbboot.fat
    available=$(mdir -i usbboot.fat ::/ | awk '/bytes free/ {gsub(/[^0-9]/,""); print}')
    case "$available" in
        ''|*[!0-9]*) bbfatal "Could not read free space in the XC boot partition" ;;
    esac
    [ "$available" -gt ${@144 * 1048576 + 65536} ] || bbfatal "Insufficient FAT space for per-receiver backups"

    usb="$name-usb-emmc.img"
    truncate -s 2049M "$usb"
    sfdisk "$usb" <<'MBR'
label: dos
unit: sectors

start=2048, size=843776, type=c, bootable
start=1050624, size=3145728, type=83
start=845824, size=73728, type=e
start=919552, size=131072, type=83
MBR
    xc_image_write_partition "$usb" usbboot.fat 1
    xc_image_write_partition "$usb" usb-orm.fat 413
    xc_image_write_partition "$usb" kernel.bin 449
    xc_image_write_partition "$usb" usb.ext4 513
    xc_image_parts marker "$usb" openatv-xcyber-emmc-install.zip
    sfdisk --verify "$usb"
    zip -q -6 "release/$name-usb-emmc.zip" "$usb"
}

fakeroot do_xc_images() {
    export LC_ALL=C MTOOLS_SKIP_CHECK=1 PYTHONDONTWRITEBYTECODE=1
    src="${DEPLOY_DIR_IMAGE}/xc-recovery"
    rootTar="${IMGDEPLOYDIR}/${IMAGE_NAME}.tar.bz2"
    kernel="${DEPLOY_DIR_IMAGE}/${KERNEL_IMAGETYPE}"
    dtb="${DEPLOY_DIR_IMAGE}/${@os.path.basename(d.getVar('KERNEL_DEVICETREE'))}"
    ramfs="$PWD/ramfs"
    menu="${DEPLOY_DIR_IMAGE}/xc-bootmenu"
    assets="${DEPLOY_DIR_IMAGE}/xc-c21-assets-${DISTRO_NAME}"
    output="${IMGDEPLOYDIR}"
    name="${IMAGE_NAME}"
    title="${DISTRO_NAME} ${IMAGE_VERSION}"

    mkdir ramfs
    tar -xf "${DEPLOY_DIR_IMAGE}/xc-ramfs-${MACHINE}.xcramfs" -C ramfs
    for slot in 1 2 3 4 5 6 7 8; do
        mkdir -p "slots/linuxrootfs$slot"
    done
    mkdir -p startup/xc usbboot/xc orm/xc/install orm/xc/menu-assets release/xcyber
    ln -s "$assets" board

    xc_image_multiboot
    xc_image_prepare_emmc
    xc_image_recovery
    xc_image_usb_emmc

    install -m 0644 release/*.zip "$output/"
}
addtask xc_images after do_image_tar before do_image_complete

# Run after the distribution's information hook, before deploying the archives.
xc_image_finalize() {
    cd "${IMGDEPLOYDIR}"
    for file in "${IMAGE_NAME}_multiboot.zip" "${IMAGE_NAME}-recovery.zip" "${IMAGE_NAME}-usb-emmc.zip"; do
        unzip -tq "$file"
    done
    sha256sum "${IMAGE_NAME}_multiboot.zip" "${IMAGE_NAME}-recovery.zip" "${IMAGE_NAME}-usb-emmc.zip" > "${IMAGE_NAME}.sha256"
}
IMAGE_POSTPROCESS_COMMAND:append = " xc_image_finalize"

# pam_smbpass cannot load on this image (libcliauth-private-samba.so is not packaged) and
# the samba postinst writes it with "echo -e", which breaks passwd ("illegal module type: e").
ROOTFS_POSTPROCESS_COMMAND:append = " xc_pam_password"
xc_pam_password() {
    sed -i '/pam_smbpass\.so/d' ${IMAGE_ROOTFS}${sysconfdir}/pam.d/common-password
}
