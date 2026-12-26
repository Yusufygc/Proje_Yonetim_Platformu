import QtQuick 2.15
import QtQuick.Controls 2.15

// Dönem başına açılan ve tamamlanan görevler; TrendChart kartının içinde çizilir.
Item {
    id: root

    readonly property var series: analyticsViewModel.flowSeries
    readonly property int maxValue: {
        var m = 1
        for (var i = 0; i < series.length; i++) {
            m = Math.max(m, series[i].created, series[i].completed)
        }
        return m
    }
    readonly property int totalCreated: {
        var total = 0
        for (var i = 0; i < series.length; i++) total += series[i].created
        return total
    }
    readonly property int totalCompleted: {
        var total = 0
        for (var i = 0; i < series.length; i++) total += series[i].completed
        return total
    }
    readonly property int netGain: totalCompleted - totalCreated
    readonly property bool hasData: maxValue > 1 || (series.length > 0 && (series[0].created > 0 || series[0].completed > 0))
    readonly property int labelStep: Math.max(1, Math.ceil(series.length / 8))
    readonly property int plotPad: 10
    property int hoveredIndex: -1

    onSeriesChanged: {
        hoveredIndex = -1
        chart.requestPaint()
    }
    onHoveredIndexChanged: chart.requestPaint()

    Connections {
        target: themeBridge
        function onThemeChanged() { chart.requestPaint() }
    }

    function xAt(index, width) {
        if (series.length <= 1) return width / 2
        return plotPad + index * (width - 2 * plotPad) / (series.length - 1)
    }

    function yAt(value, height) {
        return height - 6 - (value / maxValue) * (height - 12)
    }

    function indexAtX(mx, width) {
        if (series.length === 0) return -1
        if (series.length === 1) return 0
        var ratio = (mx - plotPad) / Math.max(1, width - 2 * plotPad)
        return Math.max(0, Math.min(series.length - 1, Math.round(ratio * (series.length - 1))))
    }

    function tooltipTextFor(idx) {
        if (idx < 0 || idx >= series.length) return ""
        var pt = series[idx]
        var diff = pt.completed - pt.created
        var diffStr = (diff > 0 ? "+" : "") + diff
        return pt.label
            + " · " + i18nBridge.tr("analytics_flow_created", "Açılan") + ": " + pt.created
            + " · " + i18nBridge.tr("analytics_flow_completed", "Tamamlanan") + ": " + pt.completed
            + " · " + i18nBridge.tr("analytics_flow_gain", "Net Fark") + ": " + diffStr
    }

    Text {
        anchors.centerIn: parent
        text: i18nBridge.tr("analytics_no_data", "Bu dönemde kayıt bulunmuyor.")
        font.pixelSize: 13
        color: themeBridge.textMuted
        visible: !root.hasData
    }

    Text {
        x: 0
        y: 0
        text: root.maxValue.toString()
        font.pixelSize: 10
        color: themeBridge.textMuted
        visible: root.hasData
    }

    Text {
        x: 0
        y: chart.height - height
        text: "0"
        font.pixelSize: 10
        color: themeBridge.textMuted
        visible: root.hasData
    }

    Canvas {
        id: chart
        x: 28
        // Sağda son etiketin (56 px, ortalı) sığacağı boşluk kalır.
        width: Math.max(0, parent.width - 56)
        height: Math.max(0, parent.height - 20)
        visible: root.hasData

        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()

        onPaint: {
            var ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            ctx.lineWidth = 1
            ctx.strokeStyle = themeBridge.border
            for (var g = 0; g <= 2; g++) {
                var gy = Math.round(6 + g * (height - 12) / 2) + 0.5
                ctx.beginPath()
                ctx.moveTo(0, gy)
                ctx.lineTo(width, gy)
                ctx.stroke()
            }
            if (root.hoveredIndex >= 0 && root.hoveredIndex < root.series.length) {
                var hx = Math.round(root.xAt(root.hoveredIndex, width)) + 0.5
                ctx.strokeStyle = themeBridge.textMuted
                ctx.lineWidth = 1
                ctx.beginPath()
                ctx.moveTo(hx, 0)
                ctx.lineTo(hx, height)
                ctx.stroke()
            }
            drawLine(ctx, "created", themeBridge.accentStart)
            drawLine(ctx, "completed", themeBridge.success)
        }

        function drawLine(ctx, key, color) {
            var s = root.series
            if (s.length === 0) return
            ctx.strokeStyle = color
            ctx.fillStyle = color
            ctx.lineWidth = 2
            ctx.lineJoin = "round"
            ctx.beginPath()
            for (var i = 0; i < s.length; i++) {
                var x = root.xAt(i, width)
                var y = root.yAt(s[i][key], height)
                if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
            }
            ctx.stroke()
            for (var j = 0; j < s.length; j++) {
                var r = (j === root.hoveredIndex) ? 5 : 3
                ctx.beginPath()
                ctx.arc(root.xAt(j, width), root.yAt(s[j][key], height), r, 0, 2 * Math.PI)
                ctx.fill()
            }
        }

        MouseArea {
            id: hoverArea
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.NoButton

            onPositionChanged: function(mouse) {
                root.hoveredIndex = root.indexAtX(mouse.x, chart.width)
            }
            onExited: root.hoveredIndex = -1

            ToolTip.visible: hoverArea.containsMouse && root.hoveredIndex >= 0
            ToolTip.delay: 80
            ToolTip.text: root.tooltipTextFor(root.hoveredIndex)
        }
    }

    Repeater {
        model: root.series

        Text {
            x: chart.x + root.xAt(index, chart.width) - width / 2
            y: chart.height + 4
            width: 56
            horizontalAlignment: Text.AlignHCenter
            text: modelData.label
            font.pixelSize: 10
            color: index === root.hoveredIndex ? themeBridge.textPrimary : themeBridge.textSecondary
            font.weight: index === root.hoveredIndex ? Font.DemiBold : Font.Normal
            elide: Text.ElideRight
            visible: root.hasData && (index % root.labelStep === 0 || index === root.hoveredIndex)
        }
    }
}
