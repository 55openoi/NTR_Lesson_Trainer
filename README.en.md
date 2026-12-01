# NTR Lesson Trainer

[简体中文](README.md) | **English (AI Translated)** | [日本語 (AI翻訳)](README.ja.md)

> **AI Authorship & Translation Notice**: This trainer (including its source code and UI) was **created by AI**. All **English and Japanese UI strings and documentation are AI-translated**.

A lightweight, external trainer for **NTR_Lesson** (Windows 64-bit) that **does not modify any original game files**. Built purely with the Python standard library (`tkinter` + `ctypes`) and in-memory Mono injection—zero third-party Python dependencies required.

## Features

- **Multi-Language UI**: Live switching between **简体中文 / English (AI Translated) / 日本語 (AI翻訳)**.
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
  - Built-in execution log viewer (`minigame_debug.log`) for quick diagnostics.

## Requirements

- Windows 10 / 11 (64-bit)
- Python 3.8+ (uses built-in `tkinter` and `ctypes`, no `pip install` needed)

## Quick Start

### Option 1: Download Standalone EXE (Recommended, No Python Required)
1. Go to the **[Releases](../../releases)** page and download the latest `NTR_Lesson_Trainer_v1.0.0_win64.zip` (or `NTR_Lesson_Trainer.exe`).
2. Extract and double-click `NTR_Lesson_Trainer.exe`—**no Python installation needed** (`MinigameHelper.dll` is included or auto-extracted alongside the EXE when needed).

### Option 2: Run from Source (Python 3.8+)
1. Download the repository and double-click `启动修改器.bat` (or run `python trainer_gui.py`).

### Usage Notes
1. Use the language dropdown in the top-right corner to switch between **简体中文 / English / 日本語**.
2. **Save Editor**: Save in-game and return to the title screen (or exit the game), modify money/stamina, then reload the save.
3. **Live Memory / Minigame**: Launch `NTR_Lesson.exe` first, then scan or trigger actions from the corresponding tab. Run as Administrator if Windows denies process access.

## Building `MinigameHelper.dll` from Source

A prebuilt `MinigameHelper.dll` is included. To rebuild from `MinigamePerfect.cs` using Windows .NET Framework 4.x `csc.exe`:

- If the trainer folder is inside the game root directory (alongside `NTR_Lesson_Data`):
  ```bat
  build_dll.bat
  ```
- Otherwise, pass the path to the game's `Managed` folder:
  ```bat
  build_dll.bat "D:\Games\NTR_Lesson\NTR_Lesson_Data\Managed"
  ```

## Project Structure

```text
NTR_Lesson_Trainer/
├── 启动修改器.bat        # Windows launcher script
├── trainer_gui.py       # Multilingual tkinter GUI application
├── i18n.py              # Chinese / English / Japanese translations
├── save_editor.py       # ES3 save parser, editor, and backup/restore
├── memory_trainer.py    # Windows process memory scanner and writer
├── mono_injector.py     # x64 in-memory Mono runtime injector
├── MinigamePerfect.cs   # C# plugin for Thug Cleanup skip & anti-freeze
├── MinigameHelper.dll   # Compiled managed plugin
├── build_dll.bat        # Build script for MinigameHelper.dll
├── requirements.txt     # Runtime requirements (zero external deps)
├── README.md            # Chinese README
├── README.en.md         # English README (AI Translated)
├── README.ja.md         # Japanese README (AI Translated)
└── tests/               # Unit tests
```

## Running Tests

```bat
python -m unittest discover -s tests -v
```

## Disclaimer & Terms of Use

1. **Educational Use Only**: This software (including all source code and compiled binaries) is provided **strictly for personal learning, technical research, and educational exchange**. Commercial redistribution, resale, or any unlawful use is strictly prohibited.
2. **No Copyrighted Assets**: This tool demonstrates local single-player save parsing and Windows process memory techniques. It **never modifies any original game files** and contains no game binaries or copyrighted assets.
3. **Compliance & Removal**: Use only in compliance with local laws and applicable agreements, and **delete within 24 hours after downloading and studying**. Please support the official release if you enjoy the game.
4. **AI Notice & No Warranty**: This trainer was created by AI, and the English/Japanese UI and documentation are AI-translated. Provided "AS-IS" without warranty of any kind; the author assumes no liability for save corruption, crashes, or any direct or indirect damages. Please back up your saves before use.
