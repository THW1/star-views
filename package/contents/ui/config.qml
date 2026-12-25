// === CONTEXT ===
// Purpose:     Settings page, shown both in the desktop wallpaper dialog and for the lock screen.
// Invariants:  Property names are cfg_<Key> with the keys of config/main.xml; Plasma binds them by name.
// === END CONTEXT ===
import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import "../code/systems.mjs" as Systems

Kirigami.FormLayout {
    id: root
    twinFormLayouts: parentLayout
    property alias formLayout: root

    property string cfg_System
    property alias cfg_Direction: direction.currentIndex
    property alias cfg_Latitude: latitude.value
    property alias cfg_Longitude: longitude.value
    property alias cfg_MarkSun: markSun.checked

    QQC2.ComboBox {
        Kirigami.FormData.label: "Sky seen from:"
        model: Systems.SYSTEMS.map(s => s.name)
        currentIndex: Math.max(0, Systems.SYSTEMS.findIndex(s => s.id === root.cfg_System))     // unknown: first, as in StarView
        onActivated: index => root.cfg_System = Systems.SYSTEMS[index].id
    }
    QQC2.ComboBox {
        id: direction
        Kirigami.FormData.label: "Looking:"
        model: ["North", "East", "South", "West"]
    }
    QQC2.SpinBox {
        id: latitude
        Kirigami.FormData.label: "Latitude (° north):"
        from: -90; to: 90
    }
    QQC2.SpinBox {
        id: longitude
        Kirigami.FormData.label: "Longitude (° east):"
        from: -180; to: 180
    }
    QQC2.CheckBox {
        id: markSun
        Kirigami.FormData.label: "Marker:"
        text: "Show where our Sun is"
    }
}
