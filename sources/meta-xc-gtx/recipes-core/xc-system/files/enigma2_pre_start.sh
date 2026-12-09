#!/bin/sh
# Run by enigma2.sh before every Enigma2 start.
[ -x /usr/sbin/xc-boot-default ] && /usr/sbin/xc-boot-default reset
[ -x /usr/sbin/xc-plugin-audio ] && /usr/sbin/xc-plugin-audio
exit 0
