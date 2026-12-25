#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Render StarView.qml or VolumeMap.qml to a picture at given local times; also prints frame times.
# Constraints: Needs PySide6 and an OpenGL driver (software Mesa is enough, just slow).
# Usage:       render.py out.png WxH system north|east|south|west|at-sun 2026-12-24T22:00 [latitude] [nomark] [lines]
#                        [lapse:YEARS] (runs of 24 h, so noon is today and 18:00 half of YEARS ahead)
#                        [star|day] (host star in a dark sky or with daylight) [twin|twinlight] (second star, or lighting up the night)
#              render.py out.png WxH map 50|100|200 2026-12-24T22:00 [grid] [plain] [zoom] [lapse:YEARS]
#              Several jobs: separate them with "--".
# === END CONTEXT ===
import datetime as dt, pathlib, sys, time
from PySide6.QtCore import QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickView

errors = []
qInstallMessageHandler(lambda t, c, m: (errors.append(m), print("QT:", m, file=sys.stderr)))
app = QGuiApplication(sys.argv[:1])
ui = pathlib.Path(__file__).parent.parent / "package/contents/ui"
jobs = [[]]
for a in sys.argv[1:]:
    if a == "--": jobs.append([])
    else: jobs[-1].append(a)
for out, size, system, direction, when, *rest in jobs:
    v = QQuickView(); v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(*map(int, size.split("x")))
    time_ms = dt.datetime.fromisoformat(when).timestamp()*1000
    lapse = {"lapse": any(r.startswith("lapse") for r in rest), "lapseSpan": next((int(r[6:]) for r in rest if r.startswith("lapse")), 1000)}
    if system == "map":
        aids = "plain" not in rest
        v.setInitialProperties({"fixedTime": time_ms, "lightYears": int(direction), "grid": "grid" in rest, "zoom": next((int(r) for r in rest if r.isdigit()), 1), "rings": aids,
                                "stems": aids, "labels": aids, "markSun": aids, **lapse})
    else: v.setInitialProperties({"system": system, "direction": ["north", "east", "south", "west", "at-sun"].index(direction),
        "fixedTime": time_ms, "markSun": "nomark" not in rest,
        "latitude": next((float(r) for r in rest if r.lstrip("-").isdigit()), 54.0), "constellations": "lines" in rest, "secondStar": 1 if "twin" in rest else 2 if "twinlight" in rest else 0, "hostStar": 1 if "star" in rest else 2 if "day" in rest else 0,
        **lapse})
    v.setSource(QUrl.fromLocalFile(str(ui / ("VolumeMap.qml" if system == "map" else "StarView.qml")))); v.show()
    end = time.time() + 30
    while not v.rootObject().property("ready") and time.time() < end: app.processEvents()
    settle = time.time() + 0.4                       # canvases paint only once the window is really there
    while time.time() < settle: app.processEvents()
    v.grabWindow()                                   # first frame includes shader compilation
    v.rootObject().setProperty("fixedTime", v.rootObject().property("fixedTime") + 1000)
    app.processEvents()
    t = time.time(); img = v.grabWindow(); ms = (time.time() - t)*1000
    img.save(out); print(out, img.size().toTuple(), f"{ms:.0f} ms"); v.close(); v.deleteLater()
sys.exit(bool(errors))
