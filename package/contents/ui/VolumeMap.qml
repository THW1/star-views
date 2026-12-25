// === CONTEXT ===
// Purpose:     The star map; draws code/volume.mjs whenever the map has turned by about a third of a pixel.
// Decisions:   The canvas is as large as the screen in real pixels and scaled back. A canvas of the item's own size
//              is stretched on scaled displays (125 %, 150 %) and looks blurred.
// Related:     code/volume.mjs, ui/main.qml
// Tests:       tests/test_volume.py
// === END CONTEXT ===
import QtQuick
import QtQuick.Window
import "../code/volume.mjs" as Volume

Rectangle {
    id: root
    color: "black"
    property int lightYears: 100
    property int zoom: 1
    property int turnsPerDay: 1
    property bool grid: false
    property bool rings: true
    property bool stems: true
    property bool labels: true
    property bool markSun: true
    property double fixedTime: 0        // ms since epoch; > 0 freezes the clock (tests)
    property bool ready: false

    readonly property var stars: Volume.visible(lightYears)
    readonly property var show: ({ grid: grid, rings: rings, stems: stems, labels: labels, sun: markSun })
    onStarsChanged: canvas.requestPaint()
    onShowChanged: canvas.requestPaint()
    onZoomChanged: canvas.requestPaint()
    onFixedTimeChanged: canvas.requestPaint()

    Timer {
        running: root.visible && root.fixedTime <= 0
        repeat: true
        interval: 333 / Volume.speed(root.turnsPerDay, canvas.height, root.zoom)
        onTriggered: canvas.requestPaint()
    }
    Canvas {
        id: canvas
        width: Math.max(1, Math.round(root.width * Screen.devicePixelRatio))
        height: Math.max(1, Math.round(root.height * Screen.devicePixelRatio))
        scale: 1 / Screen.devicePixelRatio
        transformOrigin: Item.TopLeft
        onPaint: {
            const angle = Volume.turn(root.fixedTime > 0 ? root.fixedTime : Date.now(), root.turnsPerDay);
            Volume.draw(getContext("2d"), width, height, angle, root.lightYears, root.zoom, root.stars, root.show);
            root.ready = true;
        }
    }
}
