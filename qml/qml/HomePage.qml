import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: page
    property QtObject theme
    signal reviewAll()
    signal reviewDeck(string deckId)
    signal openLibrary()
    signal openEditor()

    ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth
        clip: true
        ScrollBar.vertical.policy: ScrollBar.AlwaysOff
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        Component.onCompleted: contentItem.boundsBehavior = Flickable.StopAtBounds

        Column {
            width: parent.width
            spacing: 14
            topPadding: 18
            bottomPadding: 24

            Item {
                width: parent.width
                height: 58
                Column {
                    anchors.left: parent.left
                    anchors.leftMargin: 22
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 3
                    Text {
                        text: "今天也把青蛙喂饱吧"
                        color: page.theme.ink
                        font.family: page.theme.font
                        font.pixelSize: 20
                        font.bold: true
                    }
                    Text {
                        text: backend.todayLine
                        color: page.theme.ink2
                        font.family: page.theme.font
                        font.pixelSize: 13
                    }
                }
            }

            Rectangle {
                width: parent.width - 40
                x: 20
                height: 190
                radius: 20
                color: page.theme.brand
                Column {
                    anchors.fill: parent
                    anchors.margins: 20
                    spacing: 4
                    Text {
                        text: "待复习"
                        color: "#D2E9E8"
                        font.family: page.theme.font
                        font.pixelSize: 14
                    }
                    Row {
                        spacing: 8
                        Text {
                            text: backend.dueCount
                            color: "#FFFFFF"
                            font.family: page.theme.font
                            font.pixelSize: 52
                            font.bold: true
                        }
                        Text {
                            text: "张"
                            color: "#D2E9E8"
                            font.family: page.theme.font
                            font.pixelSize: 16
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: 12
                        }
                    }
                    Text {
                        text: backend.totalCards + " 张卡片 · 按自己的节奏来"
                        color: "#D2E9E8"
                        font.family: page.theme.font
                        font.pixelSize: 13
                    }
                    Item { width: 1; height: 6 }
                    Rectangle {
                        width: 132
                        height: 40
                        radius: 12
                        color: "#FFFFFF"
                        Text {
                            anchors.centerIn: parent
                            text: "开始复习"
                            color: page.theme.brand2
                            font.family: page.theme.font
                            font.pixelSize: 15
                            font.bold: true
                        }
                        TapHandler { onTapped: page.reviewAll() }
                    }
                }
            }

            Item {
                width: parent.width
                height: 36
                Text {
                    anchors.left: parent.left
                    anchors.leftMargin: 22
                    anchors.bottom: parent.bottom
                    text: "卡包"
                    color: page.theme.ink
                    font.family: page.theme.font
                    font.pixelSize: 17
                    font.bold: true
                }
                Text {
                    anchors.right: parent.right
                    anchors.rightMargin: 22
                    anchors.bottom: parent.bottom
                    text: "全部 >"
                    color: page.theme.brand
                    font.family: page.theme.font
                    font.pixelSize: 13
                    TapHandler { onTapped: page.openLibrary() }
                }
            }

            Repeater {
                model: backend.decks
                delegate: Rectangle {
                    width: page.width - 40
                    x: 20
                    height: 70
                    radius: 16
                    color: page.theme.panel
                    border.color: page.theme.line
                    border.width: 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 16
                        anchors.rightMargin: 16
                        spacing: 12
                        Rectangle {
                            width: 38; height: 38; radius: 12
                            color: page.theme.brandSoft
                            Text {
                                anchors.centerIn: parent
                                text: modelData.domain === "work" ? "▦" : "✦"
                                color: page.theme.brand
                                font.pixelSize: 18
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Text {
                                text: modelData.name
                                color: page.theme.ink
                                font.family: page.theme.font
                                font.pixelSize: 15
                                font.bold: true
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                            Text {
                                text: modelData.total + " 张 · 待复习 " + modelData.due
                                color: page.theme.ink2
                                font.family: page.theme.font
                                font.pixelSize: 12
                            }
                        }
                        Text {
                            text: "›"
                            color: page.theme.ink3
                            font.pixelSize: 24
                        }
                    }
                    TapHandler { onTapped: page.reviewDeck(modelData.id) }
                }
            }

            Rectangle {
                width: parent.width - 40
                x: 20
                height: 48
                radius: 14
                color: page.theme.brandSoft
                Text {
                    anchors.centerIn: parent
                    text: "QML 编辑器测试 · 选区 / 挖空"
                    color: page.theme.brand2
                    font.family: page.theme.font
                    font.pixelSize: 13
                    font.bold: true
                }
                TapHandler { onTapped: page.openEditor() }
            }
        }
    }
}
