# XC: a fixed tuxtxt revision. OpenATV builds it from AUTOREV, so any rebuild of
# enigma2 picked up a newer libtuxtxt and its feed update then depended on a
# library not in the XC feed (opkg left enigma2 at the old version).
SRCREV = "6279329f8920ee961cb445b90fd406ad7ffc27bd"
