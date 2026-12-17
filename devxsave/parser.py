from __future__ import annotations

import struct
from pathlib import Path

from .codec import decode_with_known_passwords
from .mpq import MPQArchive, MPQError


class SaveFormatError(Exception):
    """Raised when a save entry uses an unsupported or malformed layout."""


PLAYER_PACK_SIZE = 1266
ITEM_PACK_SIZE = 19
INVENTORY_CELLS = 40
BELT_SLOTS = 8
NUM_EQUIPMENT_SLOTS = 7
ITEM_NAME_LENGTH = 64
DIABLO_ITEM_SAVE_SIZE = 368
HELLFIRE_ITEM_SAVE_SIZE = 372

CLASSES = ("Warrior", "Rogue", "Sorcerer", "Monk", "Bard", "Barbarian")
SPELLS = (
    "Null",
    "Firebolt",
    "Healing",
    "Lightning",
    "Flash",
    "Identify",
    "FireWall",
    "TownPortal",
    "StoneCurse",
    "Infravision",
    "Phasing",
    "ManaShield",
    "Fireball",
    "Guardian",
    "ChainLightning",
    "FlameWave",
    "DoomSerpents",
    "BloodRitual",
    "Nova",
    "Invisibility",
    "Inferno",
    "Golem",
    "Rage",
    "Teleport",
    "Apocalypse",
    "Etherealize",
    "ItemRepair",
    "StaffRecharge",
    "TrapDisarm",
    "Elemental",
    "ChargedBolt",
    "HolyBolt",
    "Resurrect",
    "Telekinesis",
    "HealOther",
    "BloodStar",
    "BoneSpirit",
    "Mana",
    "Magi",
    "Jester",
    "LightningWall",
    "Immolation",
    "Warp",
    "Reflect",
    "Berserk",
    "RingOfFire",
    "Search",
    "RuneOfFire",
    "RuneOfLight",
    "RuneOfNova",
    "RuneOfImmolation",
    "RuneOfStone",
)
EQUIPMENT_SLOTS = (
    "head",
    "ring_left",
    "ring_right",
    "amulet",
    "hand_left",
    "hand_right",
    "body",
)


def _u8(data: bytes, offset: int) -> int:
    return data[offset]


def _i8(data: bytes, offset: int) -> int:
    return struct.unpack_from("<b", data, offset)[0]


def _u16(data: bytes, offset: int) -> int:
    return struct.unpack_from("<H", data, offset)[0]


def _i32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<i", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def _fixed26_6(value: int) -> float:
    return value / 64


def _text(data: bytes) -> str:
    return data.split(b"\0", 1)[0].decode("utf-8", errors="replace")


def _parse_legacy_item(data: bytes, offset: int) -> dict[str, int] | None:
    item_id = _u16(data, offset + 6)
    if item_id == 0xFFFF:
        return None
    return {
        "item_id": item_id,
        "creation_info": _u16(data, offset + 4),
        "seed": _u32(data, offset),
    }


def _parse_item(data: bytes, offset: int, item_size: int) -> dict[str, object] | None:
    name = _text(data[offset + 61 : offset + 61 + ITEM_NAME_LENGTH])
    identified_name = _text(
        data[offset + 125 : offset + 125 + ITEM_NAME_LENGTH]
    )
    if not name and not identified_name:
        return None

    item: dict[str, object] = {
        "name": name,
        "identified_name": identified_name or name,
        "identified": bool(_u32(data, offset + 56)),
        "quality": _i8(data, offset + 60),
        "item_type_id": _i32(data, offset + 8),
        "location_id": _i8(data, offset + 189),
        "item_class_id": _u8(data, offset + 190),
        "value": _i32(data, offset + 196),
        "identified_value": _i32(data, offset + 200),
        "damage": {
            "min": _i32(data, offset + 204),
            "max": _i32(data, offset + 208),
            "fire_min": _i32(data, offset + 312),
            "fire_max": _i32(data, offset + 316),
            "lightning_min": _i32(data, offset + 320),
            "lightning_max": _i32(data, offset + 324),
            "percent_bonus": _i32(data, offset + 292),
        },
        "armor": _i32(data, offset + 212),
        "special_effect_flags": _u32(data, offset + 216),
        "misc_id": _i32(data, offset + 220),
        "spell_id": _i32(data, offset + 224),
        "armor_bonus": _i32(data, offset + 252),
        "durability": {
            "current": _i32(data, offset + 236),
            "max": _i32(data, offset + 240),
        },
        "charges": {
            "current": _i32(data, offset + 228),
            "max": _i32(data, offset + 232),
        },
        "bonuses": {
            "to_hit": _i32(data, offset + 248),
            "strength": _i32(data, offset + 256),
            "magic": _i32(data, offset + 260),
            "dexterity": _i32(data, offset + 264),
            "vitality": _i32(data, offset + 268),
            "fire_resistance": _i32(data, offset + 272),
            "lightning_resistance": _i32(data, offset + 276),
            "magic_resistance": _i32(data, offset + 280),
            "mana": _fixed26_6(_i32(data, offset + 284)),
            "hit_points": _fixed26_6(_i32(data, offset + 288)),
            "damage_taken": _i32(data, offset + 296),
            "light_radius": _i32(data, offset + 300),
        },
        "requirements": {
            "strength": _i8(data, offset + 352),
            "magic": _u8(data, offset + 353),
            "dexterity": _i8(data, offset + 354),
        },
        "unique_item_id": _i32(data, offset + 308),
        "stat_flag": bool(_u32(data, offset + 356)),
        "mapping_id": _i32(data, offset + 360),
        "flags": _u32(data, offset + 364),
    }
    if item_size == HELLFIRE_ITEM_SAVE_SIZE:
        item["damage_ac_flags"] = _u32(data, offset + 368)
    return item


