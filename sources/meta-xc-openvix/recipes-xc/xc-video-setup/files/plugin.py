"""XC HDR policy integrated into OpenViX's native VideoSetup screen.

No forced HDR signaling: Auto follows source metadata and TV EDID. SDR-only
uses the transmitter's documented hdr_priority_mode=2 policy.
"""
from os.path import exists
from Plugins.Plugin import PluginDescriptor
from Components.config import config, ConfigSelection, getConfigListEntry

HDR_PRIORITY = '/sys/class/amhdmitx/amhdmitx0/hdr_priority_mode'
HDR_CAP = '/sys/class/amhdmitx/amhdmitx0/hdr_cap'


def read(path, default=''):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def apply_hdr(element):
    if element.value not in ('0', '1', '2'):
        raise ValueError('Invalid XC HDR policy')
    try:
        with open(HDR_PRIORITY, 'w') as f:
            f.write(element.value)
    except OSError as error:
        print('[XCVideoSetup] Unable to apply HDR policy: %s' % error)


def install():
    if not exists(HDR_PRIORITY):
        return
    if not hasattr(config.av, 'xc_hdr'):
        current = read(HDR_PRIORITY, '0')
        config.av.xc_hdr = ConfigSelection(default=current if current in ('0', '1', '2') else '0', choices=[
            ('0', _('Auto (HDR10 / HLG when supported)')),
            ('1', _('Auto without Dolby Vision')),
            ('2', _('SDR only')),
        ])
        config.av.xc_hdr.addNotifier(apply_hdr)
    from Screens.VideoMode import VideoSetup
    if getattr(VideoSetup, '_xc_hdr_entry', False):
        return
    original = VideoSetup.createSetup

    def createSetup(self, *args, **kwargs):
        original(self, *args, **kwargs)
        if config.av.videoport.value != 'HDMI':
            return
        if not any(len(entry) > 1 and entry[1] is config.av.xc_hdr for entry in self.list):
            cap = read(HDR_CAP)
            formats = [name for name, flag in [('HDR10', 'SMPTE ST 2084: 1'), ('HLG', 'Hybrid Log-Gamma: 1')] if flag in cap]
            hint = _('Auto follows programme metadata and TV capabilities. SDR only disables HDR output.')
            if formats:
                hint += ' ' + _('TV supports: %s') % ', '.join(formats)
            self.list.insert(min(3, len(self.list)), getConfigListEntry(_('HDR / SDR output'), config.av.xc_hdr, hint))
            self['config'].list = self.list
    VideoSetup.createSetup = createSetup
    VideoSetup._xc_hdr_entry = True
    print('[XCVideoSetup] HDR / SDR integrated into OpenViX VideoSetup')


def autostart(reason, **kwargs):
    if reason == 0:
        install()


def Plugins(**kwargs):
    return [PluginDescriptor(name='XC HDR / SDR', where=PluginDescriptor.WHERE_AUTOSTART, fnc=autostart)]
