from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import struct
from typing import List, Optional

DEFAULT_SAVE_DIR = (
    Path(os.environ.get("USERPROFILE", str(Path.home())))
    / "AppData"
    / "LocalLow"
    / "DefaultCompany"
    / "NTR_Lesson"
)

MAX_VALUE = 2_000_000_000


@dataclass
class SaveSlotInfo:
    path: Path
    filename: str
    scene: str
    gold: int
    uis_currency: Optional[int]
    current_stamina: Optional[int]
    max_stamina: Optional[int]
    modified_time: str


def _parse_currency_entry(entry: dict) -> Optional[tuple]:
    """Return (vals, amount_offset) for a CurrencyOwnerSaveData entry if valid."""
    if "CurrencyOwnerSaveData" not in entry.get("m_ObjectType", ""):
        return None
    vals = entry.get("m_Values", [])
    positions = entry.get("m_ValuePositions", [])
    # Format: [count(4 bytes), currencyHash(4 bytes), amount(4 bytes)]
    if len(vals) >= 12 and len(positions) >= 4:
        amount_offset = positions[3]
        if 0 <= amount_offset and amount_offset + 4 <= len(vals):
            return vals, amount_offset
    return None


def _extract_uis_currency(data: dict) -> Optional[int]:
    """Read the CurrencyOwnerSaveData amount from key_dialogueInventoryData if present."""
    inv_entry = data.get("key_dialogueInventoryData")
    if not isinstance(inv_entry, dict):
        return None
    raw_inv = inv_entry.get("value")
    if not isinstance(raw_inv, str):
        return None
    try:
        inv = json.loads(raw_inv)
    except json.JSONDecodeError:
        return None

    for item in inv.get("m_list", []):
        if item.get("key") != "UISSaverUISSaver":
            continue
        try:
            uis = json.loads(item.get("data", ""))
        except json.JSONDecodeError:
            continue
        for entry in uis.get("m_SerializedSaveData", []):
            parsed = _parse_currency_entry(entry)
            if parsed is not None:
                vals, amount_offset = parsed
                raw_bytes = bytes(vals[amount_offset : amount_offset + 4])
                return struct.unpack("<i", raw_bytes)[0]
    return None


def _update_uis_currency(data: dict, new_gold: int) -> bool:
    """Update CurrencyOwnerSaveData amount inside key_dialogueInventoryData."""
    inv_entry = data.get("key_dialogueInventoryData")
    if not isinstance(inv_entry, dict):
        return False
    raw_inv = inv_entry.get("value")
    if not isinstance(raw_inv, str):
        return False
    try:
        inv = json.loads(raw_inv)
    except json.JSONDecodeError:
        return False

    any_updated = False
    for item in inv.get("m_list", []):
        if item.get("key") != "UISSaverUISSaver":
            continue
        try:
            uis = json.loads(item.get("data", ""))
        except json.JSONDecodeError:
            continue
        item_updated = False
        for entry in uis.get("m_SerializedSaveData", []):
            parsed = _parse_currency_entry(entry)
            if parsed is not None:
                vals, amount_offset = parsed
                vals[amount_offset : amount_offset + 4] = list(struct.pack("<i", new_gold))
                item_updated = True
        if item_updated:
            item["data"] = json.dumps(uis, separators=(",", ":"), ensure_ascii=False)
            any_updated = True

    if any_updated:
        inv_entry["value"] = json.dumps(inv, separators=(",", ":"), ensure_ascii=False)
    return any_updated


