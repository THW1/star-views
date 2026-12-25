// === CONTEXT ===
// Purpose:     The picture: points the camera and feeds the sky shader.
// Decisions:   Plain QtQuick without Plasma imports, so the tests can load it outside Plasma.
//              A timer redraws when the sky has moved by at most about a third of a pixel (every few seconds); the result
//              is kept in a layer, so a blinking cursor in the lock screen does not run the shader again.
//              In the time-lapse the shader draws only the Milky Way, and MovingStars.qml the stars. The stars then
//              have a clock of their own: they may need a new picture several times a second, the camera and with
//              it the shader only every few seconds.
//              The time setting moves the sky only. Tour and time-lapse keep to the real clock: they would stop with a sky
//              that stands still.
// Constraints: ShaderEffect maps uniforms by property name; names must equal those in the shader.
// Invariants:  The sky image needs smooth: false and mipmap: false (data texture).
// Related:     code/sky.mjs (camera), code/systems.mjs and images/ (written by tools/make_skies.py)
// Tests:       tests/test_sky.py
// === END CONTEXT ===
import QtQuick
import QtQuick.Window
import "../code/sky.mjs" as Sky
import "../code/systems.mjs" as Systems
import "../code/figures.mjs" as Figures
import "../code/twins.mjs" as Twins

