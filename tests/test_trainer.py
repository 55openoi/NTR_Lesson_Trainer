import ctypes
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

TRAINER_DIR = Path(__file__).resolve().parent.parent
if str(TRAINER_DIR) not in sys.path:
    sys.path.insert(0, str(TRAINER_DIR))

from i18n import TRANSLATIONS, Translator
from memory_trainer import ProcessMemory, find_process_pid
from mono_injector import _build_x64_invoke_stub, parse_pe_exports
from save_editor import (
    _extract_uis_currency,
    list_backups,
    list_save_slots,
    modify_save_gold,
    modify_save_stamina,
    restore_backup,
)
from trainer_gui import TrainerApp, _parse_int_input


def _make_sample_es3(gold: int = 900, cur_stam: int = 130, max_stam: int = 200) -> dict:
    # Build minimal valid UIS CurrencyOwnerSaveData payload
    currency_bytes = list(struct.pack("<iii", 1, 0x36CB747C, gold))
    uis_payload = {
        "m_SaveDataKeys": ["Player_CurrencyOwnerSaver_"],
        "m_SerializedSaveData": [
            {
                "m_ObjectType": "Opsive.UltimateInventorySystem.SaveSystem.CurrencyOwnerSaver+CurrencyOwnerSaveData",
                "m_ValueHashes": [],
                "m_LongValueHashes": [1, 2, 3, 4],
                "m_ValuePositions": [0, 4, 4, 8],
                "m_Values": currency_bytes,
                "m_UnityObjects": [],
                "m_Version": "3.2",
            }
        ],
    }
    inv_payload = {
        "m_version": 0,
        "m_sceneName": "TestScene",
        "m_list": [
            {
                "key": "UISSaverUISSaver",
                "sceneIndex": -1,
                "data": json.dumps(uis_payload, separators=(",", ":")),
            }
        ],
    }
    return {
        "key_currentScene": {"__type": "string", "value": "TestScene"},
        "key_currentGold": {"__type": "int", "value": gold},
        "key_currentStamina": {"__type": "int", "value": cur_stam},
        "key_maxStamina": {"__type": "int", "value": max_stam},
        "key_dialogueInventoryData": {
            "__type": "string",
            "value": json.dumps(inv_payload, separators=(",", ":")),
        },
    }


