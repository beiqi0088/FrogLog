import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: page
    property QtObject theme
    signal reviewDeck(string deckId)

    Rectangle {
        anchors.fill: parent
        color: page.theme.page

        Column {
            anchors.fill: parent
            topPadding: 18
            spacing: 12

            RowLayout {
                width: parent.width - 40
                x: 20
                height: 44
                Text {
                    text: "‹"
                    color: page.theme.ink
                    font.pixelSize: 30
                    TapHandler { onTapped: StackView.view.pop() }
                }
                Text {
                    text: "记忆库"
                    color: page.theme.ink
                    font.family: page.theme.font
                    font.pixelSize: 24
                    font.bold: true
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: backend.totalCards + " 张"
                    color: page.theme.ink2
                    font.family: page.theme.font
                    font.pixelSize: 13
                }
            }

            ScrollView {
                width: parent.width
                height: parent.height - 80
                contentWidth: availableWidth
                clip: true
                ScrollBar.vertical.policy: ScrollBar.AlwaysOff
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                Component.onCompleted: contentItem.boundsBehavior = Flickable.StopAtBounds

                Column {
                    width: parent.width
                    spacing: 10
                    topPadding: 4
                    bottomPadding: 24

                    Repeater {
                        model: backend.decks
                        delegate: Rectangle {
                            width: page.width - 40
                            x: 20
                            height: 82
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
                                    width: 44; height: 44; radius: 14
                                    color: page.theme.brandSoft
                                    Text {
                                        anchors.centerIn: parent
                                        text: "▤"
                                        color: page.theme.brand
                                        font.pixelSize: 20
                                    }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 3
                                    Text {
                                        text: modelData.name
                                        color: page.theme.ink
                                        font.family: page.theme.font
                                        font.pixelSize: 16
                                        font.bold: true
                                        elide: Text.ElideRight
                                        Layout.fillWidth: true
                                    }
                                    Text {
                                        text: modelData.total + " 张卡片 · " + modelData.due + " 张待复习"
                                        color: page.theme.ink2
                                        font.family: page.theme.font
                                        font.pixelSize: 12
                                    }
                                }
                                Rectangle {
                                    width: 42; height: 28; radius: 14
                                    color: modelData.due > 0 ? page.theme.brandSoft : page.theme.panel
                                    Text {
                                        anchors.centerIn: parent
                                        text: modelData.due
                                        color: page.theme.brand
                                        font.family: page.theme.font
                                        font.pixelSize: 13
                                        font.bold: true
                                    }
                                }
                            }
                            TapHandler { onTapped: page.reviewDeck(modelData.id) }
                        }
                    }
                }
            }
        }
    }
}
