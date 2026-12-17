import struct
import unittest

from devxsave.parser import (
    HELLFIRE_ITEM_SAVE_SIZE,
    PLAYER_PACK_SIZE,
    SaveFormatError,
    _parse_hero,
    _parse_stash,
)


def _put_item_name(buffer: bytearray, offset: int, name: str) -> None:
    encoded = name.encode("utf-8")
    buffer[offset + 61 : offset + 61 + len(encoded)] = encoded
    buffer[offset + 125 : offset + 125 + len(encoded)] = encoded


class SaveParserTests(unittest.TestCase):
    def setUp(self) -> None:
        self.hero = bytearray(PLAYER_PACK_SIZE)
        self.hero[16:22] = b"Hero\0\0"
        self.hero[48:55] = bytes((4, 50, 20, 30, 25, 17, 0))
        struct.pack_into("<I", self.hero, 55, 123456)
        struct.pack_into("<Q", self.hero, 116, 1)
        self.hero[79 + 1] = 5
        self.hero[1216] = 1

        self.hero_items = bytearray(
            1 + (7 + 40 + 8) * HELLFIRE_ITEM_SAVE_SIZE
        )
        self.hero_items[0] = 1
        item_offset = 1
        _put_item_name(self.hero_items, item_offset, "Test Sword")
        struct.pack_into("<I", self.hero_items, item_offset + 56, 1)
        struct.pack_into("<i", self.hero_items, item_offset + 256, 4)

    def test_parses_character_spells_and_equipment(self) -> None:
        result = _parse_hero(bytes(self.hero), bytes(self.hero_items))

        self.assertEqual(result["name"], "Hero")
        self.assertEqual(result["class"], "Bard")
        self.assertEqual(result["level"], 17)
        self.assertEqual(result["experience"], 123456)
        self.assertEqual(
            result["attributes"]["strength"],
            {"base": 50, "equipment_bonus": 4, "base_plus_equipment": 54},
        )
        self.assertEqual(result["spells"], [{"id": 1, "name": "Firebolt", "level": 5}])
        self.assertEqual(
            result["equipment"]["head"]["identified_name"], "Test Sword"
        )

    def test_rejects_unsupported_player_pack_size(self) -> None:
        with self.assertRaises(SaveFormatError):
            _parse_hero(bytes(PLAYER_PACK_SIZE - 1), None)

    def test_parses_stash_page_and_item(self) -> None:
        data = bytearray(9 + 204 + 4 + HELLFIRE_ITEM_SAVE_SIZE + 4)
        struct.pack_into("<BII", data, 0, 0, 500, 1)
        struct.pack_into("<I", data, 9, 3)
        struct.pack_into("<I", data, 213, 1)
        _put_item_name(data, 217, "Stored Ring")
        struct.pack_into("<I", data, len(data) - 4, 3)

        result = _parse_stash(bytes(data), HELLFIRE_ITEM_SAVE_SIZE)

        self.assertEqual(result["gold"], 500)
        self.assertEqual(result["current_page"], 3)
        self.assertEqual(result["pages"][0]["id"], 3)
        self.assertEqual(result["items"][0]["identified_name"], "Stored Ring")

    def test_rejects_mismatched_stash_layout(self) -> None:
        with self.assertRaises(SaveFormatError):
            _parse_stash(bytes(32), HELLFIRE_ITEM_SAVE_SIZE)
