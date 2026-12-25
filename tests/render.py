#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Render StarView.qml to a picture at given local times; also prints frame times.
# Constraints: Needs PySide6 and an OpenGL driver (software Mesa is enough, just slow).
# Usage:       render.py out.png WxH system north|east|south|west|at-sun 2026-12-24T22:00 [latitude] [nomark]
#              Several jobs: separate them with "--".
# === END CONTEXT ===
import datetime as dt, pathlib, sys, time
from PySide6.QtCore import QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickView

errors = []
qInstallMessageHandler(lambda t, c, m: (errors.append(m), print("QT:", m, file=sys.stderr)))
app = QGuiApplication(sys.argv[:1])
qml = pathlib.Path(__file__).parent.parent / "package/contents/ui/StarView.qml"
jobs = [[]]
for a in sys.argv[1:]:
    if a == "--": jobs.append([])
    else: jobs[-1].append(a)
for out, size, system, direction, when, *rest in jobs:
    v = QQuickView(); v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(*map(int, size.split("x")))
    v.setInitialProperties({"system": system, "direction": ["north", "east", "south", "west", "at-sun"].index(direction),
        "fixedTime": dt.datetime.fromisoformat(when).timestamp()*1000, "markSun": "nomark" not in rest,
        "latitude": next((float(r) for r in rest if r != "nomark"), 54.0)})
    v.setSource(QUrl.fromLocalFile(str(qml))); v.show()
    end = time.time() + 30
    while not v.rootObject().property("ready") and time.time() < end: app.processEvents()
    v.grabWindow()                                   # first frame includes shader compilation
    v.rootObject().setProperty("fixedTime", v.rootObject().property("fixedTime") + 1000)
    t = time.time(); img = v.grabWindow(); ms = (time.time() - t)*1000
    img.save(out); print(out, img.size().toTuple(), f"{ms:.0f} ms"); v.close(); v.deleteLater()
sys.exit(bool(errors))
