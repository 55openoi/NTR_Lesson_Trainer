# NTR Lesson 専用トレーナー

[简体中文](README.md) | [English (AI Translated)](README.en.md) | **日本語 (AI翻訳)**

> **制作・翻訳に関する注記**：本トレーナー（プログラムおよびUI設計を含む）は **AI によって制作** されました。また、本プロジェクトの**英語および日本語のUI・ドキュメントは AI 翻訳** です。

**NTR_Lesson** 用の軽量・外部実行型トレーナー（Windows 64bit 対応）です。**ゲームの元ファイルは一切変更しません**。Python 標準ライブラリ（`tkinter` + `ctypes`）とインメモリ Mono インジェクションのみで動作し、外部 Python パッケージのインストールは不要です。

## 主な機能

- **多言語 UI**：**简体中文 / English (AI翻訳) / 日本語 (AI翻訳)** をリアルタイムに切り替え可能。
- **セーブデータ編集（所持金 + 体力）**
  - `AppData\LocalLow\DefaultCompany\NTR_Lesson` 配下の Easy Save 3 セーブデータ（`SaveFile*.es3`）を自動検出し、フォルダ変更やエクスプローラー表示にも対応。
  - `key_currentGold` と `key_dialogueInventoryData` 内の `CurrencyOwnerSaveData` を同時に更新し、ロード後の所持金不整合を防止。
  - `key_currentStamina` と `key_maxStamina` を同時に引き上げ、実質的な体力無限を実現。
  - 変更前に `backups/` フォルダへタイムスタンプ付き `.bak` バックアップを自動作成し、ワンクリックで復元可能。
- **リアルタイムメモリ編集＆固定（所持金 / 体力無限）**
  - Windows ネイティブ API（`VirtualQueryEx` / `ReadProcessMemory` / `WriteProcessMemory`）による非同期 32bit 整数スキャンで UI がフリーズしません。
  - 候補アドレスが 20 件以下になると現在のメモリ値をリアルタイム表示。
  - 定期書き込みによる数値固定（体力消費なしなど）に対応。
- **ミニゲームスキップ（チンピラ撃退専用）＆ フリーズ解除**
  - `mono-2.0-bdwgc.dll` 経由で `MinigameHelper.dll` をメモリ上のみに読み込み、Unity メインスレッド（`Application.onBeforeRender`）で安全に 1 回実行します：
    - **スキップして即勝利（チンピラ撃退専用）**：**「チンピラ撃退ミニゲーム」（`DLC-FightingMiniGame`）のみ対応**。敵HPを0、味方HPやスコア系変数を最大値に設定し、勝利処理ステートへ移行します（※他のミニゲームには非対応です）。
    - **フリーズ解除 / 進行復帰**：`Time.timeScale = 1` の強制復帰、カーソルロック解除、および稼働中の PlayMaker FSM への `FINISHED` / `next` イベント送信を行います。
  - 実行ログビューア（`minigame_debug.log`）を内蔵。

## 動作環境

- Windows 10 / 11（64-bit）
- Python 3.8 以上（標準の `tkinter` と `ctypes` のみ使用、追加 `pip install` 不要）

## 使い方

### 方法 1：スタンドアロン EXE 版をダウンロード（推奨・Python 不要）
1. リポジトリ右側の **[Releases](../../releases)** ページから最新の `NTR_Lesson_Trainer_v1.0.0_win64.zip`（または `NTR_Lesson_Trainer.exe`）をダウンロードします。
2. 展開後、`NTR_Lesson_Trainer.exe` をダブルクリックするだけで起動できます（**Python のインストールは不要**です。必要に応じて同フォルダに `MinigameHelper.dll` が自動展開されます）。

### 方法 2：ソースコードから実行（Python 3.8+ 必要）
1. リポジトリをダウンロードし、`启动修改器.bat` をダブルクリック（または `python trainer_gui.py` を実行）します。

### 操作ポイント
1. 右上の言語メニューから **简体中文 / English / 日本語** を切り替えられます。
2. **セーブ編集**：ゲーム内でセーブしてタイトル画面に戻る（またはゲームを終了する）か、変更後にロードして反映させてください。
3. **メモリ編集 / ミニゲーム操作**：先に `NTR_Lesson.exe` を起動してから各タブを操作してください。権限エラーが出る場合は管理者として実行してください。

## `MinigameHelper.dll` のビルド方法

コンパイル済みの `MinigameHelper.dll` は同梱されています。`MinigamePerfect.cs` を編集して再ビルドする場合は、Windows 標準の .NET Framework 4.x `csc.exe` を使用します：

- 本フォルダがゲームルート直下（`NTR_Lesson_Data` と同階層）にある場合：
  ```bat
  build_dll.bat
  ```
- 別の場所にある場合は `Managed` フォルダのパスを指定してください：
  ```bat
  build_dll.bat "D:\Games\NTR_Lesson\NTR_Lesson_Data\Managed"
  ```

## ファイル構成

```text
NTR_Lesson_Trainer/
├── 启动修改器.bat        # Windows 起動バッチファイル
├── trainer_gui.py       # 多言語対応 tkinter GUI メインプログラム
├── i18n.py              # 簡体字中国語 / 英語 / 日本語 翻訳辞書
├── save_editor.py       # ES3 セーブ解析・編集・バックアップ復元
├── memory_trainer.py    # Windows プロセスメモリスキャン・書き込み
├── mono_injector.py     # x64 Mono ランタイム インメモリインジェクター
├── MinigamePerfect.cs   # チンピラ撃退スキップ＆フリーズ解除 C# ソース
├── MinigameHelper.dll   # コンパイル済みマネージドプラグイン
├── build_dll.bat        # DLL ビルドスクリプト
├── requirements.txt     # 動作要件（外部依存なし）
├── README.md            # 中国語 README
├── README.en.md         # 英語 README (AI翻訳)
├── README.ja.md         # 日本語 README (AI翻訳)
└── tests/               # ユニットテスト
```

## テストの実行

```bat
python -m unittest discover -s tests -v
```

## 免責事項および利用規約

1. **学習・研究目的限定**：本ソフトウェア（ソースコードおよびコンパイル済みバイナリを含む）は、**個人の学習・技術研究および交流のみを目的**として公開されています。商用利用、転売、違法行為への使用を固く禁じます。
2. **著作権データの非含有**：本ツールはローカルのシングルプレイ用セーブ構造およびメモリアクセス技術の学習用であり、**ゲームの元ファイルは一切変更せず**、ゲーム本体や著作物も一切含みません。
3. **法令遵守と削除**：関連法令および利用規約を遵守のうえご利用いただき、**ダウンロードおよび検証後 24 時間以内に削除**してください。ゲームをお楽しみの際はぜひ正規版をご購入ください。
4. **AI制作・無保証**：本トレーナーは AI によって制作され、英語・日本語のUIおよびドキュメントは AI 翻訳です。本ソフトウェアは現状有姿（AS-IS）で提供され、使用または誤用によるセーブデータの破損・不具合・その他いかなる損害についても作者は一切の責任を負いません。使用前に必ずセーブデータをバックアップしてください。
