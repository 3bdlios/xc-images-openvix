"""XC boot options: the boot menu at every start, and starting from the boot drive first."""
import os
from subprocess import run

from Plugins.Plugin import PluginDescriptor
from Screens.ChoiceBox import ChoiceBox
from Screens.MessageBox import MessageBox

BOOT = '/run/xc-boot'
FLAG = BOOT + '/xc/usb-system-menu'
CHOSEN = '/etc/xc-bootmenu-chosen'
ENVTOOL = '/usr/sbin/xc-boot-env'


def available():
    return os.path.isfile(BOOT + '/xc/raw-kernel-v1')


def menuShown():
    return os.path.isfile(FLAG)


def setMenuShown(show):
    if show:
        with open(FLAG, 'w') as flag:
            flag.write('XC boot menu\n')
    elif os.path.isfile(FLAG):
        os.remove(FLAG)
    # Updates keep this choice (xc-boot-default menu-default).
    open(CHOSEN, 'w').close()
    os.sync()


def driveFirst():
    result = run([ENVTOOL, 'status'], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else 'error'


class Options:
    def __init__(self, session):
        self.session = session
        self.show()

    def show(self):
        drive = driveFirst()
        menu = _('shown') if menuShown() else _('hidden')
        driveText = {'on': _('on'), 'off': _('off'), 'other': _('set in the recovery')}.get(drive, _('unknown'))
        self.drive = drive
        self.session.openWithCallback(self.chosen, ChoiceBox, title=_('XC boot options'), list=[
            (_('Boot menu at startup: %s') % menu, 'menu'),
            (_('Start from the boot drive first: %s') % driveText, 'drive')])

    def chosen(self, answer):
        if answer is None:
            return
        try:
            if answer[1] == 'menu':
                show = not menuShown()
                setMenuShown(show)
                text = _('The boot menu appears at every start.') if show else _('The receiver starts the default system directly.')
            else:
                if self.drive not in ('on', 'off'):
                    self.session.open(MessageBox, _('The boot settings of this receiver are managed by the recovery (Multiboot).'), MessageBox.TYPE_INFO)
                    return
                action = 'disable' if self.drive == 'on' else 'enable'
                result = run([ENVTOOL, action], capture_output=True, text=True)
                if result.returncode:
                    raise OSError(result.stderr.strip() or action)
                text = _('The receiver starts from the XC SD card or USB drive first, so a restart from Android returns to Enigma2.') if action == 'enable' else _('The receiver starts the factory system (Android) unless Enigma2 restarts it.')
        except OSError as error:
            self.session.open(MessageBox, _('The boot setting could not be saved: %s') % error, MessageBox.TYPE_ERROR)
            return
        self.session.open(MessageBox, text + '\n' + _('The setting applies at the next start.'), MessageBox.TYPE_INFO, timeout=6)


def main(session, **kwargs):
    Options(session)


# Setup > System: the menu key is "extended" in OpenATV, "system" in OpenBH.
SYSTEM_MENU = 'system' if os.path.isfile('/usr/lib/enigma2/python/Tools/Multiboot.pyc') or os.path.isfile('/usr/lib/enigma2/python/Tools/Multiboot.py') else 'extended'


def menu(menuid, **kwargs):
    if menuid == SYSTEM_MENU and available():
        return [(_('XC boot options'), main, 'xc_bootmenu', 50)]
    return []


def Plugins(**kwargs):
    return [PluginDescriptor(name=_('XC boot options'), description=_('Boot menu and boot drive settings'), where=PluginDescriptor.WHERE_MENU, fnc=menu)]