class SaveEditorTests(unittest.TestCase):
    def test_gold_stamina_backup_and_restore(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            save_dir = root / "saves"
            backup_dir = root / "backups"
            save_dir.mkdir()
            save_file = save_dir / "SaveFile1.es3"
            save_file.write_text(
                json.dumps(_make_sample_es3(900, 130, 200), indent="\t"),
                encoding="utf-8",
            )

            slots = list_save_slots(save_dir)
            self.assertEqual(len(slots), 1)
            self.assertEqual(slots[0].gold, 900)
            self.assertEqual(slots[0].uis_currency, 900)
            self.assertEqual(slots[0].current_stamina, 130)
            self.assertEqual(slots[0].max_stamina, 200)

            bak1 = modify_save_gold(save_file, 555555, backup_dir)
            self.assertTrue(bak1.exists())
            updated = json.loads(save_file.read_text(encoding="utf-8"))
            self.assertEqual(updated["key_currentGold"]["value"], 555555)
            self.assertEqual(_extract_uis_currency(updated), 555555)

            bak2 = modify_save_stamina(save_file, 99999, backup_dir, update_max=True)
            self.assertTrue(bak2.exists())
            updated2 = json.loads(save_file.read_text(encoding="utf-8"))
            self.assertEqual(updated2["key_currentStamina"]["value"], 99999)
            self.assertEqual(updated2["key_maxStamina"]["value"], 99999)

            backups = list_backups(backup_dir, "SaveFile1")
            self.assertEqual(len(backups), 2)

            # Restore oldest backup (gold=900, stamina=130/200)
            restore_backup(bak1, save_file)
            restored = json.loads(save_file.read_text(encoding="utf-8"))
            self.assertEqual(restored["key_currentGold"]["value"], 900)
            self.assertEqual(_extract_uis_currency(restored), 900)
            self.assertEqual(restored["key_currentStamina"]["value"], 130)

    def test_value_bounds(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "SaveFile1.es3"
            p.write_text(json.dumps(_make_sample_es3()), encoding="utf-8")
            with self.assertRaises(ValueError):
                modify_save_gold(p, -1, Path(td) / "b")
            with self.assertRaises(ValueError):
                modify_save_stamina(p, 2_000_000_001, Path(td) / "b")


class MemoryTrainerTests(unittest.TestCase):
    def test_scan_and_write_self_process(self):
        buf = (ctypes.c_int32 * 1)(76543219)
        addr = ctypes.addressof(buf)
        with ProcessMemory(os.getpid()) as pm:
            self.assertEqual(pm.read_int32(addr), 76543219)
            hits = pm.scan_first_int32(76543219)
            self.assertIn(addr, hits)
            buf[0] = 87654321
            hits2 = pm.scan_next_int32(hits, 87654321)
            self.assertIn(addr, hits2)
            self.assertTrue(pm.write_int32(addr, 999999))
            self.assertEqual(buf[0], 999999)

    def test_find_nonexistent_pid(self):
        self.assertIsNone(find_process_pid("DefinitelyNotRunning_XYZ_12345.exe"))


class MonoInjectorTests(unittest.TestCase):
    def test_stub_builder_structure(self):
        dummy_fn = {
            "mono_get_root_domain": 0x1000,
            "mono_thread_attach": 0x2000,
            "mono_domain_assembly_open": 0x3000,
            "mono_assembly_get_image": 0x4000,
            "mono_class_from_name": 0x5000,
            "mono_class_get_method_from_name": 0x6000,
            "mono_runtime_invoke": 0x7000,
        }
        stub = _build_x64_invoke_stub(dummy_fn, 0x10000, 0x10100, 0x10120, 0x10140)
        self.assertTrue(stub.endswith(b"\xC3"))
        # Ensure short jmp epilogue skips over 2-byte xor eax,eax
        idx = stub.find(b"\xB8\x01\x00\x00\x00\xEB")
        self.assertNotEqual(idx, -1)
        jmp_rel = stub[idx + 6]
        self.assertEqual(jmp_rel, 2)

    def test_parse_kernel32_exports(self):
        k32 = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "kernel32.dll"
        exports = parse_pe_exports(str(k32), ("OpenProcess", "CloseHandle"))
        self.assertIn("OpenProcess", exports)
        self.assertIn("CloseHandle", exports)


class GuiTests(unittest.TestCase):
    def test_parse_int_input(self):
        self.assertEqual(_parse_int_input(" 999,999 ", "金额"), 999999)
        with self.assertRaises(ValueError):
            _parse_int_input("abc", "金额")

    def test_translations_complete(self):
        zh_keys = set(TRANSLATIONS["zh"].keys())
        for lang in ("zh_tw", "en", "ja", "ko", "ru", "de", "es"):
            self.assertEqual(
                zh_keys,
                set(TRANSLATIONS[lang].keys()),
                f"Translation keys mismatch for {lang}",
            )
            tr = Translator(lang)
            self.assertTrue(tr.t("mg_btn_skip"))

    def test_gui_smoke_and_language_switch(self):
        app = TrainerApp()
        try:
            app.update()
            self.assertTrue(app.winfo_exists())
            for code in ("zh_tw", "en", "ja", "ko", "ru", "de", "es", "zh"):
                app.set_language(code)
                app.update()
                self.assertEqual(app.tr.lang, code)
                self.assertEqual(app.title(), TRANSLATIONS[code]["window_title"])
                self.assertEqual(
                    app.author_link_lbl.cget("text"),
                    TRANSLATIONS[code]["author_home"],
                )
            with patch("trainer_gui.webbrowser.open_new_tab") as mock_open:
                app.open_author_homepage()
                mock_open.assert_called_once_with("https://github.com/55openoi")
            app.geometry("700x560")
            app.update()
            self.assertGreater(app.footer_ai_lbl.cget("wraplength"), 0)
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main()
