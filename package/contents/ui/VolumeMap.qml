// === CONTEXT ===
// Purpose:     The star map; draws code/volume.mjs whenever something has moved by about a third of a pixel.
// Decisions:   Never more than two pictures a second: on the CPU each costs up to a tenth of a second. Only a run of one
//              hour in the zoomed map gets there; its fast stars then move by more than a pixel at a time.
// Related:     code/volume.mjs, code/sky.mjs (clock of the time-lapse), ui/PixelCanvas.qml, ui/main.qml
// Tests:       tests/test_volume.py
// === END CONTEXT ===
import QtQuick
import "../code/volume.mjs" as Volume
import "../code/sky.mjs" as Sky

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
    property bool lapse: false
    property int lapseHours: 24         // length of a run
    property int lapseSpan: 50000       // years before and after today
    property bool showYear: true
    property double fixedTime: 0        // ms since epoch; > 0 freezes the clock (tests)
    property bool ready: false

    property double now: Date.now()
    readonly property double time: fixedTime > 0 ? fixedTime : now
    readonly property var epoch: lapse ? Sky.lapse(time, new Date(time).getTimezoneOffset(), lapseHours, lapseSpan) : { years: 0, edge: 1e9 }
    readonly property bool jumping: epoch.edge < 3          // the cover hides the jump back at the end of a run
    readonly property real drift: lapse ? Volume.drift(lapseSpan/lapseHours/1800, lightYears, canvas.pixelHeight, zoom) : 0
    readonly property var stars: Volume.visible(lightYears, epoch.years)
    readonly property var show: ({ grid: grid, rings: rings, stems: stems, labels: labels, sun: markSun })
    onStarsChanged: canvas.requestPaint()
    onShowChanged: canvas.requestPaint()
    onZoomChanged: canvas.requestPaint()
    onTimeChanged: canvas.requestPaint()

    Timer {
        running: root.visible && root.fixedTime <= 0
        repeat: true
        // Shorter towards the end of a run, so that the cover closes in time
        interval: Math.max(500, Math.min(root.epoch.edge*1000 - 2500, 333 / (Volume.speed(root.turnsPerDay, canvas.pixelHeight, root.zoom) + root.drift)))
        onTriggered: root.now = Date.now()
    }
    PixelCanvas {
        id: canvas
        anchors.fill: parent
        picture: (ctx, width, height) => {
            const angle = Volume.turn(root.time, root.turnsPerDay);
            Volume.draw(ctx, width, height, angle, root.lightYears, root.zoom, root.stars, root.show);
            root.ready = true;
        }
    }
    Text {
        visible: root.lapse && root.showYear
        anchors { left: parent.left; bottom: parent.bottom; leftMargin: root.height / 30; bottomMargin: root.height / 12 }     // as in StarView.qml
        text: Sky.yearText(root.epoch.years)
        color: "#90c8d4e4"; font.pixelSize: Math.max(12, root.height / 60)
    }
    Rectangle {
        anchors.fill: parent
        color: "black"
        opacity: root.jumping ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { enabled: root.fixedTime <= 0; NumberAnimation { duration: 1200 } }
    }
}
