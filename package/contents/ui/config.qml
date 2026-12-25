// === CONTEXT ===
// Purpose:     Settings page, shown both in the desktop wallpaper dialog and for the lock screen.
// Invariants:  Property names are cfg_<Key> with the keys of config/main.xml; Plasma binds them by name.
// === END CONTEXT ===
import QtQuick
import QtQuick.Window
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import "../code/sky.mjs" as Sky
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

    readonly property var sun: Systems.SYSTEMS.find(s => s.id === cfg_System)?.sun      // none for the Sun itself
    property double now: Date.now()
    Timer { interval: 60000; running: root.visible; repeat: true; onTriggered: root.now = Date.now() }

    function sunText() {
        const compass = ["north", "north-north-east", "north-east", "east-north-east", "east", "east-south-east", "south-east", "south-south-east",
                         "south", "south-south-west", "south-west", "west-south-west", "west", "west-north-west", "north-west", "north-north-west"];
        const [alt, az] = Sky.altAz(now, latitude.value, longitude.value, sun);
        if (alt < 0) return "below the horizon";
        const place = `${Math.round(alt)}° up in the ${compass[Math.round(az / 22.5) % 16]}`;
        const seen = [0, 1, 2, 3].filter(d => {
            const p = Sky.project(Sky.camera(now, latitude.value, longitude.value, d), sun, Screen.width / Screen.height);
            return p && p.every(v => v > 0 && v < 1);
        }).map(d => direction.model[d].toLowerCase());
        return place + (seen.length ? ", visible when looking " + seen.join(" or ") : ", outside all four views");
    }

    QQC2.ComboBox {
        Kirigami.FormData.label: "Sky seen from:"
        model: Systems.SYSTEMS.map(s => s.name)
        currentIndex: Math.max(0, Systems.SYSTEMS.findIndex(s => s.id === root.cfg_System))     // unknown: first, as in StarView
        onActivated: index => root.cfg_System = Systems.SYSTEMS[index].id
    }
    QQC2.ComboBox {
        id: direction
        Kirigami.FormData.label: "Looking:"
        model: ["North", "East", "South", "West", "At our Sun"]
    }
    QQC2.SpinBox {
        id: latitude
        Kirigami.FormData.label: "Latitude (° north):"
        enabled: direction.currentIndex !== Sky.AT_SUN || !root.sun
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
    QQC2.Label {
        Kirigami.FormData.label: "Our Sun now:"
        text: !root.sun ? "this is its own sky" + (direction.currentIndex === Sky.AT_SUN ? ", so the view is south" : "")
            : direction.currentIndex === Sky.AT_SUN ? "in the centre, the sky turns around it" : root.sunText()
    }
}
