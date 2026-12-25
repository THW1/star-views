// === CONTEXT ===
// Purpose:     The star map; draws code/volume.mjs whenever the map has turned by about a third of a pixel.
// Related:     code/volume.mjs, ui/PixelCanvas.qml, ui/main.qml
// Tests:       tests/test_volume.py
// === END CONTEXT ===
import QtQuick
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
        interval: 333 / Volume.speed(root.turnsPerDay, canvas.pixelHeight, root.zoom)
        onTriggered: canvas.requestPaint()
    }
    PixelCanvas {
        id: canvas
        anchors.fill: parent
        picture: (ctx, width, height) => {
            const angle = Volume.turn(root.fixedTime > 0 ? root.fixedTime : Date.now(), root.turnsPerDay);
            Volume.draw(ctx, width, height, angle, root.lightYears, root.zoom, root.stars, root.show);
            root.ready = true;
        }
    }
}
