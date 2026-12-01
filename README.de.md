# NTR Lesson Trainer (v1.0.1)

[简体中文](README.md) | [繁體中文 (AI翻譯)](README.zh-TW.md) | [English (AI Translated)](README.en.md) | [日本語 (AI翻訳)](README.ja.md) | [한국어 (AI 번역)](README.ko.md) | [Русский (ИИ-перевод)](README.ru.md) | **Deutsch (KI-übersetzt)** | [Español (Traducido por IA)](README.es.md)

> **Hinweis zu KI-Erstellung & KI-Übersetzung**: Dieser Trainer (einschließlich Quellcode und Benutzeroberfläche) wurde **von einer KI erstellt**. Alle Übersetzungen ins **Traditionelle Chinesische, Englische, Japanische, Koreanische, Russische, Deutsche und Spanische sind KI-übersetzt**.

Ein leichtgewichtiger, externer Trainer für **NTR_Lesson** (Windows 64-Bit), der **keine Originaldateien des Spiels verändert**. Entwickelt ausschließlich mit der Python-Standardbibliothek (`tkinter` + `ctypes`) und In-Memory-Mono-Injektion.

## Funktionen

- **8-Sprachen-UI (Live-Umschaltung)**: **简体中文 / 繁體中文 / English / 日本語 / 한국어 / Русский / Deutsch / Español** (KI-übersetzt).
- **Spielstand-Editor (Geld + Ausdauer)**
  - Erkennt automatisch `SaveFile*.es3`-Dateien unter `AppData\LocalLow\DefaultCompany\NTR_Lesson`.
  - Aktualisiert gleichzeitig `key_currentGold` und `CurrencyOwnerSaveData` sowie `key_currentStamina` und `key_maxStamina`.
  - Erstellt vor jeder Änderung automatisch ein `.bak`-Backup unter `backups/` mit Ein-Klick-Wiederherstellung.
- **Live-Speicherscanner & Einfrieren (Geld / Unendl. Ausdauer)**
  - Asynchrones Scannen von 32-Bit-Ganzzahlen über die Windows-API ohne Einfrieren der Oberfläche, Live-Wertanzeige bei ≤ 20 Treffern und automatisches Einfrieren.
- **Minispiel-Skip (Nur Schläger-Minispiel) & Anti-Freeze**
  - Lädt `MinigameHelper.dll` über `mono-2.0-bdwgc.dll` nur im Arbeitsspeicher und führt Aktionen einmalig sicher im Unity-Hauptthread (`Application.onBeforeRender`) aus:
    - **Überspringen & Gewinnen (Nur Schläger)**: Funktioniert **NUR beim Schläger-Kampfminispiel (`DLC-FightingMiniGame`)**. Setzt Gegner-HP auf 0, maximiert Spieler-HP/Punkte und wechselt in den Siegeszustand. Andere Minispiele werden nicht unterstützt.
    - **Anti-Freeze / Entstören**: Setzt `Time.timeScale = 1`, entsperrt den Mauszeiger und sendet `FINISHED` / `next` an aktive PlayMaker-FSMs.

## Schnellstart

1. Laden Sie unter **[Releases](../../releases)** `NTR_Lesson_Trainer_<version>_win64.zip` herunter (automatisch via GitHub Actions aus dem öffentlichen Quellcode als `--onedir`-Paket gebaut, inkl. `SHA256SUMS.txt`), **entpacken Sie den gesamten Ordner** (`_internal` behalten) und starten Sie `NTR_Lesson_Trainer.exe` (**kein Python erforderlich**).
   - **Windows SmartScreen-Hinweis**: Ohne kostenpflichtiges Codesigning-Zertifikat zeigt Windows beim ersten Start ggf. *„Der Computer wurde durch Windows geschützt“*. Klicken Sie auf **Weitere Informationen → Trotzdem ausführen** oder starten Sie direkt aus dem Quellcode.
2. Aus dem Quellcode: `启动修改器.bat` oder `python trainer_gui.py` (Python 3.8+).

## Haftungsausschluss & Nutzungsbedingungen

1. **Nur für Lern- und Forschungszwecke**: Diese Software (Quellcode und kompilierte Dateien) dient **ausschließlich dem persönlichen Lernen und der technischen Forschung**. Kommerzielle Nutzung, Weiterverkauf oder rechtswidrige Verwendung sind streng untersagt.
2. **Keine urheberrechtlich geschützten Inhalte**: Demonstriert ausschließlich lokales Savegame-Parsing und Windows-Prozessspeicher-Techniken; **verändert keine Spiel-Originaldateien** und enthält keine Spieldateien.
3. **Rechtskonformität & Löschung**: Bitte nur im Rahmen geltender Gesetze nutzen und **innerhalb von 24 Stunden nach dem Herunterladen und Testen wieder löschen**. Unterstützen Sie bei Gefallen die offizielle Spielversion.
4. **KI-Hinweis & Gewährleistungsausschluss**: Von KI erstellt und übersetzt. Bereitstellung „WIE BESEHEN“ (AS-IS) ohne Gewähr; keine Haftung für beschädigte Spielstände oder Schäden. Bitte vor Nutzung Backups anlegen.
