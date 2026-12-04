# Qt Quick / QML 迁移原型

这是 FrogLog 从 **PySide6 Widgets** 迁往 **Qt Quick / QML** 的第一阶段原型。
它和现有的 `app/`（Widgets 版）并行存在，不影响当前 APK 构建。

## 已跑通（桌面）

```powershell
cd FrogLog
python qml/main.py
```

- 首页：待复习数量、今日统计、卡包列表
- 记忆库：卡包列表、待复习计数
- 复习：QA 显示答案、单选/多选、评分（重来/困难/记住/轻松）
- 编辑器测试：QML `TextArea` 原生选区 + 「挖空」把选中文字包成 `[[...]]`
- 所有 `ScrollView` 关闭滚动条，并设置 `Flickable.StopAtBounds`，不产生拖出回弹

截图见 `app/shots/95-qml-home.png`、`96-qml-review.png`、
`97-qml-review-answer.png`、`99-qml-editor.png`。

## 还没做

- 卡包分组 / 搜索 / 模板 / 导入导出
- 富文本、图片、真实卡片编辑保存
- 征途 / 洞察 / 设置 / 同步
- 真实 Android 上的键盘与选区回归（需要先解决下面的打包阻塞）

## Android 打包阻塞

当前 `.github/workflows/android.yml` 在交叉编译 PySide6 Android 轮子时只编了：

```text
--module-subset=QtCore,QtGui,QtWidgets,QtTest
```

**没有 QtQml / QtQuick / QtQuickControls2**。工作流里的注释也写明 QtQuick 的
shiboken 解析在 NDK 头文件上会崩。因此：

- 桌面 `python qml/main.py` 可以跑（桌面 PySide6 自带 QtQuick）；
- 用当前轮子打 APK 会在启动时因缺少 `PySide6.QtQml` 失败。

要真正出 QML APK，必须先解决 QtQuick 的 Android 轮子（重建 PySide6 子集，
或改用包含 QtQuick 的官方 Android 轮子），这是工具链级别的工作，不是改 UI 代码。

在此之前建议保留现有 Widgets APK；如果 QML 轮子路线走不通，可改用
WebView（原生滚动/键盘/选区）或 Compose + Chaquopy。
