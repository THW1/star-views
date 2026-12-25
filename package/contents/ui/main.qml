// === CONTEXT ===
// Purpose:     Plasma entry point; passes the settings to StarView. Used by desktop and lock screen.
// Constraints: Plasma 6 requires WallpaperItem as root item (the lock screen rejects anything else).
// Related:     config/main.xml defines the keys, ui/config.qml edits them.
// === END CONTEXT ===
import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: root
    StarView {
        anchors.fill: parent
        system: root.configuration.System
        direction: root.configuration.Direction
        latitude: root.configuration.Latitude
        longitude: root.configuration.Longitude
        markSun: root.configuration.MarkSun
    }
}
