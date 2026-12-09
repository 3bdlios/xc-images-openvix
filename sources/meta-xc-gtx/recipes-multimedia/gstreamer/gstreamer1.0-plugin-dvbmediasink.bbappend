# XC: the sinks take the GTX decoder interface (GTXCOMBO: memory frames, PLAY before
# the first write) only for the machine names gtcombo/gtxcombo. Built as "xcyber" they
# are generic, the GTX video driver rejects their first write and IPTV through
# GStreamer shows nothing.
EXTRA_OECONF:xcyber = "${DVBMEDIASINK_CONFIG} --with-gstversion=${GSTVERSION} --with-machine=gtxcombo"
PR:append:xcyber = ".xc1"
