# X-CYBER SD card: the slot drive may be /dev/mmcblkN (partitions mmcblkNp1..4).
s|^    \*/usb\*/\*/sd\*/sd\*2)$|    */usb*/*/sd*/sd*2\|*/mmcblk[1-9]/mmcblk[1-9]p2)|
s|^disk=\${root%2}$|disk=${root%2}; pp=$disk\ncase "$root" in /dev/mmcblk*p2) disk=${root%p2} ;; esac|
s|\${disk##\*/}\([345]\)|${pp##*/}\1|g
s|"\${disk}3"|"${pp}3"|
