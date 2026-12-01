# NTR Lesson Trainer (v1.0.1)

[简体中文](README.md) | [繁體中文 (AI翻譯)](README.zh-TW.md) | **English (AI Translated)** | [日本語 (AI翻訳)](README.ja.md) | [한국어 (AI 번역)](README.ko.md) | [Русский (ИИ-перевод)](README.ru.md) | [Deutsch (KI-übersetzt)](README.de.md) | [Español (Traducido por IA)](README.es.md)

> **AI Authorship & Translation Notice**: This trainer (including its source code and UI) was **created by AI**. All **Traditional Chinese, English, Japanese, Korean, Russian, German, and Spanish UI strings and documentation are AI-translated**.

A lightweight, external trainer for **NTR_Lesson** (Windows 64-bit) that **does not modify any original game files**. Built purely with the Python standard library (`tkinter` + `ctypes`) and in-memory Mono injection—zero third-party Python dependencies required.

## Features

- **8-Language Live UI**: Switch instantly between **简体中文 / 繁體中文 / English / 日本語 / 한국어 / Русский / Deutsch / Español** (all non-Simplified-Chinese translations are AI-translated).
- **Save Editor (Money + Stamina)**
  - Automatically discovers Easy Save 3 files (`SaveFile*.es3`) under `AppData\LocalLow\DefaultCompany\NTR_Lesson`, with options to browse or open the folder.
  - Updates both `key_currentGold` and `CurrencyOwnerSaveData` inside `key_dialogueInventoryData` so in-game money stays consistent.
  - Raises both `key_currentStamina` and `key_maxStamina` simultaneously for effectively infinite stamina.
  - Automatically creates timestamped `.bak` backups in `backups/` before every edit, with one-click backup restore.
- **Live Memory Scanner & Locker (Money / Infinite Stamina)**
  - Asynchronous 32-bit integer memory scanning via native Windows API (`VirtualQueryEx` / `ReadProcessMemory` / `WriteProcessMemory`) without freezing the UI.
  - Displays live memory values when candidate addresses are narrowed down to ≤ 20.
  - Supports periodic value locking (e.g., lock stamina so it never decreases).
- **Minigame Skip (Thug Cleanup Only) & Anti-Freeze**
  - Injects `MinigameHelper.dll` purely in memory via `mono-2.0-bdwgc.dll` and executes safely once on Unity's main thread (`Application.onBeforeRender`):
    - **Skip Minigame & Instant Win (Thug Cleanup Only)**: Currently **only works for the Delinquent/Thug Cleanup combat minigame (`DLC-FightingMiniGame`)**. Automatically zeroes enemy HP, maximizes player HP/score variables, and transitions to the victory state. Other minigames are not supported for skipping.
    - **Anti-Freeze / Unstick**: Restores `Time.timeScale = 1`, unlocks the cursor, and sends `FINISHED` / `next` events to active PlayMaker FSMs.
  - Built-in execution log viewer (`minigame_debug.log`).

## Requirements

- Windows 10 / 11 (64-bit)
- Standalone EXE requires **no Python**; running from source requires Python 3.8+ (stdlib only)

## Quick Start

### Option 1: Download Standalone Build (Recommended, No Python Required)
1. Go to **[Releases](../../releases)** and download the latest `NTR_Lesson_Trainer_<version>_win64.zip` (automatically built from public source via GitHub Actions using PyInstaller `--onedir` to reduce AV false positives, with `SHA256SUMS.txt`).
2. **Extract the entire zip folder** (keep `_internal` next to `NTR_Lesson_Trainer.exe`) and double-click `NTR_Lesson_Trainer.exe`—**no Python installation needed**.
3. **Windows SmartScreen Notice**: Because this open-source tool is not signed with a paid commercial certificate, Windows may show *"Windows protected your PC / Unknown publisher"* on first launch. Click **More info** -> **Run anyway** (or right-click Properties -> **Unblock**), or run directly from source using Option 2.

### Option 2: Run from Source (Python 3.8+)
1. Download the repository and double-click `启动修改器.bat` (or run `python trainer_gui.py`).

## Building from Source & Tests

- Rebuild C# plugin: `build_dll.bat "D:\Games\NTR_Lesson\NTR_Lesson_Data\Managed"` (or `build_dll.bat` if placed in the game root directory).
- Build standalone EXE: install `pyinstaller` and run `build_exe.bat`.
- Run unit tests: `python -m unittest discover -s tests -v`.

## Disclaimer & Terms of Use

1. **Educational Use Only**: This software (including all source code and compiled binaries) is provided **strictly for personal learning, technical research, and educational exchange**. Commercial redistribution, resale, or any unlawful use is strictly prohibited.
2. **No Copyrighted Assets**: This tool demonstrates local single-player save parsing and Windows process memory techniques. It **never modifies any original game files** and contains no game binaries or copyrighted assets.
3. **Compliance & Removal**: Use only in compliance with local laws and applicable agreements, and **delete within 24 hours after downloading and studying**. Please support the official release if you enjoy the game.
4. **AI Notice & No Warranty**: This trainer was created by AI, and the non-Simplified-Chinese UI and documentation are AI-translated. Provided "AS-IS" without warranty of any kind; the author assumes no liability for save corruption, crashes, or any direct or indirect damages. Please back up your saves before use.