Rectangle {
    id: root
    color: "black"
    property string system: "alpha-centauri"      // or "tour"
    property int tourMinutes: 60
    property bool showName: true        // in the tour
    property int direction: 2
    property int azimuth: 180           // these two only for direction Sky.OWN
    property int viewHeight: 32
    property int timeMode: 0            // as in Sky.shownTime, with the next three
    property int shiftDays: 0
    property int shiftHours: 0
    property string stillAt: ""
    property real latitude: 54
    property real longitude: 10
    property bool markSun: true
    property int hostStar: 0            // 0 not shown, 1 in a dark sky, 2 with daylight
    property int secondStar: 0          // with a host star: 0 not shown, 1 shown, 2 in daylight mode it also lights up the night
    property bool lapse: false
    property int lapseHours: 24         // length of a run
    property int lapseSpan: 50000       // years before and after today
    property bool showYear: true
    property bool constellations: false
    property bool constellationNames: true
    property double fixedTime: 0        // ms since epoch; > 0 freezes the clock (tests)

    readonly property var wanted: system === "tour" ? Sky.tourStop(Systems.SYSTEMS, tourMinutes, clock)
                                                    : Systems.SYSTEMS.find(s => s.id === system) ?? Systems.SYSTEMS[0]
    property var host: Systems.SYSTEMS[0]       // on show; follows wanted once the cover is closed
    readonly property bool changing: host.id !== wanted.id
    function epochAt(ms) { return lapse ? Sky.lapse(ms, new Date(ms).getTimezoneOffset(), lapseHours, lapseSpan) : { years: 0, edge: 1e9 }; }
    readonly property var epoch: epochAt(fixedTime > 0 ? fixedTime : starNow)
    readonly property bool jumping: epoch.edge < 3          // the cover hides the jump back at the end of a run
    readonly property bool ready: !changing && !jumping && skyImg.status === Image.Ready
    Component.onCompleted: host = wanted
    // A state, not a signal, decides: at the start the cover is closed already, so there is no "has closed" to wait for
    Timer { running: root.changing && cover.opacity === 1; interval: 1; onTriggered: root.host = root.wanted }
    readonly property size px: Qt.size(Math.max(1, Math.round(width * Screen.devicePixelRatio)),
                                       Math.max(1, Math.round(height * Screen.devicePixelRatio)))
    property double now: Date.now()             // clock of the camera
    property double starNow: Date.now()         // clock of the stars in the time-lapse
    readonly property double clock: fixedTime > 0 ? fixedTime : now
    readonly property double time: Sky.shownTime(clock, timeMode, shiftDays, shiftHours, stillAt)
    readonly property var sun: Sky.toSun(host, epoch.years)
    readonly property var ahead: Sky.toSun(host, epochAt(clock).years)      // where the camera looks for our Sun
    readonly property var cam: Sky.view(time, latitude, longitude, direction, azimuth, viewHeight, ahead)

    // The host star; looking at our Sun there is no horizon, hence no day either
    readonly property int hostMode: hostStar === 2 && direction === Sky.AT_SUN && ahead ? 1 : hostStar
    readonly property var pair: hostStar && secondStar && Twins.known(host.id) ? Twins.pair(host, time) : null
    readonly property var hostAt: pair ? pair.host : Sky.sunlight(time)
    readonly property real hostHeight: Sky.altAz(time, latitude, longitude, hostAt)[0]
    readonly property real starlight: hostMode === 2 ? Sky.darkness(Math.max(hostHeight, pairGlow)) : 1
    readonly property real pairHeight: pair ? Sky.altAz(time, latitude, longitude, pair.second)[0] : -90
    readonly property real pairGlow: pair && hostMode === 2 && secondStar === 2 ? Twins.glow(pairHeight, pair.light) : -90
    // Real brightness spans a factor of a million; the full Moon would be at 0.19 of the Sun
    readonly property real pairStrength: pair ? Math.pow(pair.light, 0.13) : 0

    Timer {
        running: root.visible && root.fixedTime <= 0
        repeat: true
        triggeredOnStart: true
        // 150 rather than 333: towards the edges the picture moves up to 2.2 times faster than in the centre (16:9)
        interval: 150 / (Sky.TURN_RATE * root.px.height / (2 * Sky.TAN_V))
        onTriggered: root.now = Date.now()
    }
    Timer {     // a third of a pixel for a star that moves 3 arcsec a year, about the fastest that are easy to see
        running: root.visible && root.lapse && root.fixedTime <= 0
        repeat: true
        triggeredOnStart: true
        interval: Math.min(2000, 333 / (3/206265 * root.lapseSpan/root.lapseHours/1800 * root.px.height / (2 * Sky.TAN_V)))
        onTriggered: root.starNow = Date.now()
    }

    Image { id: skyImg; visible: false; mipmap: false; smooth: false; source: "../images/" + root.host.id + ".png" }

    ShaderEffect {
        anchors.fill: parent
        visible: skyImg.status === Image.Ready
        blending: false
        layer.enabled: true
        layer.textureSize: root.px
        function v4(a, w) { return Qt.vector4d(a[0], a[1], a[2], w); }
        property var skyTex: skyImg
        property vector4d camRight: v4(root.cam.right, Sky.TAN_V)
        property vector4d camUp: v4(root.cam.up, width / Math.max(1, height))
        property vector4d camFwd: v4(root.cam.fwd, root.px.height)
        property vector4d options: Qt.vector4d(root.lapse ? 0 : 1, root.hostMode, root.starlight, root.pairStrength)
        property vector4d host: v4(root.hostAt, root.pair?.hostRadius ?? Sky.discRadius(root.host.kelvin))
        // Looking at our Sun: always "risen", as there is no horizon
        function lift(height) { return root.direction === Sky.AT_SUN && root.ahead ? 1 : Math.sin(height*Math.PI/180); }
        property vector4d hostLight: v4(Sky.lightColour(root.host.kelvin), lift(root.hostHeight))
        property vector4d zenith: v4(Sky.zenith(root.time, root.latitude, root.longitude), Sky.skyLevel(root.hostHeight))
        // Most second stars are mere points: then a dot, larger than those of the stars around it
        property vector4d twin: root.pair ? v4(root.pair.second, Math.max(root.pair.radius, 0.0007 + 0.002*root.pairStrength)) : Qt.vector4d(0, 0, 1, 0)
        property vector4d twinLight: root.pair ? v4(Sky.lightColour(root.pair.kelvin), lift(root.pairHeight)) : Qt.vector4d(1, 1, 1, 0)
        property vector4d glow: Qt.vector4d(Sky.skyLevel(root.pairGlow), 0, 0, 0)
        fragmentShader: "../shaders/sky.frag.qsb"
    }

    Loader {
        id: moving
        anchors.fill: parent
        opacity: root.starlight
        function load() {
            if (root.lapse) setSource("MovingStars.qml", { system: Qt.binding(() => root.host), years: Qt.binding(() => root.epoch.years),
                                                           cam: Qt.binding(() => root.cam) });
            else source = "";
        }
        Component.onCompleted: load()
        Connections { target: root; function onLapseChanged() { moving.load(); } }
    }
    Loader {
        anchors.fill: parent
        active: root.constellations
        opacity: root.starlight
        sourceComponent: Item {
            PixelCanvas {
                anchors.fill: parent
                readonly property var figures: Figures.seenFrom(Sky.place(root.host, root.epoch.years), root.epoch.years)
                readonly property var cam: root.cam
                readonly property bool names: root.constellationNames
                onFiguresChanged: requestPaint()
                onCamChanged: requestPaint()
                onNamesChanged: requestPaint()
                picture: (ctx, width, height) => Figures.draw(ctx, width, height, cam, figures, names)
            }
        }
    }

    Item {      // marker around our Sun
        readonly property var at: root.sun ? Sky.project(root.cam, root.sun, root.width / Math.max(1, root.height)) : null
        visible: root.markSun && at !== null
        opacity: root.starlight
        x: at ? at[0] * root.width : 0
        y: at ? at[1] * root.height : 0
        Rectangle {
            id: ring
            anchors.centerIn: parent
            width: Math.round(root.height / 45); height: width; radius: width / 2
            color: "transparent"; border.color: "#80ffd890"; border.width: 1
        }
        Text {
            anchors { left: ring.right; leftMargin: 4; verticalCenter: ring.verticalCenter }
            text: "Sun"; color: "#a0ffd890"; font.pixelSize: Math.max(11, root.height / 75)
        }
    }

    Text {
        readonly property string name: root.system === "tour" && root.showName ? "Sky of " + root.host.name : ""
        readonly property string year: root.lapse && root.showYear ? Sky.yearText(root.epoch.years) : ""
        anchors { left: parent.left; bottom: parent.bottom; leftMargin: root.height / 30; bottomMargin: root.height / 12 }     // clear of a panel
        text: [name, year].filter(t => t).join(", ")
        color: "#90c8d4e4"; font.pixelSize: Math.max(12, root.height / 60)
    }
    // CTX: Hides the jump from one sky to the next.
    // Invariant: last child, it has to paint over everything.
    Rectangle {
        id: cover
        anchors.fill: parent
        color: "black"
        opacity: root.ready ? 0 : 1
        visible: opacity > 0
        Behavior on opacity { enabled: root.fixedTime <= 0; NumberAnimation { duration: 1200 } }
    }
}
