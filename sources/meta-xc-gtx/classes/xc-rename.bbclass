# XC names for the GTMedia sources: after patching, every "gtx" word in the
# source tree (text files and file names) becomes "xc" ("GTX" -> "XC"), so the
# modules, programs, device nodes, run files, boot folder and partition labels
# carry the XC name. "gtxcombo" (machine/firmware/defconfig ids) stays as it is.
# Producers and consumers of these names all inherit this class.

XC_RENAME_DIRS ?= "${S}"

python xc_rename_sources() {
    import os, re
    rules = [
        (re.compile(rb'libgtx'), b'libxc'),
        (re.compile(rb'-DGTX'), b'-DXC'),
        (re.compile(rb'(?:(?<=\\[nrt])|(?<![A-Za-z]))(?<!build-)gtx(?![-_]?combo)'), b'xc'),
        (re.compile(rb'(?:(?<=\\[nrt])|(?<![A-Za-z]))Gtx(?![-_]?combo)'), b'Xc'),
        (re.compile(rb'(?:(?<=\\[nrt])|(?<![A-Za-z]))GTX(?![a-z])'), b'XC'),
    ]
    def rename(data):
        for pattern, new in rules:
            data = pattern.sub(new, data)
        return data
    for top in (d.getVar('XC_RENAME_DIRS') or '').split():
        if not os.path.isdir(top):
            continue
        for root, dirs, files in os.walk(top, topdown=False):
            if '/.git' in root + '/' or '/.pc' in root + '/':
                continue
            for name in files:
                path = os.path.join(root, name)
                if os.path.islink(path) or name.endswith(('.patch', '.diff')):
                    continue
                with open(path, 'rb') as f:
                    data = f.read()
                if b'\0' in data[:8192]:
                    continue
                new = rename(data)
                if new != data:
                    with open(path, 'wb') as f:
                        f.write(new)
            for name in files + dirs:
                if name in ('.git', '.pc'):
                    continue
                new = rename(name.encode()).decode()
                if new != name:
                    os.rename(os.path.join(root, name), os.path.join(root, new))
}
do_patch[postfuncs] += "xc_rename_sources"
