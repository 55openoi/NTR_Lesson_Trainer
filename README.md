# NTR Lesson 专用修改器

**简体中文** | [English (AI Translated)](README.en.md) | [日本語 (AI翻訳)](README.ja.md)

> **制作与翻译声明**：本修改器（含核心代码与界面逻辑）完全由 **AI 制作**；项目中的**英文与日文界面及文档均为 AI 翻译**。

轻量级、纯外部运行的 **NTR_Lesson** 游戏修改器（Windows 64 位），**不修改任何游戏原文件**。基于 Python 标准库（`tkinter` + `ctypes`）与纯内存 Mono 注入实现，开箱即用，无需安装第三方 Python 依赖。

## 功能特性

- **多语言界面**：支持 **简体中文 / English (AI 翻译) / 日本語 (AI 翻訳)** 界面实时切换。
- **存档修改（金钱 + 体力）**
  - 自动读取 `AppData\LocalLow\DefaultCompany\NTR_Lesson` 下的 Easy Save 3 存档（`SaveFile*.es3`），支持手动更换或打开存档目录。
  - 同步修改 `key_currentGold` 与背包货币数据 `CurrencyOwnerSaveData`，避免读档后金钱不同步。
  - 同时提高 `key_currentStamina` 与 `key_maxStamina`，实现无限/超高体力效果。
  - 每次修改前自动在 `backups/` 目录生成时间戳 `.bak` 备份，并支持一键从备份还原。
- **实时内存修改 & 锁定（金钱 / 无限体力）**
  - 原生 Windows API（`VirtualQueryEx` / `ReadProcessMemory` / `WriteProcessMemory`）异步扫描 32 位整数，界面不卡顿。
  - 候选地址 ≤ 20 个时实时显示当前内存数值。
  - 支持定时锁定数值（如锁定体力，消耗不减）。
- **小游戏跳过（仅清理小混混可用）& 防卡死**
  - 通过 `mono-2.0-bdwgc.dll` 纯内存注入 `MinigameHelper.dll`，并在 Unity 主线程（`Application.onBeforeRender`）安全执行一次：
    - **跳过当前小游戏并直接胜利（仅清理小混混可用）**：目前仅支持「清理小混混」战斗小游戏（`DLC-FightingMiniGame`），自动将敌方血量归零、玩家血量与相关计数设为满分并推进到胜利结算分支；其他小游戏暂不支持直接跳过。
    - **防卡死 / 解除卡住**：强制恢复 `Time.timeScale = 1`、解锁鼠标指针并向活动 PlayMaker 状态机发送 `FINISHED` / `next` 事件。
  - 内置执行日志预览（`minigame_debug.log`），便于排查特定场景的状态。

## 环境要求

- Windows 10 / 11（64 位）
- Python 3.8+（自带 `tkinter` 与 `ctypes`，无需 `pip install` 额外包）

## 快速使用

### 方式一：直接下载免 Python 成品版（推荐普通玩家）
1. 前往本仓库右侧 **[Releases](../../releases)** 页面，下载最新的 `NTR_Lesson_Trainer_v1.0.0_win64.zip`（或单独下载 `NTR_Lesson_Trainer.exe`）。
2. 解压后将 `NTR_Lesson_Trainer.exe` 放入任意目录（推荐放入游戏根目录），直接双击运行即可，**无需安装 Python**（首次使用小游戏跳过/防卡死功能时会自动在同目录释放 `MinigameHelper.dll`）。

### 方式二：从源码运行（需 Python 3.8+）
1. 下载仓库源码，双击 `启动修改器.bat`（或运行 `python trainer_gui.py`）。

### 操作说明
1. 可在界面右上角自由切换 **简体中文 / English / 日本語**。
2. **存档修改**：建议先在游戏内保存并退回标题画面（或关闭游戏），选中存档修改金钱/体力后再读档。
3. **内存修改 / 小游戏控制**：先启动 `NTR_Lesson.exe`，再在对应标签页扫描或点击按钮。若遇到权限不足提示，请以管理员身份运行。

## 从源码编译 `MinigameHelper.dll`

仓库已附带编译好的 `MinigameHelper.dll`。如需自行修改 `MinigamePerfect.cs` 并重新编译，只需 Windows 自带的 .NET Framework 4.x `csc.exe`：

- 若修改器文件夹位于游戏根目录下（与 `NTR_Lesson_Data` 同级），直接运行：
  ```bat
  build_dll.bat
  ```
- 若位于其他目录，请传入游戏 `Managed` 目录路径：
  ```bat
  build_dll.bat "D:\Games\NTR_Lesson\NTR_Lesson_Data\Managed"
  ```

## 目录结构

```text
NTR_Lesson_Trainer/
├── 启动修改器.bat        # Windows 一键启动脚本
├── trainer_gui.py       # tkinter 多语言图形界面主程序
├── i18n.py              # 简体中文 / English / 日本語 本地化字典
├── save_editor.py       # ES3 存档解析、修改与备份还原模块
├── memory_trainer.py    # Windows 进程内存扫描与写入模块
├── mono_injector.py     # x64 Mono 运行时纯内存注入器
├── MinigamePerfect.cs   # 小游戏跳胜（清理小混混）与防卡死 C# 插件源码
├── MinigameHelper.dll   # 编译后的托管插件
├── build_dll.bat        # C# 插件编译脚本
├── requirements.txt     # 运行环境说明（零第三方依赖）
├── README.md            # 中文说明
├── README.en.md         # English README (AI Translated)
├── README.ja.md         # 日本語 README (AI翻訳)
└── tests/               # 单元测试
```

## 运行测试

```bat
python -m unittest discover -s tests -v
```

## 免责声明与使用须知

1. **仅供学习研究**：本软件（含全部源码及编译产物）**仅供个人学习、技术研究与编程交流使用**，严禁用于任何商业倒卖、牟利或违法违规用途。
2. **不含版权资源**：本工具仅用于演示本地单机存档结构与进程内存机制，**不修改任何游戏原始安装文件**，亦不包含任何游戏本体或受版权保护的资源。
3. **合规与删除**：请在遵守当地法律法规及软件相关协议的前提下使用，**建议于下载并学习研究后的 24 小时内删除**；如您喜欢该游戏，请支持正版。
4. **AI 声明与风险自担**：本修改器由 AI 制作，英文与日文界面及文档均为 AI 翻译。本软件按“现状”（AS-IS）提供，作者不对因使用或误用本工具造成的存档损坏、程序异常或任何直接/间接损失承担责任，使用前请自行备份重要存档。
