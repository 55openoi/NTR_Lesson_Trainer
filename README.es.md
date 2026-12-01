# Trainer de NTR Lesson (v1.0.1)

[简体中文](README.md) | [繁體中文 (AI翻譯)](README.zh-TW.md) | [English (AI Translated)](README.en.md) | [日本語 (AI翻訳)](README.ja.md) | [한국어 (AI 번역)](README.ko.md) | [Русский (ИИ-перевод)](README.ru.md) | [Deutsch (KI-übersetzt)](README.de.md) | **Español (Traducido por IA)**

> **Aviso de autoría y traducción por IA**: Este trainer (incluido su código fuente e interfaz) fue **creado por IA**. Todas las traducciones al **chino tradicional, inglés, japonés, coreano, ruso, alemán y español están traducidas por IA**.

Un trainer externo ligero para **NTR_Lesson** (Windows 64 bits) que **no modifica ningún archivo original del juego**. Desarrollado únicamente con la biblioteca estándar de Python (`tkinter` + `ctypes`) e inyección Mono en memoria.

## Características

- **8 idiomas en vivo**: Cambia al instante entre **简体中文 / 繁體中文 / English / 日本語 / 한국어 / Русский / Deutsch / Español** (traducido por IA).
- **Editor de Guardado (Dinero + Energía)**
  - Detecta automáticamente archivos `SaveFile*.es3` en `AppData\LocalLow\DefaultCompany\NTR_Lesson`.
  - Actualiza simultáneamente `key_currentGold` y `CurrencyOwnerSaveData`, además de elevar `key_currentStamina` y `key_maxStamina`.
  - Crea copias de seguridad `.bak` en `backups/` antes de cada cambio y permite restaurar con un clic.
- **Escáner y Bloqueo en Memoria (Dinero / Energía Infinita)**
  - Escaneo asíncrono de enteros de 32 bits mediante la API de Windows sin congelar la interfaz, vista en vivo con ≤ 20 direcciones y bloqueo periódico.
- **Saltar Minijuego (Solo Matones) y Anticongelación**
  - Inyecta `MinigameHelper.dll` en memoria mediante `mono-2.0-bdwgc.dll` y se ejecuta una vez de forma segura en el hilo principal de Unity (`Application.onBeforeRender`):
    - **Saltar y ganar (Solo matones)**: Funciona **SOLO en el minijuego de combate contra matones (`DLC-FightingMiniGame`)**. Reduce a 0 la vida enemiga, maximiza la puntuación/vida del jugador y pasa a victoria. No compatible con otros minijuegos.
    - **Anticongelación / Desbloquear**: Restaura `Time.timeScale = 1`, desbloquea el cursor y envía `FINISHED` / `next` a las FSM activas de PlayMaker.

## Inicio rápido

1. Descarga `NTR_Lesson_Trainer_v1.0.1_win64.zip` (o `NTR_Lesson_Trainer.exe`) desde **[Releases](../../releases)**, extráelo y haz doble clic en `NTR_Lesson_Trainer.exe` (**no requiere Python**).
2. Desde el código fuente: ejecuta `启动修改器.bat` o `python trainer_gui.py` (Python 3.8+).

## Aviso Legal y Términos de Uso

1. **Solo con fines educativos y de investigación**: Este software (código fuente y binarios) se ofrece **estrictamente para aprendizaje personal e investigación técnica**. Se prohíbe cualquier uso comercial, reventa o uso ilícito.
2. **Sin contenido con derechos de autor**: Solo muestra técnicas locales de lectura de guardados y memoria de procesos; **no modifica archivos del juego** ni incluye archivos binarios o recursos protegidos.
3. **Cumplimiento y eliminación**: Úsalo conforme a las leyes locales y **elimínalo dentro de las 24 horas posteriores a su descarga y estudio**. Apoya la versión oficial si disfrutas del juego.
4. **Aviso de IA y sin garantía**: Creado y traducido por IA. Se entrega «TAL CUAL» (AS-IS), sin garantías; el autor no asume responsabilidad por daños o corrupción de partidas. Haz copias de seguridad antes de usarlo.
