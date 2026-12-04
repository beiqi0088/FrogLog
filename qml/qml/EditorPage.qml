import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: page
    property QtObject theme
    signal back()

    Rectangle {
        anchors.fill: parent
        color: page.theme.page

        Column {
            anchors.fill: parent
            spacing: 0

            RowLayout {
                width: parent.width - 32
                x: 16
                height: 54
                Text {
                    text: "‹"
                    color: page.theme.ink
                    font.pixelSize: 30
                    TapHandler { onTapped: page.back() }
                }
                Item { width: 6; height: 1 }
                Text {
                    text: "QML 编辑器测试"
                    color: page.theme.ink
                    font.family: page.theme.font
                    font.pixelSize: 17
                    font.bold: true
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: "选中文字后点挖空"
                    color: page.theme.ink2
                    font.family: page.theme.font
                    font.pixelSize: 12
                }
            }

            ScrollView {
                width: parent.width
                height: page.height - 54 - 64
                contentWidth: availableWidth
                clip: true
                ScrollBar.vertical.policy: ScrollBar.AlwaysOff
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                Component.onCompleted: contentItem.boundsBehavior = Flickable.StopAtBounds

                TextArea {
                    id: editor
                    width: page.width - 36
                    x: 18
                    topPadding: 18
                    bottomPadding: 18
                    leftPadding: 18
                    rightPadding: 18
                    wrapMode: TextArea.Wrap
                    selectByMouse: true
                    font.family: page.theme.font
                    font.pixelSize: 17
                    color: page.theme.ink
                    text: "为什么说在人性善与恶之间做绝对的划分，反而掉进了二元对立思维的误区？\n\n关于人性本善还是本恶，几千年来都没有一个明确的答案。如果非要绝对地讨论出是非对错，反而掉进了二元对立思维的误区；这个世界上有太多东西不能单纯以是非善恶来评判。\n\n选中一句话，点下面的「挖空」。"
                    background: Rectangle {
                        radius: 16
                        color: page.theme.panel
                        border.color: page.theme.line
                        border.width: 1
                    }
                    onCursorPositionChanged: status.text = "光标 " + (cursorPosition + 1)
                }
            }

            Rectangle {
                width: parent.width
                height: 64
                color: page.theme.panel
                border.color: page.theme.line
                border.width: 1

                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 8
                    spacing: 8

                    Text {
                        id: status
                        Layout.fillWidth: true
                        text: "先长按选中一段文字"
                        color: page.theme.ink2
                        font.family: page.theme.font
                        font.pixelSize: 12
                        elide: Text.ElideRight
                    }

                    Rectangle {
                        width: 92
                        height: 42
                        radius: 12
                        color: page.theme.brand
                        Text {
                            anchors.centerIn: parent
                            text: "挖空"
                            color: "#FFFFFF"
                            font.family: page.theme.font
                            font.pixelSize: 14
                            font.bold: true
                        }
                        TapHandler {
                            onTapped: {
                                var a = editor.selectionStart
                                var b = editor.selectionEnd
                                if (a === b) {
                                    status.text = "先选中一段文字"
                                    return
                                }
                                var picked = editor.text.substring(a, b)
                                editor.remove(a, b)
                                editor.insert(a, "[[" + picked + "]]")
                                editor.select(a, a + picked.length + 4)
                                status.text = "已挖空：" + picked
                            }
                        }
                    }

                    Rectangle {
                        width: 72
                        height: 42
                        radius: 12
                        color: page.theme.brandSoft
                        Text {
                            anchors.centerIn: parent
                            text: "取消选中"
                            color: page.theme.brand2
                            font.family: page.theme.font
                            font.pixelSize: 12
                            font.bold: true
                        }
                        TapHandler { onTapped: editor.deselect() }
                    }
                }
            }
        }
    }
}
