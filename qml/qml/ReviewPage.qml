import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: page
    property QtObject theme
    property var card: backend.current
    signal back()

    function selected(idx) {
        return page.card && page.card.selected && page.card.selected.indexOf(idx) >= 0
    }
    function correct(idx) {
        return page.card && page.card.answer && page.card.answer.indexOf(idx) >= 0
    }

    Rectangle {
        anchors.fill: parent
        color: page.theme.page

        Column {
            anchors.fill: parent
            spacing: 0

            Rectangle {
                width: parent.width
                height: 54
                color: page.theme.page
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 14
                    anchors.rightMargin: 18
                    spacing: 8
                    Text {
                        text: "‹"
                        color: page.theme.ink
                        font.pixelSize: 30
                        TapHandler { onTapped: page.back() }
                    }
                    ColumnLayout {
                        spacing: 0
                        Text {
                            text: backend.deckName
                            color: page.theme.ink
                            font.family: page.theme.font
                            font.pixelSize: 15
                            font.bold: true
                        }
                        Text {
                            text: backend.progressText
                            color: page.theme.ink2
                            font.family: page.theme.font
                            font.pixelSize: 12
                        }
                    }
                    Item { Layout.fillWidth: true }
                    Text {
                        text: "⏱"
                        color: page.theme.ink3
                        font.pixelSize: 18
                    }
                }
            }

            ScrollView {
                width: parent.width
                height: page.height - 54 - 104
                contentWidth: availableWidth
                clip: true
                ScrollBar.vertical.policy: ScrollBar.AlwaysOff
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                Component.onCompleted: contentItem.boundsBehavior = Flickable.StopAtBounds

                Column {
                    width: parent.width
                    spacing: 14
                    topPadding: 12
                    bottomPadding: 24

                    Rectangle {
                        width: page.width - 36
                        x: 18
                        height: bodyColumn.height + 44
                        radius: 20
                        color: page.theme.panel
                        border.color: page.theme.line
                        border.width: 1

                        Column {
                            id: bodyColumn
                            x: 20
                            y: 22
                            width: parent.width - 40
                            spacing: 14

                            Text {
                                width: parent.width
                                text: page.card ? page.card.front : ""
                                color: page.theme.ink
                                font.family: page.theme.font
                                font.pixelSize: 20
                                lineHeight: 1.35
                                wrapMode: Text.Wrap
                            }

                            Rectangle {
                                width: parent.width
                                height: 1
                                color: page.theme.line
                                visible: page.card && (page.card.type === "qa" && page.card.revealed)
                            }

                            Text {
                                width: parent.width
                                visible: page.card && page.card.type === "qa" && page.card.revealed
                                text: page.card ? page.card.back : ""
                                color: page.theme.ink
                                font.family: page.theme.font
                                font.pixelSize: 17
                                lineHeight: 1.45
                                wrapMode: Text.Wrap
                            }

                            Repeater {
                                model: page.card ? page.card.options : []
                                delegate: Rectangle {
                                    width: parent.width
                                    height: optionText.height + 24
                                    radius: 12
                                    color: {
                                        if (!page.card) return page.theme.panel
                                        if (page.card.submitted && page.correct(index))
                                            return "#DDF1E3"
                                        if (page.card.submitted && page.selected(index))
                                            return "#F7DDE4"
                                        if (page.selected(index)) return page.theme.brandSoft
                                        return page.theme.page
                                    }
                                    border.color: page.selected(index) ? page.theme.brand : page.theme.line
                                    border.width: page.selected(index) ? 2 : 1

                                    Text {
                                        id: optionText
                                        x: 14
                                        y: 12
                                        width: parent.width - 28
                                        text: (index + 1) + ". " + modelData
                                        color: page.theme.ink
                                        font.family: page.theme.font
                                        font.pixelSize: 15
                                        wrapMode: Text.Wrap
                                    }
                                    TapHandler {
                                        onTapped: {
                                            if (page.card && !page.card.submitted)
                                                backend.pick(index)
                                        }
                                    }
                                }
                            }

                            Text {
                                width: parent.width
                                visible: page.card && page.card.submitted && page.card.analysis !== ""
                                text: page.card ? page.card.analysis : ""
                                color: page.theme.ink2
                                font.family: page.theme.font
                                font.pixelSize: 13
                                lineHeight: 1.4
                                wrapMode: Text.Wrap
                            }
                        }
                    }
                }
            }

            Rectangle {
                width: parent.width
                height: 104
                color: page.theme.panel
                border.color: page.theme.line
                border.width: 1

                Item {
                    anchors.fill: parent
                    anchors.margins: 12

                    Column {
                        anchors.centerIn: parent
                        spacing: 10
                        visible: backend.finished
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: "本轮完成 🎉"
                            color: page.theme.ink
                            font.family: page.theme.font
                            font.pixelSize: 18
                            font.bold: true
                        }
                        Rectangle {
                            width: 112; height: 42; radius: 12
                            color: page.theme.brand
                            Text {
                                anchors.centerIn: parent
                                text: "再来一轮"
                                color: "#FFFFFF"
                                font.family: page.theme.font
                                font.pixelSize: 14
                                font.bold: true
                            }
                            TapHandler { onTapped: backend.restart() }
                        }
                    }

                    Rectangle {
                        anchors.centerIn: parent
                        visible: page.card && !backend.canRate && !backend.finished
                        width: 168; height: 46; radius: 14
                        color: page.theme.brand
                        Text {
                            anchors.centerIn: parent
                            text: page.card && page.card.type === "multi" ? "提交答案" : "显示答案"
                            color: "#FFFFFF"
                            font.family: page.theme.font
                            font.pixelSize: 15
                            font.bold: true
                        }
                        TapHandler {
                            onTapped: {
                                if (!page.card) return
                                if (page.card.type === "multi") backend.submit()
                                else backend.reveal()
                            }
                        }
                    }

                    RowLayout {
                        anchors.fill: parent
                        spacing: 6
                        visible: backend.canRate && !backend.finished
                        Repeater {
                            model: [
                                { label: "重来", color: "#C96B5A" },
                                { label: "困难", color: "#C79A4B" },
                                { label: "记住", color: "#4E9B84" },
                                { label: "轻松", color: "#2F7F9E" }
                            ]
                            delegate: Rectangle {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                radius: 12
                                color: modelData.color
                                Text {
                                    anchors.centerIn: parent
                                    text: modelData.label
                                    color: "#FFFFFF"
                                    font.family: page.theme.font
                                    font.pixelSize: 14
                                    font.bold: true
                                }
                                TapHandler { onTapped: backend.rate(index) }
                            }
                        }
                    }
                }
            }
        }
    }
}
