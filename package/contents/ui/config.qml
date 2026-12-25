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
import "../code/twins.mjs" as Twins

Kirigami.FormLayout {
    id: root
    twinFormLayouts: parentLayout
    property alias formLayout: root

    property alias cfg_View: view.currentIndex
    property string cfg_System
    property alias cfg_TourMinutes: tour.value
    property alias cfg_ShowName: showName.checked
    property alias cfg_Direction: direction.currentIndex
    property alias cfg_Azimuth: azimuth.value
    property alias cfg_ViewHeight: viewHeight.value
    property alias cfg_TimeMode: timeMode.currentIndex
    property alias cfg_ShiftDays: shiftDays.value
    property alias cfg_ShiftHours: shiftHours.value
    property alias cfg_StillAt: stillAt.text
    property alias cfg_Latitude: latitude.value
    property alias cfg_Longitude: longitude.value
    property alias cfg_HostStar: hostStar.currentIndex
    property alias cfg_SecondStar: secondStar.currentIndex
    property alias cfg_Lapse: lapse.checked
    property int cfg_LapseHours
    property int cfg_LapseSpan
    property alias cfg_ShowYear: showYear.checked
    property alias cfg_Constellations: lines.checked
    property alias cfg_ConstellationNames: lineNames.checked
    property alias cfg_MarkSun: markSun.checked
    property int cfg_MapRadius
    property int cfg_Zoom
    property alias cfg_TurnsPerDay: turns.value
    property alias cfg_Rings: rings.checked
    property alias cfg_Grid: grid.checked
    property alias cfg_Stems: stems.checked
    property alias cfg_Labels: labels.checked
    property alias cfg_Plain: plain.checked

    readonly property bool map: view.currentIndex === 1

    readonly property var ids: Systems.SYSTEMS.map(s => s.id).concat("tour")
    readonly property bool touring: cfg_System === "tour"
    readonly property var host: touring ? Sky.tourStop(Systems.SYSTEMS, tour.value, now) : Systems.SYSTEMS.find(s => s.id === cfg_System)
    readonly property var sun: host ? Sky.toSun(host, lapse.checked ? Sky.lapse(now, new Date(now).getTimezoneOffset(), cfg_LapseHours, cfg_LapseSpan).years : 0)
                                    : undefined      // none for the Sun itself
    property double now: Date.now()
    Timer { interval: 60000; running: root.visible; repeat: true; onTriggered: root.now = Date.now() }

    readonly property double shown: Sky.shownTime(now, timeMode.currentIndex, shiftDays.value, shiftHours.value, stillAt.text)
    readonly property var pair: host && secondStar.currentIndex > 0 && Twins.known(host.id) ? Twins.pair(host, shown) : null

    function whereIs(dir) {
        const compass = ["north", "north-north-east", "north-east", "east-north-east", "east", "east-south-east", "south-east", "south-south-east",
                         "south", "south-south-west", "south-west", "west-south-west", "west", "west-north-west", "north-west", "north-north-west"];
        const [alt, az] = Sky.altAz(shown, latitude.value, longitude.value, dir);
        const inPicture = cam => {
            const p = Sky.project(cam, dir, Screen.width / Screen.height);
            return p && p.every(v => v > 0 && v < 1);
        };
        const place = alt < 0 ? "below the horizon" : `${Math.round(alt)}° up in the ${compass[Math.round(az / 22.5) % 16]} (${Math.round(az) % 360}°)`;
        if (inPicture(Sky.view(shown, latitude.value, longitude.value, direction.currentIndex, azimuth.value, viewHeight.value, sun))) return place + ", in the picture";
        if (alt < 0) return place;
        const seen = [0, 1, 2, 3].filter(d => inPicture(Sky.camera(shown, latitude.value, longitude.value, d))).map(d => direction.model[d].toLowerCase());
        return place + (seen.length ? ", visible when looking " + seen.join(" or ") : ", outside the four compass views");
    }

    QQC2.ComboBox {
        id: view
        Kirigami.FormData.label: "View:"
        model: ["Night sky", "Star map"]
    }
    QQC2.ComboBox {
        visible: !root.map
        Kirigami.FormData.label: "Sky seen from:"
        model: Systems.SYSTEMS.map(s => s.name).concat("Tour through all")
        currentIndex: Math.max(0, root.ids.indexOf(root.cfg_System))     // unknown: first, as in StarView
        onActivated: index => root.cfg_System = root.ids[index]
    }
    QQC2.SpinBox {
        id: tour
        visible: !root.map && root.touring
        Kirigami.FormData.label: "Change every (min):"
        from: 1; to: 1440
    }
    QQC2.CheckBox {
        id: showName
        visible: !root.map && root.touring
        text: "Show its name, now: " + (root.host?.name ?? "")
    }
    QQC2.ComboBox {
        id: direction
        visible: !root.map
        Kirigami.FormData.label: "Looking:"
        model: ["North", "East", "South", "West", "At our Sun", "Own direction"]
    }
    QQC2.SpinBox {
        id: azimuth
        visible: !root.map && direction.currentIndex === Sky.OWN
        Kirigami.FormData.label: "Towards (0° north, 90° east):"
        from: 0; to: 359; stepSize: 5; wrap: true
    }
    QQC2.SpinBox {
        id: viewHeight
        visible: !root.map && direction.currentIndex === Sky.OWN
        Kirigami.FormData.label: "Height of the centre (°):"
        from: 32; to: 90; stepSize: 5
    }
    QQC2.ComboBox {
        id: timeMode
        visible: !root.map
        Kirigami.FormData.label: "Time:"
        model: ["Now", "Shifted", "Stands still"]
    }
    QQC2.SpinBox {
        id: shiftDays
        visible: !root.map && timeMode.currentIndex === 1
        Kirigami.FormData.label: "Days ahead (- back):"
        from: -366; to: 366
    }
    QQC2.SpinBox {
        id: shiftHours
        visible: !root.map && timeMode.currentIndex === 1
        Kirigami.FormData.label: "Hours ahead (- back):"
        from: -23; to: 23
    }
    QQC2.TextField {
        id: stillAt
        visible: !root.map && timeMode.currentIndex === 2
        Kirigami.FormData.label: "At:"
        placeholderText: "2026-06-21 00:00"
    }
    QQC2.Label {
        visible: !root.map && timeMode.currentIndex > 0
        Kirigami.FormData.label: "The sky shows:"
        text: timeMode.currentIndex === 2 && isNaN(Sky.parseTime(stillAt.text)) ? "now, as this is not a date and time like 2026-06-21 00:00"
                                                                               : Qt.formatDateTime(new Date(root.shown), "d MMM yyyy, hh:mm")
    }
    QQC2.SpinBox {
        id: latitude
        visible: !root.map
        Kirigami.FormData.label: "Latitude (° north):"
        enabled: direction.currentIndex !== Sky.AT_SUN || !root.sun
        from: -90; to: 90
    }
    QQC2.SpinBox {
        id: longitude
        visible: !root.map
        Kirigami.FormData.label: "Longitude (° east):"
        from: -180; to: 180
    }
    QQC2.ComboBox {
        readonly property var radii: [50, 100, 200]
        visible: root.map
        Kirigami.FormData.label: "Radius:"
        model: radii.map(r => r + " light-years")
        currentIndex: Math.max(0, radii.indexOf(root.cfg_MapRadius))
        onActivated: index => root.cfg_MapRadius = radii[index]
    }
    QQC2.ComboBox {
        readonly property var steps: [1, 2, 4, 8]
        visible: root.map
        Kirigami.FormData.label: "Zoom to the Sun:"
        model: ["Whole map", "2×", "4×", "8×"]
        currentIndex: Math.max(0, steps.indexOf(root.cfg_Zoom))
        onActivated: index => root.cfg_Zoom = steps[index]
    }
    QQC2.SpinBox {
        id: turns
        visible: root.map
        Kirigami.FormData.label: "Turns per day:"
        from: 1; to: 12
    }
    QQC2.ComboBox {
        id: hostStar
        visible: !root.map
        Kirigami.FormData.label: "Host star:"
        model: ["Not shown, always dark", "Rises and sets, dark sky", "Rises and sets, daylight"]
    }
    QQC2.ComboBox {
        id: secondStar
        visible: !root.map && (root.touring || Twins.known(root.cfg_System))
        enabled: hostStar.currentIndex > 0
        Kirigami.FormData.label: "Second star:"
        // Always all three: a list that changes would reset the choice
        model: ["Not shown", "Shown, the night stays dark", "Shown, with daylight it lights up the night"]
    }
    QQC2.CheckBox {
        id: lapse
        Kirigami.FormData.label: "Time-lapse:"
        text: "Let the stars move"
    }
    QQC2.ComboBox {
        readonly property var spans: [10000, 50000, 100000]
        visible: lapse.checked
        Kirigami.FormData.label: "From and to:"
        model: ["10,000 years ago and ahead", "50,000 years ago and ahead", "100,000 years ago and ahead"]
        currentIndex: Math.max(0, spans.indexOf(root.cfg_LapseSpan))
        onActivated: index => root.cfg_LapseSpan = spans[index]
    }
    QQC2.ComboBox {
        readonly property var runs: [1, 4, 24]
        visible: lapse.checked
        Kirigami.FormData.label: "One run takes:"
        model: ["1 hour", "4 hours", "24 hours"]
        currentIndex: Math.max(0, runs.indexOf(root.cfg_LapseHours))
        onActivated: index => root.cfg_LapseHours = runs[index]
    }
    QQC2.CheckBox { id: showYear; visible: lapse.checked; text: "Show the year" }
    QQC2.CheckBox {
        id: lines
        visible: !root.map
        Kirigami.FormData.label: "Constellations:"
        text: "Lines of the figures known on Earth"
    }
    QQC2.CheckBox { id: lineNames; visible: !root.map; enabled: lines.checked; text: "With names" }
    QQC2.CheckBox {
        id: markSun
        Kirigami.FormData.label: "Marker:"
        text: "Show where our Sun is"
        enabled: !root.map || !plain.checked
    }
    QQC2.Label {
        visible: !root.map
        Kirigami.FormData.label: "Our Sun is:"
        text: !root.sun ? "this is its own sky" + (direction.currentIndex === Sky.AT_SUN ? ", so the view is south" : "")
            : direction.currentIndex === Sky.AT_SUN ? "in the centre, the sky turns around it" : root.whereIs(root.sun)
    }
    QQC2.Label {
        visible: !root.map && hostStar.currentIndex > 0
        Kirigami.FormData.label: "Host star is:"
        text: root.host ? root.whereIs(root.pair?.host ?? Sky.sunlight(root.shown)) : ""
    }
    QQC2.Label {
        visible: !root.map && hostStar.currentIndex > 0 && root.pair !== null
        Kirigami.FormData.label: "Second star is:"
        text: root.pair ? root.whereIs(root.pair.second) : ""
    }
    QQC2.CheckBox {
        id: plain
        visible: root.map
        Kirigami.FormData.label: "Aids:"
        text: "Plain map, stars only"
    }
    QQC2.CheckBox { id: rings; visible: root.map; enabled: !plain.checked; text: "Distance rings" }
    QQC2.CheckBox { id: grid; visible: root.map; enabled: !plain.checked; text: "Grid in the galactic plane" }
    QQC2.CheckBox { id: stems; visible: root.map; enabled: !plain.checked; text: "Stems from bright stars to the plane" }
    QQC2.CheckBox { id: labels; visible: root.map; enabled: !plain.checked; text: "Names" }
}