def list_save_slots(save_dir: Path = DEFAULT_SAVE_DIR) -> List[SaveSlotInfo]:
    """List all ES3 save files that contain key_currentGold."""
    if not save_dir.exists():
        return []

    slots: List[SaveSlotInfo] = []
    for p in sorted(save_dir.glob("SaveFile*.es3")):
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue

        gold_entry = data.get("key_currentGold")
        if not isinstance(gold_entry, dict) or "value" not in gold_entry:
            continue

        scene_entry = data.get("key_currentScene", {})
        scene = scene_entry.get("value", "未知场景") if isinstance(scene_entry, dict) else "未知场景"
        cur_stam_entry = data.get("key_currentStamina")
        max_stam_entry = data.get("key_maxStamina")
        cur_stam = (
            int(cur_stam_entry["value"])
            if isinstance(cur_stam_entry, dict) and "value" in cur_stam_entry
            else None
        )
        max_stam = (
            int(max_stam_entry["value"])
            if isinstance(max_stam_entry, dict) and "value" in max_stam_entry
            else None
        )
        mtime = datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")

        slots.append(
            SaveSlotInfo(
                path=p,
                filename=p.name,
                scene=str(scene),
                gold=int(gold_entry["value"]),
                uis_currency=_extract_uis_currency(data),
                current_stamina=cur_stam,
                max_stamina=max_stam,
                modified_time=mtime,
            )
        )
    return slots


def _backup_save(save_path: Path, backup_dir: Path) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_path = backup_dir / f"{save_path.stem}_{stamp}{save_path.suffix}.bak"
    counter = 1
    while backup_path.exists():
        backup_path = backup_dir / f"{save_path.stem}_{stamp}_{counter}{save_path.suffix}.bak"
        counter += 1
    shutil.copy2(save_path, backup_path)
    return backup_path


def list_backups(backup_dir: Path, save_stem: Optional[str] = None) -> List[Path]:
    """List backup files in backup_dir sorted newest first."""
    if not backup_dir.exists():
        return []
    pattern = f"{save_stem}_*.es3.bak" if save_stem else "*.es3.bak"
    return sorted(backup_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)


def restore_backup(backup_path: Path, target_save_path: Path) -> None:
    """Restore a .bak file back to target_save_path after validating JSON."""
    if not backup_path.exists():
        raise FileNotFoundError(f"备份文件不存在: {backup_path}")
    with open(backup_path, "r", encoding="utf-8") as f:
        json.load(f)
    target_save_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(backup_path, target_save_path)


def modify_save_gold(save_path: Path, new_gold: int, backup_dir: Path) -> Path:
    """
    Backup the save file to backup_dir and update both key_currentGold
    and UIS CurrencyOwnerSaveData to new_gold. Returns the backup file path.
    """
    if new_gold < 0 or new_gold > MAX_VALUE:
        raise ValueError(f"金钱数值必须在 0 到 {MAX_VALUE:,} 之间")

    with open(save_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if "key_currentGold" not in data or not isinstance(data["key_currentGold"], dict):
        raise KeyError("存档中未找到 key_currentGold 字段")

    backup_path = _backup_save(save_path, backup_dir)

    data["key_currentGold"]["value"] = int(new_gold)
    _update_uis_currency(data, int(new_gold))

    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent="\t", ensure_ascii=False)

    return backup_path


def modify_save_stamina(
    save_path: Path, new_stamina: int, backup_dir: Path, update_max: bool = True
) -> Path:
    """
    Backup the save file to backup_dir and update key_currentStamina (and optionally
    key_maxStamina) to new_stamina. Returns the backup file path.
    """
    if new_stamina < 0 or new_stamina > MAX_VALUE:
        raise ValueError(f"体力数值必须在 0 到 {MAX_VALUE:,} 之间")

    with open(save_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if "key_currentStamina" not in data or not isinstance(data["key_currentStamina"], dict):
        raise KeyError("存档中未找到 key_currentStamina 字段")

    backup_path = _backup_save(save_path, backup_dir)

    data["key_currentStamina"]["value"] = int(new_stamina)
    if update_max and isinstance(data.get("key_maxStamina"), dict):
        data["key_maxStamina"]["value"] = int(new_stamina)

    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent="\t", ensure_ascii=False)

    return backup_path
