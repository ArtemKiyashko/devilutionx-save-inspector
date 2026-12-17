from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import TextIO

from . import __version__
from .mpq import MPQError
from .parser import SaveFormatError, inspect_save

CSV_FIELDS = (
    "section",
    "slot",
    "name",
    "identified_name",
    "identified",
    "value",
    "identified_value",
    "damage_min",
    "damage_max",
    "fire_damage_min",
    "fire_damage_max",
    "lightning_damage_min",
    "lightning_damage_max",
    "damage_percent_bonus",
    "armor",
    "armor_bonus",
    "durability",
    "max_durability",
    "to_hit",
    "strength",
    "magic",
    "dexterity",
    "vitality",
    "fire_resistance",
    "lightning_resistance",
    "magic_resistance",
    "hit_points",
    "mana",
)


def _item_rows(data: dict[str, object]) -> list[dict[str, object]]:
    character = data["character"]
    rows = []
    for slot, item in character["equipment"].items():
        rows.append(_flatten_item("equipment", slot, item))
    for section in ("inventory", "belt"):
        for item in character[section]:
            rows.append(_flatten_item(section, item["slot"], item))
    stash = data.get("stash")
    if stash is not None:
        for item in stash["items"]:
            rows.append(_flatten_item("stash", item["slot"], item))
    return rows


def _flatten_item(section: str, slot: object, item: dict[str, object]) -> dict[str, object]:
    damage = item.get("damage", {})
    bonuses = item.get("bonuses", {})
    durability = item.get("durability", {})
    return {
        "section": section,
        "slot": slot,
        "name": item.get("name", ""),
        "identified_name": item.get("identified_name", ""),
        "identified": item.get("identified", ""),
        "value": item.get("value", ""),
        "identified_value": item.get("identified_value", ""),
        "damage_min": damage.get("min", ""),
        "damage_max": damage.get("max", ""),
        "fire_damage_min": damage.get("fire_min", ""),
        "fire_damage_max": damage.get("fire_max", ""),
        "lightning_damage_min": damage.get("lightning_min", ""),
        "lightning_damage_max": damage.get("lightning_max", ""),
        "damage_percent_bonus": damage.get("percent_bonus", ""),
        "armor": item.get("armor", ""),
        "armor_bonus": item.get("armor_bonus", ""),
        "durability": durability.get("current", ""),
        "max_durability": durability.get("max", ""),
        "to_hit": bonuses.get("to_hit", ""),
        "strength": bonuses.get("strength", ""),
        "magic": bonuses.get("magic", ""),
        "dexterity": bonuses.get("dexterity", ""),
        "vitality": bonuses.get("vitality", ""),
        "fire_resistance": bonuses.get("fire_resistance", ""),
        "lightning_resistance": bonuses.get("lightning_resistance", ""),
        "magic_resistance": bonuses.get("magic_resistance", ""),
        "hit_points": bonuses.get("hit_points", ""),
        "mana": bonuses.get("mana", ""),
    }


def _write_csv(data: dict[str, object], output: TextIO) -> None:
    writer = csv.DictWriter(output, fieldnames=CSV_FIELDS)
    writer.writeheader()
    writer.writerows(_item_rows(data))


def _write_output(data: dict[str, object], output: TextIO, output_format: str) -> None:
    if output_format == "csv":
        _write_csv(data, output)
    else:
        json.dump(data, output, ensure_ascii=False, indent=2)
        output.write("\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="devxsave",
        description="Read and export a DevilutionX character save without modifying it.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"devxsave {__version__}",
    )
    parser.add_argument("save", type=Path, help="path to a single-player .hsv save")
    stash_group = parser.add_mutually_exclusive_group()
    stash_group.add_argument(
        "--stash",
        nargs="?",
        const="auto",
        metavar="PATH",
        help="include stash.hsv (auto-detect beside the save if PATH is omitted)",
    )
    stash_group.add_argument(
        "--no-stash",
        action="store_true",
        help="do not include the adjacent stash.hsv",
    )
    parser.add_argument(
        "--format",
        choices=("json", "csv"),
        default="json",
        help="JSON includes character/stash data; CSV exports item rows",
    )
    parser.add_argument("-o", "--output", type=Path, help="write output to this file")
    return parser


def _resolve_stash(args: argparse.Namespace) -> Path | None:
    if args.no_stash:
        return None
    if args.stash is None:
        candidate = args.save.parent / "stash.hsv"
        return candidate if candidate.is_file() else None
    if args.stash == "auto":
        candidate = args.save.parent / "stash.hsv"
        if not candidate.is_file():
            raise SaveFormatError(
                f"--stash requested automatic detection, but {candidate} does not exist"
            )
        return candidate
    return Path(args.stash).expanduser()


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    save_path = args.save.expanduser()
    if not save_path.is_file():
        parser.error(f"save file does not exist: {save_path}")

    try:
        result = inspect_save(save_path, _resolve_stash(args))
        if args.output is None:
            _write_output(result, sys.stdout, args.format)
        else:
            with args.output.open("w", encoding="utf-8", newline="") as output:
                _write_output(result, output, args.format)
    except (MPQError, SaveFormatError, OSError) as error:
        parser.exit(2, f"{parser.prog}: error: {error}\n")
