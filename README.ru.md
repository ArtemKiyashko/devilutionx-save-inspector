# DevilutionX Save Inspector

[English](README.md) | **Русский**

[![CI](https://github.com/ArtemKiyashko/devilutionx-save-inspector/actions/workflows/ci.yml/badge.svg)](https://github.com/ArtemKiyashko/devilutionx-save-inspector/actions/workflows/ci.yml)

Read-only CLI для экспорта данных персонажа и тайника из файлов сохранений DevilutionX.
По умолчанию создаёт JSON; для списков предметов доступен CSV.

## Что извлекает

- Имя, класс, уровень, опыт, характеристики, HP, ману и изученные заклинания
- Экипировку, инвентарь и пояс, включая идентифицированные названия и модификаторы
- По желанию — содержимое общего тайника, сетки страниц и золото

Утилита открывает MPQ-архивы в режиме чтения и не записывает данные в сейвы или тайник.
Поддерживаются актуальные форматы персонажа DevilutionX, включая Hellfire. Старые или
изменённые модами форматы могут не распознаться.

## Требования

- Python 3.10 или новее
- StormLib

На macOS установите StormLib через Homebrew:

```sh
brew install stormlib
```

В Linux нужна совместимая динамическая библиотека StormLib, доступная системному
загрузчику. Windows пока не поддерживается.

## Установка

Установить актуальную версию прямо из GitHub:

```sh
python3 -m pip install git+https://github.com/ArtemKiyashko/devilutionx-save-inspector.git
```

Или клонировать репозиторий и установить локально:

```sh
git clone https://github.com/ArtemKiyashko/devilutionx-save-inspector.git
cd devilutionx-save-inspector
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

## Использование

Просмотреть персонажа. Если рядом есть `stash.hsv`, тайник добавится автоматически:

```sh
devxsave "$HOME/Library/Application Support/diasurgical/devilution/single_0.hsv"
```

Сохранить результат в JSON или CSV:

```sh
devxsave single_0.hsv --format json --output character.json
devxsave single_0.hsv --format csv --output items.csv
```

В CSV будет по строке на предмет из экипировки, инвентаря, пояса или тайника. JSON
содержит данные персонажа, список заклинаний, описание предметов и сетки страниц тайника.
Управлять чтением тайника можно через `--stash PATH`, `--stash` (обязательный
автопоиск) или `--no-stash`.

```sh
devxsave --help
devxsave --version
```

## Разработка

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
ruff check .
python -m build
```

## Релизы

Отправьте тег версии, например `v0.1.0`. GitHub Actions запустит тесты, соберёт wheel
и исходный архив и приложит их к GitHub Release.
