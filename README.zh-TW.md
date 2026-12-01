# NTR Lesson 專用修改器 (v1.0.1)

[简体中文](README.md) | **繁體中文 (AI翻譯)** | [English (AI Translated)](README.en.md) | [日本語 (AI翻訳)](README.ja.md) | [한국어 (AI 번역)](README.ko.md) | [Русский (ИИ-перевод)](README.ru.md) | [Deutsch (KI-übersetzt)](README.de.md) | [Español (Traducido por IA)](README.es.md)

> **製作與翻譯聲明**：本修改器（含核心程式碼與介面邏輯）完全由 **AI 製作**；專案中的**繁體中文、英文、日文、韓文、俄文、德文與西班牙文介面及文件皆為 AI 翻譯**。

輕量級、純外部執行的 **NTR_Lesson** 遊戲修改器（Windows 64 位元），**不修改任何遊戲原檔案**。以 Python 標準函式庫（`tkinter` + `ctypes`）與純記憶體 Mono 注入實作，開箱即用，無須安裝第三方 Python 套件。

## 功能特色

- **8 國語言即時切換**：支援 **简体中文 / 繁體中文 / English / 日本語 / 한국어 / Русский / Deutsch / Español**（繁體中文等翻譯版本皆為 AI 翻譯）。
- **存檔修改（金錢 + 體力）**
  - 自動讀取 `AppData\LocalLow\DefaultCompany\NTR_Lesson` 下的 Easy Save 3 存檔（`SaveFile*.es3`），支援手動更換或開啟存檔目錄。
  - 同步修改 `key_currentGold` 與背包貨幣資料 `CurrencyOwnerSaveData`，避免讀檔後金錢不同步。
  - 同時提高 `key_currentStamina` 與 `key_maxStamina`，達成無限/超高體力效果。
  - 每次修改前自動於 `backups/` 目錄建立時間戳 `.bak` 備份，並支援一鍵還原。
- **即時記憶體修改與鎖定（金錢 / 無限體力）**
  - 使用原生 Windows API（`VirtualQueryEx` / `ReadProcessMemory` / `WriteProcessMemory`）非同步掃描 32 位元整數，介面不卡頓。
  - 候選位址 ≤ 20 個時即時顯示目前記憶體數值。
  - 支援定時鎖定數值（例如鎖定體力，消耗不減）。
- **小遊戲跳過（僅清理小混混可用）& 防卡死**
  - 透過 `mono-2.0-bdwgc.dll` 純記憶體注入 `MinigameHelper.dll`，並在 Unity 主執行緒（`Application.onBeforeRender`）安全執行一次：
    - **跳過小遊戲並直接勝利（僅清理小混混可用）**：目前僅支援「清理小混混」戰鬥小遊戲（`DLC-FightingMiniGame`），自動將敵方血量歸零、玩家血量與分數變數設為滿值並跳轉至勝利結算分支；其他小遊戲暫不支援跳過。
    - **防卡死 / 解除卡住**：強制恢復 `Time.timeScale = 1`、解鎖滑鼠游標並向活動中的 PlayMaker 狀態機發送 `FINISHED` / `next` 事件。
  - 內建執行日誌預覽（`minigame_debug.log`）。

## 環境需求

- Windows 10 / 11（64 位元）
- 成品版 EXE **免安裝 Python**；若從原始碼執行則需 Python 3.8+

## 快速使用

### 方式一：下載免 Python 獨立版（推薦一般玩家）
1. 前往右側 **[Releases](../../releases)** 頁面下載最新的 `NTR_Lesson_Trainer_<版本號>_win64.zip`（由 GitHub Actions 從公開原始碼自動建置，採用 `--onedir` 目錄打包以降低防毒軟體誤報，附帶 `SHA256SUMS.txt` 校驗檔）。
2. **完整解壓**整個壓縮包（需保留同目錄的 `_internal` 資料夾），直接雙擊 `NTR_Lesson_Trainer.exe` 即可執行。
3. **Windows SmartScreen 提示說明**：因未購買商業程式碼簽章憑證，首次執行可能出現「Windows 已保護您的電腦 / 未知的發行者」，點擊 **「詳細資訊」→「仍要執行」** 即可（或改用下方方式二直接以 Python 執行原始碼）。

### 方式二：從原始碼執行（需 Python 3.8+）
1. 下載原始碼並雙擊 `启动修改器.bat`（或執行 `python trainer_gui.py`）。

## 免責聲明與使用須知

1. **僅供學習研究**：本軟體（含原始碼與編譯產物）**僅供個人學習、技術研究與程式交流使用**，嚴禁用於任何商業倒賣、牟利或違法違規用途。
2. **不含版權資源**：本工具僅用於示範本機單機存檔結構與進程記憶體機制，**不修改任何遊戲原始安裝檔案**，亦不包含任何遊戲本體或受版權保護的資源。
3. **合規與刪除**：請於遵守當地法律規範的前提下使用，**建議於下載並研究後的 24 小時內刪除**；若喜歡該遊戲，請支持正版。
4. **AI 聲明與風險自擔**：本修改器由 AI 製作，多國語言介面與文件皆為 AI 翻譯。本軟體依「現況」（AS-IS）提供，作者不對任何存檔損壞或直接/間接損失負責，使用前請務必自行備份存檔。
