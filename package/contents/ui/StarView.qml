// === CONTEXT ===
// Purpose:     The picture: points the camera and feeds the sky shader.
// Decisions:   Plain QtQuick without Plasma imports, so the tests can load it outside Plasma.
//              A timer redraws when the sky has moved by at most about a third of a pixel (every few seconds); the result
//              is kept in a layer, so a blinking cursor in the lock screen does not run the shader again.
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

Rectangle {
    id: root
    color: "black"
    property string system: "alpha-centauri"      // or "tour"
    property int tourMinutes: 60
    property bool showName: true        // in the tour
    property int direction: 2
    property real latitude: 54
    property real longitude: 10
    property bool markSun: true
    property bool constellations: false
    property bool constellationNames: true
    property double fixedTime: 0        // ms since epoch; > 0 freezes the clock (tests)

    readonly property var wanted: system === "tour" ? Sky.tourStop(Systems.SYSTEMS, tourMinutes, time)
                                                    : Systems.SYSTEMS.find(s => s.id === system) ?? Systems.SYSTEMS[0]
    property var host: Systems.SYSTEMS[0]       // on show; follows wanted once the cover is closed
    readonly property bool changing: host.id !== wanted.id
    readonly property bool ready: !changing && skyImg.status === Image.Ready
    Component.onCompleted: host = wanted
    // A state, not a signal, decides: at the start the cover is closed already, so there is no "has closed" to wait for
    Timer { running: root.changing && cover.opacity === 1; interval: 1; onTriggered: root.host = root.wanted }
    readonly property size px: Qt.size(Math.max(1, Math.round(width * Screen.devicePixelRatio)),
                                       Math.max(1, Math.round(height * Screen.devicePixelRatio)))
    property double now: Date.now()
    readonly property double time: fixedTime > 0 ? fixedTime : now
    readonly property var cam: direction !== Sky.AT_SUN ? Sky.camera(time, latitude, longitude, direction)
                             : host.sun ? Sky.cameraAt(time, longitude, host.sun)
                             : Sky.camera(time, latitude, longitude, 2)     // the Sun's own sky: look south

    Timer {
        running: root.visible && root.fixedTime <= 0
        repeat: true
        triggeredOnStart: true
        // 150 rather than 333: towards the edges the picture moves up to 2.2 times faster than in the centre (16:9)
        interval: 150 / (Sky.TURN_RATE * root.px.height / (2 * Sky.TAN_V))
        onTriggered: root.now = Date.now()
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
        fragmentShader: "../shaders/sky.frag.qsb"
    }

    Loader {
        anchors.fill: parent
        active: root.constellations
        sourceComponent: Item {
            Canvas {    // size and scale: see VolumeMap.qml
                readonly property var figures: Figures.seenFrom(root.host.pos)
                readonly property var cam: root.cam
                readonly property bool names: root.constellationNames
                width: root.px.width; height: root.px.height
                scale: 1 / Screen.devicePixelRatio
                transformOrigin: Item.TopLeft
                onFiguresChanged: requestPaint()
                onCamChanged: requestPaint()
                onNamesChanged: requestPaint()
                onPaint: Figures.draw(getContext("2d"), width, height, cam, figures, names)
            }
        }
    }

    Item {      // marker around our Sun
        readonly property var at: root.host.sun ? Sky.project(root.cam, root.host.sun, root.width / Math.max(1, root.height)) : null
        visible: root.markSun && at !== null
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
        visible: root.system === "tour" && root.showName
        anchors { left: parent.left; bottom: parent.bottom; leftMargin: root.height / 30; bottomMargin: root.height / 12 }     // clear of a panel
        text: "Sky of " + root.host.name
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
