# DevilutionX Save Inspector

[English](README.md) | [Русский](README.ru.md)

[![CI](https://github.com/ArtemKiyashko/devilutionx-save-inspector/actions/workflows/ci.yml/badge.svg)](https://github.com/ArtemKiyashko/devilutionx-save-inspector/actions/workflows/ci.yml)

A read-only CLI that exports character and stash data from DevilutionX save files.
JSON is the default output; CSV is available for item lists.

## What it reads

- Character name, class, level, experience, attributes, HP, mana, and learned spells
- Equipped items, inventory, and belt, including identified names and modifiers
- Optional shared stash contents, page grids, and gold

The tool opens MPQ archives in read-only mode. It never writes to the save or stash.
It supports current DevilutionX character packs, including Hellfire saves. Older or
modified save layouts may not be recognized.

## Requirements

- Python 3.10 or newer
- StormLib

On macOS, install StormLib with Homebrew:

```sh
brew install stormlib
```

Linux users need a compatible StormLib shared library discoverable by the system
dynamic loader. Windows is not currently supported.

## Install

Install the latest source directly from GitHub:

```sh
python3 -m pip install git+https://github.com/ArtemKiyashko/devilutionx-save-inspector.git
```

Or clone the repository and install it locally:

```sh
git clone https://github.com/ArtemKiyashko/devilutionx-save-inspector.git
cd devilutionx-save-inspector
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

## Usage

Inspect a character. A sibling `stash.hsv` is included automatically when present:

```sh
devxsave "$HOME/Library/Application Support/diasurgical/devilution/single_0.hsv"
```

Write JSON or CSV to a file:

```sh
devxsave single_0.hsv --format json --output character.json
devxsave single_0.hsv --format csv --output items.csv
```

CSV contains one row per equipped, carried, belted, or stashed item. JSON includes
the character, spell list, item details, and stash page grids. Control stash handling
with `--stash PATH`, `--stash` (require automatic detection), or `--no-stash`.

```sh
devxsave --help
devxsave --version
```

## Development

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
ruff check .
python -m build
```

## Releases

Push a version tag such as `v0.1.0`. GitHub Actions runs the test suite, builds a
wheel and source distribution, and attaches both artifacts to a GitHub Release.
