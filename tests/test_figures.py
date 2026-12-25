#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Check the constellation figures: right stars, right places, and what happens to the host star.
# Decisions:   Reference angles between stars come from their catalogue coordinates (astropy), stored as numbers.
# Constraints: As tests/test_sky.py; run it with QT_SCALE_FACTOR=1.5 as well.
# === END CONTEXT ===
import pathlib, time
import numpy as np
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QJSEngine
from PySide6.QtQuick import QQuickView

root = pathlib.Path(__file__).parent.parent
app = QGuiApplication([])
js = QJSEngine()
module = js.importModule(str(root/"package/contents/code/figures.mjs"))
assert not module.isError(), module.toString()
systems = {s["id"]: s for s in js.importModule(str(root/"package/contents/code/systems.mjs")).property("SYSTEMS").toVariant()}
def seen(system): return {n: pairs for n, pairs, _ in module.property("seenFrom").call([js.toScriptValue(systems[system]["pos"])]).toVariant()}
def has(pairs, star): return min((np.degrees(np.arccos(min(1, np.dot(d, star)))) for p in pairs for d in p), default=180) < 0.1
vec = lambda ra, dec: np.array([np.cos(np.radians(dec))*np.cos(np.radians(ra)), np.cos(np.radians(dec))*np.sin(np.radians(ra)), np.sin(np.radians(dec))])

earth = seen("sun")
assert len(earth) == 88
for name, ra, dec in [("Orion", 88.79294, 7.40706), ("Orion", 78.63447, -8.20164), ("Lyra", 279.23473, 38.78369), ("Boötes", 213.9153, 19.18241), ("Crux", 186.6496, -63.09909)]:
    assert has(earth[name], vec(ra, dec)), (name, ra, dec)
angles = np.degrees([np.arccos(min(1, np.dot(a, b))) for pairs in earth.values() for a, b in pairs])
print(f"Earth: 88 figures, {len(angles)} lines, longest {angles.max():.1f} deg")
assert angles.max() < 30                                    # LONG in figures.mjs

# The host star itself has no direction, its lines disappear; everything else stays
for system, figure in (("vega", "Lyra"), ("arcturus", "Boötes"), ("sirius", "Canis Major")):
    there = seen(system)
    lost = sum(map(len, earth.values())) - sum(map(len, there.values()))
    print(f"{system}: {figure} has {len(there[figure])} of {len(earth[figure])} lines")
    assert 0 < lost == len(earth[figure]) - len(there[figure])

# In the picture the lines end at drawn stars
def shot(system, lines):
    v = QQuickView(); v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(1280, 720)
    v.setInitialProperties({"system": system, "direction": 2, "fixedTime": 1.798236e12, "constellations": lines, "constellationNames": False, "markSun": False})
    v.setSource(QUrl.fromLocalFile(str(root/"package/contents/ui/StarView.qml"))); v.show()
    end = time.time() + 1
    while time.time() < end: app.processEvents()
    assert v.rootObject().property("ready")
    img = v.grabWindow().convertToFormat(QImage.Format_RGBA8888); cam = v.rootObject().property("cam").toVariant(); v.close()
    return np.frombuffer(img.constBits(), np.uint8).reshape(img.height(), img.width(), 4)[..., :3].max(axis=2).astype(int), cam

for system in ("sun", "arcturus"):
    plain, cam = shot(system, False); lined, _ = shot(system, True)
    h, w = plain.shape; total = stars = drawn = 0
    for pairs in seen(system).values():
        for a, b in pairs:
            ends = []
            for d in (a, b):
                x, y, z = (np.dot(cam[k], d) for k in ("right", "up", "fwd"))
                if z > 0.1: ends.append((w/2 + x/z*h/2/np.tan(np.pi/6), h/2 - y/z*h/2/np.tan(np.pi/6)))
            if len(ends) < 2 or not all(5 < x < w - 5 and 5 < y < h - 5 for x, y in ends): continue
            (x, y), (x2, y2) = ends; mx, my = int((x + x2)/2), int((y + y2)/2)
            stars += plain[int(y) - 3:int(y) + 4, int(x) - 3:int(x) + 4].max() > 60
            drawn += (lined - plain)[my - 1:my + 2, mx - 1:mx + 2].max() > 5
            total += 1
    print(f"{system} {w}x{h}: {total} lines in the picture, {stars} start at a star, {drawn} are drawn")
    assert stars >= 0.9*drawn > 20
print("all passed")