def _parse_items(
    data: bytes, offset: int, count: int, item_size: int
) -> list[dict[str, object]]:
    items = []
    for index in range(count):
        item = _parse_item(data, offset + index * item_size, item_size)
        if item is not None:
            item["slot"] = index
            items.append(item)
    return items


def _parse_hero(data: bytes, hero_items_data: bytes | None) -> dict[str, object]:
    if len(data) != PLAYER_PACK_SIZE:
        raise SaveFormatError(
            f"Unsupported hero entry size: {len(data)} bytes (expected {PLAYER_PACK_SIZE})"
        )

    class_id = _u8(data, 48)
    if class_id >= len(CLASSES):
        class_name = f"Unknown ({class_id})"
    else:
        class_name = CLASSES[class_id]

    hellfire = bool(_u8(data, 1216))
    item_save_size = (
        HELLFIRE_ITEM_SAVE_SIZE if hellfire else DIABLO_ITEM_SAVE_SIZE
    )
    spells = []
    memory = struct.unpack_from("<Q", data, 116)[0]
    for spell_id in range(1, len(SPELLS)):
        memorized = bool(memory & (1 << (spell_id - 1)))
        if not memorized:
            continue
        if spell_id < 37:
            spell_level = _u8(data, 79 + spell_id)
        elif spell_id < 47:
            spell_level = _u8(data, 1222 + spell_id - 37)
        else:
            spell_level = None
        spells.append(
            {
                "id": spell_id,
                "name": SPELLS[spell_id],
                "level": spell_level,
            }
        )

    if hero_items_data is not None:
        if not hero_items_data or bool(hero_items_data[0]) != hellfire:
            raise SaveFormatError("heroitems version does not match hero entry")
        expected_length = 1 + (
            NUM_EQUIPMENT_SLOTS + INVENTORY_CELLS + BELT_SLOTS
        ) * item_save_size
        if len(hero_items_data) != expected_length:
            raise SaveFormatError(
                f"Unsupported heroitems entry size: {len(hero_items_data)} bytes "
                f"(expected {expected_length})"
            )
        item_offset = 1
        equipment = {}
        for slot_index, slot_name in enumerate(EQUIPMENT_SLOTS):
            item = _parse_item(
                hero_items_data,
                item_offset + slot_index * item_save_size,
                item_save_size,
            )
            if item is not None:
                equipment[slot_name] = item
        item_offset += NUM_EQUIPMENT_SLOTS * item_save_size
        inventory = _parse_items(
            hero_items_data, item_offset, INVENTORY_CELLS, item_save_size
        )
        item_offset += INVENTORY_CELLS * item_save_size
        belt = _parse_items(hero_items_data, item_offset, BELT_SLOTS, item_save_size)
    else:
        equipment = {}
        inventory = []
        belt = []
        for index, slot_name in enumerate(EQUIPMENT_SLOTS):
            item = _parse_legacy_item(data, 124 + index * ITEM_PACK_SIZE)
            if item is not None:
                equipment[slot_name] = item
        for index in range(INVENTORY_CELLS):
            item = _parse_legacy_item(data, 257 + index * ITEM_PACK_SIZE)
            if item is not None:
                item["slot"] = index
                inventory.append(item)
        for index in range(BELT_SLOTS):
            item = _parse_legacy_item(data, 1058 + index * ITEM_PACK_SIZE)
            if item is not None:
                item["slot"] = index
                belt.append(item)

    gear_bonuses = {
        name: sum(
            int(item.get("bonuses", {}).get(name, 0))
            for item in equipment.values()
        )
        for name in ("strength", "magic", "dexterity", "vitality")
    }
    base_attributes = {
        "strength": _u8(data, 49),
        "magic": _u8(data, 50),
        "dexterity": _u8(data, 51),
        "vitality": _u8(data, 52),
    }
    attributes = {
        name: {
            "base": value,
            "equipment_bonus": gear_bonuses[name],
            "base_plus_equipment": value + gear_bonuses[name],
        }
        for name, value in base_attributes.items()
    }

    return {
        "name": _text(data[16:48]),
        "class": class_name,
        "level": _u8(data, 53),
        "dungeon_level": _u8(data, 11),
        "experience": _u32(data, 55),
        "unspent_stat_points": _u8(data, 54),
        "gold": _i32(data, 59),
        "hellfire": hellfire,
        "hit_points": {
            "base": _fixed26_6(_i32(data, 63)),
            "max": _fixed26_6(_i32(data, 67)),
        },
        "mana": {
            "base": _fixed26_6(_i32(data, 71)),
            "max": _fixed26_6(_i32(data, 75)),
        },
        "attributes": attributes,
        "spells": spells,
        "equipment": equipment,
        "inventory": inventory,
        "belt": belt,
    }


