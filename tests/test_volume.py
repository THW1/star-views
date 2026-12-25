#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Check the star list, the projection and the picture of the star map.
# Decisions:   The reference directions (galactic longitude, latitude) come from astropy, stored as numbers.
# Constraints: As tests/test_sky.py; run it with QT_SCALE_FACTOR=1.5 as well.
# === END CONTEXT ===
import pathlib, re, sys, time
import numpy as np
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QJSEngine
from PySide6.QtQuick import QQuickView

root = pathlib.Path(__file__).parent.parent
app = QGuiApplication([])
js = QJSEngine()
volume = js.importModule(str(root/"package/contents/code/volume.mjs"))
assert not volume.isError(), volume.toString()
stars = volume.property("visible").call([200]).toVariant()

# Directions and distances
for name, lon, lat, ly in [("Sirius", 227.23, -8.89, 8.6), ("Vega", 67.45, 19.24, 25.0), ("Arcturus", 15.05, 69.11, 36.7),
                           ("Fomalhaut", 20.49, -64.91, 25.1), ("Aldebaran", 180.97, -20.25, 66.6)]:
    x, y, z = next(s[:3] for s in stars if len(s) > 5 and s[5] == name)
    r = np.linalg.norm([x, y, z]); got = np.degrees(np.arctan2(y, x)) % 360, np.degrees(np.arcsin(z/r))
    print(f"{name}: l {got[0]:.1f}, b {got[1]:.1f}, {r:.1f} light-years")
    assert abs((got[0] - lon + 180) % 360 - 180)*np.cos(np.radians(lat)) < 0.6 and abs(got[1] - lat) < 0.6 and abs(r - ly) < 0.2

# Brightest first; the same limit in both files; no two within half a light-year
mags = [s[3] for s in stars]
assert mags == sorted(mags)
count = [int(re.search(r"COUNT = (\d+)", (root/f).read_text())[1]) for f in ("tools/make_volume.py", "package/contents/code/volume.mjs")]
assert count[0] == count[1] == len(stars)
p = np.array([s[:3] for s in stars])
assert min(np.sort(np.linalg.norm(p - q, axis=1))[1] for q in p[:500]) > 0.35      # 0.5 less rounding

# Projection: Sun in the centre; one turn per day; the stated speed is not exceeded and nearly reached
turn = lambda ms, n: volume.property("turn").call([ms, n]).toNumber()
assert abs(turn(1.8e12 + 86400000, 1) - turn(1.8e12, 1)) < 1e-6 and abs((turn(1.8e12 + 21600000, 1) - turn(1.8e12, 1)) % (2*np.pi) - np.pi/2) < 1e-6
at = lambda angle, q: np.array(volume.property("projector").call([angle, 100, 1920, 1080]).call([js.toScriptValue([float(v) for v in q])]).toVariant())
assert np.allclose(at(1.0, [0, 0, 0])[:3], [960, 540, 1])
inner = [s[:3] for s in stars if np.linalg.norm(s[:3]) <= 100][:300] + [[100, 0, 0]]
dt = 60*2*np.pi/86400
fastest = max(np.linalg.norm(at(a + dt, q)[:2] - at(a, q)[:2])/60 for q in inner for a in np.linspace(0, 6.2, 12))
limit = volume.property("speed").call([1, 1080]).toNumber()
print(f"fastest star {fastest:.3f} px/s, assumed {limit:.3f} px/s")
assert 0.7*limit < fastest <= limit

# The picture
def shot(**settings):
    v = QQuickView(); v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(1280, 720)
    v.setInitialProperties({"fixedTime": 1.8e12, **settings})
    v.setSource(QUrl.fromLocalFile(str(root/"package/contents/ui/VolumeMap.qml"))); v.show()
    end = time.time() + 30
    while not v.rootObject().property("ready"):
        assert time.time() < end, "nothing painted"
        app.processEvents()
    img = v.grabWindow().convertToFormat(QImage.Format_RGBA8888); v.close()
    return np.frombuffer(img.constBits(), np.uint8).reshape(img.height(), img.width(), 4)[..., :3].astype(int)

off = dict(grid=False, rings=False, stems=False, labels=False, markSun=False)
plain = shot(**off); h, w = plain.shape[:2]
angle = turn(1.8e12, 1)
hits = 0
for s in [s for s in stars if np.linalg.norm(s[:3]) <= 100][:40]:
    x, y = volume.property("projector").call([angle, 100, w, h]).call([js.toScriptValue(s[:3])]).toVariant()[:2]
    if 5 < x < w - 5 and 5 < y < h - 5: assert plain[int(y), int(x)].max() > 60, s; hits += 1
print(f"{w}x{h}: {hits} of the 40 brightest stars found where the projection puts them")
assert hits > 30
for aid in off:
    changed = np.count_nonzero(np.abs(shot(**{**off, aid: True}) - plain).max(axis=2) > 8)
    print(f"{aid}: {changed} pixels"); assert changed > 20
print("all passed")
