// === CONTEXT ===
// Purpose:     Plasma entry point; shows the night sky or the star map with the settings. Used by desktop and
//              lock screen.
// Constraints: Plasma 6 requires WallpaperItem as root item (the lock screen rejects anything else).
// Related:     config/main.xml defines the keys, ui/config.qml edits them.
// === END CONTEXT ===
import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: root
    readonly property bool aids: !root.configuration.Plain
    Loader {        // only the chosen view exists
        anchors.fill: parent
        sourceComponent: root.configuration.View === 1 ? map : sky
    }
    Component {
        id: sky
        StarView {
            system: root.configuration.System
            tourMinutes: root.configuration.TourMinutes
            showName: root.configuration.ShowName
            direction: root.configuration.Direction
            azimuth: root.configuration.Azimuth
            viewHeight: root.configuration.ViewHeight
            timeMode: root.configuration.TimeMode
            shiftDays: root.configuration.ShiftDays
            shiftHours: root.configuration.ShiftHours
            stillAt: root.configuration.StillAt
            latitude: root.configuration.Latitude
            longitude: root.configuration.Longitude
            hostStar: root.configuration.HostStar
            secondStar: root.configuration.SecondStar
            lapse: root.configuration.Lapse
            lapseHours: root.configuration.LapseHours
            lapseSpan: root.configuration.LapseSpan
            showYear: root.configuration.ShowYear
            constellations: root.configuration.Constellations
            constellationNames: root.configuration.ConstellationNames
            markSun: root.configuration.MarkSun
        }
    }
    Component {
        id: map
        VolumeMap {
            lightYears: root.configuration.MapRadius
            zoom: root.configuration.Zoom
            turnsPerDay: root.configuration.TurnsPerDay
            grid: root.aids && root.configuration.Grid
            rings: root.aids && root.configuration.Rings
            stems: root.aids && root.configuration.Stems
            labels: root.aids && root.configuration.Labels
            markSun: root.aids && root.configuration.MarkSun
            lapse: root.configuration.Lapse
            lapseHours: root.configuration.LapseHours
            lapseSpan: root.configuration.LapseSpan
            showYear: root.configuration.ShowYear
        }
    }
}
