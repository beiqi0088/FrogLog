import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: root
    width: 430
    height: 880
    visible: true
    title: "FrogLog · 蛙记"
    color: theme.page

    property QtObject theme: QtObject {
        readonly property color page: "#EAF4F2"
        readonly property color panel: "#F7FCFA"
        readonly property color brand: "#0F7C86"
        readonly property color brand2: "#0A5F67"
        readonly property color brandSoft: "#D2E9E8"
        readonly property color ink: "#203534"
        readonly property color ink2: "#617F7D"
        readonly property color ink3: "#9AB3B0"
        readonly property color line: "#CBDDD9"
        readonly property color deep: "#0F7C86"
        readonly property string font: "Noto Sans CJK SC"
    }

    function openReview(deckId) {
        backend.start(deckId)
        stack.push(reviewComponent)
    }

    header: Rectangle {
        height: 74
        color: root.theme.brand
        visible: stack.depth === 1

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 22
            anchors.rightMargin: 22
            spacing: 12
            ColumnLayout {
                spacing: 0
                Text {
                    text: "蛙记"
                    color: "#FFFFFF"
                    font.family: root.theme.font
                    font.pixelSize: 26
                    font.bold: true
                }
                Text {
                    text: "FrogLog"
                    color: "#D2E9E8"
                    font.family: root.theme.font
                    font.pixelSize: 12
                }
            }
            Item { Layout.fillWidth: true }
            Rectangle {
                width: 42; height: 42; radius: 21
                color: "#FFFFFF22"
                Text {
                    anchors.centerIn: parent
                    text: "🐸"
                    font.pixelSize: 22
                }
            }
        }
    }

    footer: Rectangle {
        height: 64
        color: root.theme.panel
        visible: stack.depth === 1
        border.color: root.theme.line
        border.width: 1

        RowLayout {
            anchors.fill: parent
            spacing: 0
            Repeater {
                model: [
                    { label: "首页", icon: "⌂" },
                    { label: "记忆库", icon: "▤" }
                ]
                delegate: Item {
                    Layout.fillWidth: true
                    height: parent.height
                    TapHandler {
                        onTapped: {
                            if (index === 0) stack.pop(null)
                            else {
                                while (stack.depth > 1) stack.pop(null)
                                stack.push(libraryComponent)
                            }
                        }
                    }
                    ColumnLayout {
                        anchors.centerIn: parent
                        spacing: 2
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: modelData.icon
                            color: root.theme.brand
                            font.pixelSize: 21
                        }
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: modelData.label
                            color: root.theme.ink2
                            font.family: root.theme.font
                            font.pixelSize: 12
                        }
                    }
                }
            }
        }
    }

    StackView {
        id: stack
        anchors.fill: parent
        initialItem: homeComponent
    }

    Component {
        id: homeComponent
        HomePage {
            theme: root.theme
            onReviewAll: root.openReview("__all__")
            onReviewDeck: function(deckId) { root.openReview(deckId) }
            onOpenLibrary: {
                while (stack.depth > 1) stack.pop(null)
                stack.push(libraryComponent)
            }
            onOpenEditor: stack.push(editorComponent)
        }
    }

    Component {
        id: libraryComponent
        LibraryPage {
            theme: root.theme
            onReviewDeck: function(deckId) { root.openReview(deckId) }
        }
    }

    Component {
        id: reviewComponent
        ReviewPage {
            theme: root.theme
            onBack: stack.pop()
        }
    }

    Component {
        id: editorComponent
        EditorPage {
            theme: root.theme
            onBack: stack.pop()
        }
    }
}
