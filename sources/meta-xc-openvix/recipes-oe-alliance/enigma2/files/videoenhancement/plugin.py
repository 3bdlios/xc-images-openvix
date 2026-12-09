"""Native OpenViX setup screen for the XC Amlogic picture controls."""
from os.path import exists
from Components.config import config, getConfigListEntry, ConfigNothing
from Plugins.Plugin import PluginDescriptor
from Screens.Setup import Setup
from . import VideoEnhancement

CONTROLS = (
    ('brightness1', 'Brightness Video', 'Brightness applied to the video layer only. Does not affect menus or OSD.'),
    ('brightness2', 'Brightness Video & OSD', 'Brightness applied to the video and the user interface.'),
    ('color_bottom', 'RGB clamp (lower)', 'Lower RGB clipping limit: full range or broadcast limited range.'),
    ('color_top', 'RGB clamp (upper)', 'Upper RGB clipping limit: full range or broadcast limited range.'),
    ('contrast1', 'Contrast Video', 'Contrast applied to the video layer only.'),
    ('contrast2', 'Contrast Video & OSD', 'Contrast applied to the video and the user interface.'),
    ('hue', 'Hue', 'Adjust the picture hue without replacing the saturation setting.'),
    ('saturation', 'Saturation', 'Adjust saturation without replacing the hue setting.'),
)

class VideoEnhancementSetup(Setup):
    def __init__(self, session):
        Setup.__init__(self, session, None)
        self.setTitle(_('Video enhancement setup'))

    def createSetup(self, *args, **kwargs):
        self.list = [getConfigListEntry(_(label), getattr(config.amvecm, name), _(hint))
                     for name, label, hint in CONTROLS
                     if not isinstance(getattr(config.amvecm, name), ConfigNothing)]
        self['config'].list = self.list


def main(session, **kwargs):
    session.open(VideoEnhancementSetup)


def menu(menuid, **kwargs):
    return [(_('Video enhancement setup'), main, 'videoenhancement_setup', 5)] if menuid == 'av' else []


def Plugins(**kwargs):
    if not exists('/sys/class/amvecm/brightness1'):
        return []
    return [PluginDescriptor(name=_('Video enhancement setup'), description=_('XC picture controls'),
                             where=PluginDescriptor.WHERE_MENU, fnc=menu)]
