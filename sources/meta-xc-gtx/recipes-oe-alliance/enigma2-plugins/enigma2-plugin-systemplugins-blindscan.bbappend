# X-CYBER: same Montage M88RS6060 tuner and blind acquisition (xc-dvb-frontends) as the
# GTMedia Combo; the plugin enables it by machine name, so add xcyber.
do_configure:prepend:xcyber() {
    f=$(find ${S} -path '*/Blindscan/plugin.py' | head -1)
    sed -i 's/^GTMEDIA_COMBO = MODEL in ("gtcombo", "gtxcombo")$/GTMEDIA_COMBO = MODEL in ("gtcombo", "gtxcombo", "xcyber")/' $f
    grep -q '"gtxcombo", "xcyber")' $f
}
PR:append:xcyber = ".xc1"
