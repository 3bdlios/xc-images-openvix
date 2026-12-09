import builtins,importlib.util,pathlib,sys,tempfile,types
builtins._=lambda s:s
class Item:
 def __init__(self,default=None,**kwargs):self.value=default
 def addNotifier(self,fn):self.fn=fn;fn(self)
 def setValue(self,v):self.value=v;self.fn(self)
config=types.SimpleNamespace()
m=types.ModuleType('Components.config');m.config=config
m.ConfigNothing=m.ConfigSelection=m.ConfigSlider=Item;m.ConfigSubsection=types.SimpleNamespace;m.NoSave=lambda x:x
sys.modules['Components']=types.ModuleType('Components');sys.modules['Components.config']=m
source=pathlib.Path(__file__).parent/'source/VideoEnhancement/VideoEnhancement.py'
with tempfile.TemporaryDirectory() as d:
 root=pathlib.Path(d)
 for n,v in {'brightness1':'0','brightness2':'0','contrast1':'0','contrast2':'0','saturation_hue_post':'0 0','color_bottom':'0x0','color_top':'0x3fffffff'}.items():(root/n).write_text(v)
 code=source.read_text().replace('AMVECM = "/sys/class/amvecm"','AMVECM = '+repr(d))
 scope={};exec(compile(code,str(source),'exec'),scope)
 for name,lo,hi in [('brightness1',-1024,1023),('brightness2',-1024,1023),('contrast1',-127,127),('contrast2',-127,127)]:
  for val,wanted in [(0,lo),(128,0),(255,hi)]:
   getattr(config.amvecm,name).setValue(val);assert int((root/name).read_text())==wanted
 config.amvecm.hue.setValue(255);config.amvecm.saturation.setValue(0)
 assert (root/'saturation_hue_post').read_text()=='-128 25'
 config.amvecm.hue.setValue(0);assert (root/'saturation_hue_post').read_text()=='-128 -25'
 for name,level in [('color_bottom',64),('color_top',940)]:
  getattr(config.amvecm,name).setValue('limited');assert int((root/name).read_text(),0)==(level<<20)|(level<<10)|level
 assert not scope['videoEnhancement'].errors
print('PASS: neutral, endpoints, shared hue/saturation preservation, RGB packing')
