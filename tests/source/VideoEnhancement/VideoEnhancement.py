"""X-CYBER Amlogic picture controls for OpenViX.

Kernel ABI: common_drivers/drivers/media/enhancement/amvecm/amvecm.c.
Hue and saturation share the post matrix; never replace hue with matrix gain.
"""
from os.path import exists
from Components.config import ConfigNothing, ConfigSelection, ConfigSlider, ConfigSubsection, NoSave, config

AMVECM = "/sys/class/amvecm"


def read(name, default):
    try:
        with open(AMVECM + "/" + name) as f:
            return f.read().strip()
    except OSError:
        return default


def write(name, value):
    with open(AMVECM + "/" + name, "w") as f:
        f.write(str(value))


def pair():
    return tuple(int(x) for x in read("saturation_hue_post", "0 0").split()[:2])


def to_kernel(value, lo, hi):
    delta = int(value) - 128
    return round(delta * (hi / 127 if delta >= 0 else -lo / 128))


def to_slider(value, lo, hi):
    return max(0, min(255, 128 + round(value * (127 / hi if value >= 0 else 128 / -lo))))


class VideoEnhancement:
    def __init__(self):
        config.amvecm = ConfigSubsection()
        config.amvecm.configsteps = NoSave(ConfigSelection(choices=[1, 5, 10, 25], default=1))
        self.errors = []
        for name, lo, hi in (("brightness1", -1024, 1023), ("brightness2", -1024, 1023),
                             ("contrast1", -127, 127), ("contrast2", -127, 127)):
            if not exists(AMVECM + "/" + name):
                setattr(config.amvecm, name, NoSave(ConfigNothing()))
                continue
            initial = to_slider(int(read(name, "0")), lo, hi)
            item = ConfigSlider(default=initial, limits=(0, 255))
            setattr(config.amvecm, name, item)
            item.addNotifier(lambda c, n=name, low=lo, high=hi: self.apply(n, to_kernel(c.value, low, high)))
        for name, index, lo, hi in (("saturation", 0, -128, 128), ("hue", 1, -25, 25)):
            if not exists(AMVECM + "/saturation_hue_post"):
                setattr(config.amvecm, name, NoSave(ConfigNothing()))
                continue
            item = ConfigSlider(default=to_slider(pair()[index], lo, hi), limits=(0, 255))
            setattr(config.amvecm, name, item)
            item.addNotifier(lambda c, i=index, low=lo, high=hi: self.apply_pair(i, to_kernel(c.value, low, high)))
        for name, presets in (("color_bottom", {"full": 0, "limited": (64 << 20) | (64 << 10) | 64}),
                              ("color_top", {"full": 0x3fffffff, "limited": (940 << 20) | (940 << 10) | 940})):
            if not exists(AMVECM + "/" + name):
                setattr(config.amvecm, name, NoSave(ConfigNothing()))
                continue
            raw = int(read(name, hex(presets["full"])), 0)
            # Preserve a custom hardware limit until the user chooses a preset.
            presets = dict(presets)
            choices = [("full", _("Full range (no clipping)")), ("limited", _("Limited range (64..940)"))]
            initial = next((k for k, v in presets.items() if v == raw), "custom")
            if initial == "custom":
                presets["custom"] = raw
                choices.append(("custom", _("Current hardware setting")))
            item = ConfigSelection(choices=choices, default=initial)
            setattr(config.amvecm, name, item)
            item.addNotifier(lambda c, n=name, p=presets: self.apply(n, "0x%x" % p[c.value]))

    def apply(self, name, value):
        try:
            write(name, value)
        except OSError as error:
            self.errors.append((name, str(error)))
            print("[XC VideoEnhancement] %s: %s" % (name, error))

    def apply_pair(self, index, value):
        values = list(pair())
        values[index] = value
        self.apply("saturation_hue_post", "%d %d" % tuple(values))


videoEnhancement = VideoEnhancement()
