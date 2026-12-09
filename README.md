# XC OpenViX for XCONN X-CYBER

Independent X-CYBER board support, source modifications and package feed for **OpenViX 6.9.008**, Amlogic S905X3, kernel 5.15.196 and Python 3.14. This is an XC port, not an official OpenViX hardware release.

## This update

- Native Audio & Video > Video enhancement setup: brightness and contrast for video / video+OSD, RGB clipping, hue and saturation.
- Native Audio & Video > Settings: HDR / SDR output, automatic HDR10/HLG according to programme metadata and the TV, automatic without Dolby Vision, or SDR-only.
- Automatic installation of the Python compilation dependency.
- A dedicated OpenViX package feed, separate from the OpenATV and OpenBH feeds.

The update does not flash the bootloader, recovery or kernel. The GUI restarts once when applying the setup installer. HDMI resolution remains under OpenViX's existing video-mode control; HDR policy does not force ordinary SDR programmes to HDR.

## Install / reconnect the feed

Only on XC OpenViX (not OpenATV or OpenBH):

```sh
wget -O /tmp/xc-openvix-update.sh https://raw.githubusercontent.com/3bdlios/xc-images-openvix/main/install.sh && sh /tmp/xc-openvix-update.sh
```

After the initial connection, use OpenViX's normal online software update. `install.sh` checks the running distro and machine, verifies the SHA-256 of the initial packages, and installs only the video additions and feed configuration. It does not run a general upgrade.

The initial feed mirrors the matching package versions available from the existing build plus this tested update. See [feed-scope.json](feed-scope.json); third-party subscriptions/plugins are not mirrored. A feed connection does not mean that every optional upstream plugin has been built here.

## Sources and build integration

- `sources/meta-xc-openvix`: OpenViX hardware patch and video/feed integration recipes.
- `sources/meta-xc-gtx`: shared XC board support, kernel/device-tree adjustments, userspace audio/video helpers and build recipes. Distro-specific OpenATV/OpenBH overrides in that shared source apply only to those distros; this repository's feed is OpenViX only.
- `sources/enigma2-openvix-755a1d378f-upstream.tar.gz`: complete upstream Enigma2 source snapshot, preserving its license and notices. The XC modifications are the patches and sources in the two layers.
- `sources/upstream-locks.json`: upstream revisions used by the local build.
- `build-config/local.conf.example`: portable configuration example.
- `tests/`: picture-control and HDR integration tests, using mock interfaces; no receiver credentials are included.

Use an OE-Alliance checkout at the recorded revisions, add both XC layers after the standard OE-Alliance/OpenEmbedded layers, select `MACHINE=xcyber` and `DISTRO=openvix`, then build `enigma2`, `enigma2-plugin-systemplugins-xcvideosetup` and `oe-alliance-feeds-configs`. The complete image uses `oea-image`. Upstream toolchain/layers and driver sources remain in their original repositories. Some inherited driver recipes use AUTOREV; freeze those revisions before attempting a bit-for-bit rebuild.

The published hotfix IPKs are repackaged Python sources over the existing tested core; this update does not rebuild or replace the Enigma2 executable. Source integration has been added to the layers for subsequent builds. No new complete image build is claimed here.

## Multiboot image

[Download OpenViX 6.9.008 multiboot ZIP](https://github.com/3bdlios/xc-images/releases/tag/openvix-xcyber-20261209), or select **OpenViX 6.9.008** in XC Image Installer. Install into a non-running slot. The clean 2026-12-05 build has the tested video and feed packages integrated; it is a repackaged root filesystem, not a full new image compilation. The ZIP has the unchanged XC multiboot kernel payload, rootfs and imageversion only, with no recovery or disk partition image. This exact archive still needs a fresh-install receiver test.

## License

Source files retain their individual upstream licenses. Enigma2 and its derived video UI code are GPL-2.0; firmware and prebuilt runtime packages retain their upstream package licenses. See the recipes, Enigma2 COPYING file and package control records.