def _stash_entry(archive: MPQArchive) -> bytes:
    candidates = (
        "File00000000.xxx",
        "spstashitems",
        "mpstashitems",
    )
    for name in candidates:
        if archive.has_file(name):
            return decode_with_known_passwords(archive.read(name))
    raise MPQError("No stash data entry was found in the archive")


def _parse_stash(data: bytes, item_size: int) -> dict[str, object]:
    if len(data) < 17:
        raise SaveFormatError("Stash entry is too short")

    version = _u8(data, 0)
    gold = _u32(data, 1)
    page_count = _u32(data, 5)
    if page_count > 100:
        raise SaveFormatError(f"Stash has an unreasonable page count: {page_count}")

    offset = 9
    pages = []
    for _ in range(page_count):
        if offset + 204 > len(data):
            raise SaveFormatError("Stash page data is truncated")
        page_id = _u32(data, offset)
        grid = list(struct.unpack_from("<100H", data, offset + 4))
        pages.append({"id": page_id, "grid": grid})
        offset += 204

    if offset + 8 > len(data):
        raise SaveFormatError("Stash item count is missing")
    item_count = _u32(data, offset)
    offset += 4
    expected_length = offset + item_count * item_size + 4
    if expected_length != len(data):
        raise SaveFormatError(
            f"Stash size mismatch: decoded {len(data)} bytes, "
            f"layout requires {expected_length}"
        )
    items = _parse_items(data, offset, item_count, item_size)
    current_page = _u32(data, len(data) - 4)
    return {
        "version": version,
        "gold": gold,
        "current_page": current_page,
        "pages": pages,
        "items": items,
    }


def inspect_save(
    save_path: Path, stash_path: Path | None = None
) -> dict[str, object]:
    with MPQArchive(save_path) as archive:
        if not archive.has_file("hero"):
            raise MPQError(f"No hero entry found in {save_path}")
        hero_data = decode_with_known_passwords(archive.read("hero"))
        hero_items_data = None
        if archive.has_file("heroitems"):
            hero_items_data = decode_with_known_passwords(archive.read("heroitems"))
        character = _parse_hero(hero_data, hero_items_data)

    result: dict[str, object] = {
        "source": str(save_path),
        "character": character,
    }
    if stash_path is not None:
        with MPQArchive(stash_path) as archive:
            stash_data = _stash_entry(archive)
        result["stash"] = _parse_stash(
            stash_data,
            HELLFIRE_ITEM_SAVE_SIZE
            if character["hellfire"]
            else DIABLO_ITEM_SAVE_SIZE,
        )
        result["stash"]["source"] = str(stash_path)
    return result
