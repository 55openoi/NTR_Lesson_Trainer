# NTR Lesson 트레이너 (v1.0.1)

[简体中文](README.md) | [繁體中文 (AI翻譯)](README.zh-TW.md) | [English (AI Translated)](README.en.md) | [日本語 (AI翻訳)](README.ja.md) | **한국어 (AI 번역)** | [Русский (ИИ-перевод)](README.ru.md) | [Deutsch (KI-übersetzt)](README.de.md) | [Español (Traducido por IA)](README.es.md)

> **AI 제작 및 번역 안내**: 본 트레이너(소스 코드 및 UI 포함)는 **AI에 의해 제작**되었습니다. **번체 중국어, 영어, 일본어, 한국어, 러시아어, 독일어, 스페인어 UI 및 문서는 모두 AI 번역**입니다.

**NTR_Lesson**용 경량 외부 트레이너(Windows 64비트)로, **원본 게임 파일을 전혀 수정하지 않습니다**. Python 표준 라이브러리(`tkinter` + `ctypes`)와 인메모리 Mono 인젝션으로 구현되었습니다.

## 주요 기능

- **8개 언어 실시간 전환**: **简体中文 / 繁體中文 / English / 日本語 / 한국어 / Русский / Deutsch / Español** 지원(AI 번역).
- **세이브 에디터(소지금 + 스태미나)**
  - `AppData\LocalLow\DefaultCompany\NTR_Lesson`의 `SaveFile*.es3` 파일을 자동 인식하며 폴더 변경 및 열기 지원.
  - `key_currentGold`와 `CurrencyOwnerSaveData`를 동시에 수정해 로드 후에도 금액이 유지됩니다.
  - `key_currentStamina`와 `key_maxStamina`를 함께 높여 무한 스태미나처럼 사용 가능.
  - 수정 전 `backups/` 폴더에 자동 백업(`.bak`) 생성 및 원클릭 복원 지원.
- **실시간 메모리 스캔 및 고정(소지금 / 무한 스태미나)**
  - Windows API(`VirtualQueryEx` / `ReadProcessMemory` / `WriteProcessMemory`) 비동기 스캔으로 UI 프리징 없음.
  - 후보 주소가 20개 이하일 때 실시간 값 표시 및 주기적 고정 지원.
- **미니게임 스킵(불량배 처치 전용) & 멈춤 해제**
  - `mono-2.0-bdwgc.dll`을 통해 메모리상에서만 `MinigameHelper.dll`을 로드하고 Unity 메인 스레드(`Application.onBeforeRender`)에서 1회 안전 실행:
    - **미니게임 스킵 및 승리(불량배 처치 전용)**: **'불량배 처치' 전투 미니게임(`DLC-FightingMiniGame`)에서만 동작**합니다. 적 HP를 0으로 만들고 플레이어 HP/점수를 최대로 설정해 승리 상태로 이동합니다(다른 미니게임 스킵 미지원).
    - **멈춤 해제 / 진행 복구**: `Time.timeScale = 1` 복구, 커서 잠금 해제, 활성 PlayMaker FSM에 `FINISHED` / `next` 전송.

## 사용 방법

1. **[Releases](../../releases)** 에서 최신 `NTR_Lesson_Trainer_<version>_win64.zip`을 다운로드합니다(GitHub Actions에서 공개 소스로 자동 빌드되며 오탐을 줄이기 위해 `--onedir` 폴더 패키지로 제공, `SHA256SUMS.txt` 포함). 압축을 **전체 폴더째로 풀고**(`_internal` 폴더 유지) `NTR_Lesson_Trainer.exe`를 실행하세요(**Python 설치 불필요**).
   - **Windows SmartScreen 안내**: 유료 코드 서명 인증서가 없어 첫 실행 시 'Windows의 PC 보호' 경고가 뜰 수 있습니다. **추가 정보 → 실행**을 누르거나 아래 소스 실행 방식을 이용하세요.
2. 소스에서 실행할 경우 `启动修改器.bat` 또는 `python trainer_gui.py`를 실행하세요(Python 3.8+).

## 면책 조항 및 이용 약관

1. **학습 및 연구 전용**: 본 소프트웨어(소스 코드 및 바이너리 포함)는 **개인 학습, 기술 연구 및 교류 목적으로만 제공**되며, 상업적 재판매·영리 목적·불법 사용을 엄격히 금지합니다.
2. **저작권 자료 미포함**: 로컬 세이브 구조 및 메모리 연구 도구로, **어떠한 게임 원본 파일도 수정하지 않으며** 게임 본체나 저작권 보호 리소스를 포함하지 않습니다.
3. **법규 준수 및 삭제**: 관련 법령을 준수하여 사용하고 **다운로드 및 학습 후 24시간 이내에 삭제**하시기 바랍니다. 게임이 마음에 드신다면 정품을 구매해 주세요.
4. **AI 안내 및 무보증**: 본 트레이너는 AI가 제작했으며 다국어 번역은 AI 번역입니다. 있는 그대로(AS-IS) 제공되며 사용으로 인한 세이브 손상이나 직·간접 피해에 대해 제작자는 책임을 지지 않습니다.
