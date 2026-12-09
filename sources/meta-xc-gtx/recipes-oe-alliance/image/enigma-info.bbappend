# The kernel version line uses a bash substitution; the build host's /bin/sh is dash.
# Strip a trailing ".%" from the preferred kernel version the POSIX way.
python () {
    d.setVar('do_install', d.getVar('do_install', False).replace('${variable//.%/}', '${variable%.%}'))
}
