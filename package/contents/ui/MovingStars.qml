// === CONTEXT ===
// Purpose:     The stars of the time-lapse, above the Milky Way of the sky shader.
// Decisions:   A file of its own, loaded only when the time-lapse is on: it brings the large list code/moving.mjs.
// Related:     code/motion.mjs, ui/PixelCanvas.qml; loaded by ui/StarView.qml
// Tests:       tests/test_motion.py
// === END CONTEXT ===
import QtQuick
import "../code/motion.mjs" as Motion

Item {
    id: root
    required property var system
    required property real years
    required property var cam

    onSystemChanged: canvas.requestPaint()
    onYearsChanged: canvas.requestPaint()
    onCamChanged: canvas.requestPaint()

    PixelCanvas {
        id: canvas
        anchors.fill: parent
        picture: (ctx, width, height) => Motion.draw(ctx, width, height, Motion.visible(root.system, root.years, root.cam, width, height))
    }
}
