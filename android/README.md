# Compose + Chaquopy 预览版

这是 FrogLog 现在唯一继续推进的 Android 主线（QML 原型已移除，
PySide6 源码仅作为数据/逻辑参考保留，不再作为构建主线）。

- Jetpack Compose / Material 3 原生界面
- Chaquopy 17 + Python 3.13（Android 16 / 16 KB 页支持）
- Python 复用 `core.py` / `fsrs.py`
- 首页统计、卡包列表、QA / 单选 / 多选复习、四档评分
- 数据路径：应用私有目录 `filesDir/FloCardLite/state.json`

## 构建

本地需要 JDK 17 + Android SDK 35 + Python 3.13：

```bash
cd android
gradle assembleDebug
```

CI 走独立工作流 **Android Compose Preview APK**（手动触发），
不会覆盖现有 `Android 16 APK`。

## 为什么先用独立包名

`applicationId = org.kivy.froglog.compose`，可以和现有 Qt APK 同时安装，
方便对比触摸滚动、键盘、选区手感。等 UI 覆盖到可用程度后，再决定：

- 改成同一个包名，让 Python 直接读旧数据；或
- 增加 JSON 导入/导出，做一次性迁移。

## 还没做

- 卡片编辑器、挖空/划选
- 记忆库分组/搜索/模板
- 征途、洞察、设置、同步
- 数据迁移与正式签名

第一版只验证：Compose + Chaquopy 能否稳定启动、读真实 Python 数据、
原生列表滚动和复习按钮是否正常。
