import builtins,sys,types,tempfile,pathlib
builtins._=lambda s:s
class Selection:
 def __init__(self,default,choices):self.value=default;self.choices=choices
 def addNotifier(self,f):self.notify=f;f(self)
 def setValue(self,v):self.value=v;self.notify(self)
config=types.SimpleNamespace(av=types.SimpleNamespace(videoport=types.SimpleNamespace(value='HDMI')))
mod=types.ModuleType('Components.config');mod.config=config;mod.ConfigSelection=Selection;mod.getConfigListEntry=lambda *a:a
sys.modules['Components']=types.ModuleType('Components');sys.modules['Components.config']=mod
sys.modules['Plugins']=types.ModuleType('Plugins');sys.modules['Plugins.Plugin']=types.ModuleType('Plugins.Plugin');sys.modules['Plugins.Plugin'].PluginDescriptor=type('PD',(),{})
class Screen:
 def __init__(self):self.widgets={'config':types.SimpleNamespace(list=[])}
 def __getitem__(self,k):return self.widgets[k]
 def createSetup(self):self.list=[('Resolution',object(),'native entry')];self['config'].list=self.list
sys.modules['Screens']=types.ModuleType('Screens');v=types.ModuleType('Screens.VideoMode');v.VideoSetup=Screen;sys.modules['Screens.VideoMode']=v
source=pathlib.Path(__file__).parent/'source/XCVideoSetup/plugin.py'
with tempfile.TemporaryDirectory() as d:
 policy=pathlib.Path(d)/'policy';policy.write_text('0');cap=pathlib.Path(d)/'cap';cap.write_text('SMPTE ST 2084: 1\nHybrid Log-Gamma: 1\n')
 scope={};code=source.read_text().replace("HDR_PRIORITY = '/sys/class/amhdmitx/amhdmitx0/hdr_priority_mode'",'HDR_PRIORITY = '+repr(str(policy))).replace("HDR_CAP = '/sys/class/amhdmitx/amhdmitx0/hdr_cap'",'HDR_CAP = '+repr(str(cap)))
 exec(compile(code,str(source),'exec'),scope);scope['install']();scope['install']()
 screen=Screen();screen.createSetup();assert len(screen.list)==2;assert 'HDR10, HLG' in screen.list[1][2]
 config.av.xc_hdr.setValue('2');assert policy.read_text()=='2'
 config.av.xc_hdr.setValue('0');assert policy.read_text()=='0'
 config.av.videoport.value='Scart';screen.createSetup();assert len(screen.list)==1
 try:scope['apply_hdr'](types.SimpleNamespace(value='bad'))
 except ValueError:pass
 else:raise AssertionError('invalid policy accepted')
print('PASS: native menu entry, no duplicate hook, HDMI-only, SDR/Auto policy, invalid input rejected')
