from pathlib import Path
import tarfile,io,subprocess,hashlib,json
p=Path(__file__).resolve().parent;out=p/'packages';out.mkdir(exist_ok=True)
def pack(name,version,files,depends,description,extra=''):
 work=p/'package-work'/name;work.mkdir(parents=True,exist_ok=True)
 def tar(n,items):
  with tarfile.open(work/n,'w:gz',format=tarfile.GNU_FORMAT) as t:
   for path,data,mode in items:
    m=tarfile.TarInfo('./'+path);m.size=len(data);m.mode=mode;m.uid=m.gid=0;m.mtime=0;t.addfile(m,io.BytesIO(data))
 control=f'Package: {name}\nVersion: {version}\nArchitecture: xcyber\nMaintainer: XC OpenViX\nSection: base\nPriority: optional\nDepends: {depends}\nDescription: {description}\n{extra}'
 pre=b'''#!/bin/sh
[ -n "$D" ] && exit 0
if ! grep -qi '^distro=openvix$' /etc/image-version; then
 echo 'This package is for XC OpenViX only.' >&2
 exit 1
fi
'''
 post=b'''#!/bin/sh
if [ -z "$D" ]; then
 for dir in /usr/lib/enigma2/python/Plugins/SystemPlugins/VideoEnhancement /usr/lib/enigma2/python/Plugins/SystemPlugins/XCVideoSetup; do
  [ ! -d "$dir" ] || python3 -m compileall -q -b "$dir" || exit 1
 done
fi
exit 0
'''
 tar('control.tar.gz',[('control',control.encode(),0o644),('preinst',pre,0o755),('postinst',post,0o755)])
 tar('data.tar.gz',files);(work/'debian-binary').write_bytes(b'2.0\n')
 ipk=(out/f'{name}_{version}_xcyber.ipk').resolve()
 subprocess.run(['ar','rc',str(ipk),str(work/'debian-binary'),str(work/'control.tar.gz'),str(work/'data.tar.gz')],check=True)
 return ipk
for plugin,name,version in [('VideoEnhancement','enigma2-plugin-systemplugins-videoenhancement','6.9+git31693+755a1d30+755a1d378f-r1.xc1.xcve1'),('XCVideoSetup','enigma2-plugin-systemplugins-xcvideosetup','1.0-r0')]:
 files=[('usr/lib/enigma2/python/Plugins/SystemPlugins/'+plugin+'/'+f.name,f.read_bytes(),0o644) for f in (p/'source'/plugin).glob('*.py')]
 pack(name,version,files,'enigma2, python3-core, python3-compile','XC OpenViX '+('picture controls' if plugin=='VideoEnhancement' else 'native HDR / SDR video setting'))
files=[]
for arch in ['all','aarch64','xcyber']:
 files.append((f'etc/opkg/{arch}-feed.conf',f'src/gz xc-openvix-{arch} https://raw.githubusercontent.com/3bdlios/xc-images-openvix/main/feed/{arch}\n'.encode(),0o644))
 files.append((f'etc/opkg/static-{arch}-feed.conf',b'# XC OpenViX: static packages use the architecture feed.\n',0o644))
pack('oe-alliance-feeds-configs','1.0-r7.xc1',files,'enigma2-plugin-systemplugins-videoenhancement (>= 6.9+git31693+755a1d30+755a1d378f-r1.xc1.xcve1), enigma2-plugin-systemplugins-xcvideosetup','XC OpenViX private distribution package feeds',extra='Replaces: distro-feed-configs\nConflicts: distro-feed-configs\n')
(p/'packages/SHA256SUMS').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n' for f in sorted(out.glob('*.ipk'))))
print('\n'.join(f.name for f in out.glob('*.ipk')))
