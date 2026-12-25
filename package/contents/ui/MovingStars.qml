// === CONTEXT ===
// Purpose:     The stars of the time-lapse, above the Milky Way of the sky shader.
// Decisions:   A file of its own, loaded only when the time-lapse is on: it brings the large list code/moving.mjs.
//              Canvas in real pixels, scaled back; see VolumeMap.qml.
// Related:     code/motion.mjs, loaded by ui/StarView.qml
// Tests:       tests/test_motion.py
// === END CONTEXT ===
import QtQuick
import QtQuick.Window
import "../code/motion.mjs" as Motion

Item {
    id: root
    required property var system
    required property real years
    required property var cam
    required property size px

    onSystemChanged: canvas.requestPaint()
    onYearsChanged: canvas.requestPaint()
    onCamChanged: canvas.requestPaint()

    Canvas {
        id: canvas
        width: root.px.width; height: root.px.height
        scale: 1 / Screen.devicePixelRatio
        transformOrigin: Item.TopLeft
        onPaint: Motion.draw(getContext("2d"), width, height, Motion.visible(root.system, root.years, root.cam, width, height))
    }
}
