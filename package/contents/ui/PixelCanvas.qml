// === CONTEXT ===
// Purpose:     A canvas that is painted in real pixels of the screen, as the drawing functions in code/ expect.
// Decisions:   Qt already gives a canvas the pixels of a scaled display (125 %, 150 %) and scales what is drawn; only
//              the coordinates have to be scaled back. Rejected: a canvas as large as the screen in pixels, shrunk
//              to fit - Qt enlarges that one as well, and the picture gets soft.
// Related:     used by VolumeMap.qml, MovingStars.qml and StarView.qml (constellations)
// Tests:       tests/test_motion.py (sharpness, with QT_SCALE_FACTOR=1.25)
// === END CONTEXT ===
import QtQuick
import QtQuick.Window

Canvas {
    property var picture: (ctx, width, height) => {}        // draws the picture
    readonly property real ratio: Screen.devicePixelRatio
    readonly property int pixelWidth: Math.max(1, Math.round(width * ratio))
    readonly property int pixelHeight: Math.max(1, Math.round(height * ratio))
    onRatioChanged: requestPaint()
    onPaint: {
        const ctx = getContext("2d");
        ctx.save();
        ctx.scale(1 / ratio, 1 / ratio);
        picture(ctx, pixelWidth, pixelHeight);
        ctx.restore();
    }
}
