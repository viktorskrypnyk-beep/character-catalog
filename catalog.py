"""Навчальна чернетка: каталог вигаданих персонажів."""
import argparse
import json
from pathlib import Path
from dataclasses import asdict, dataclass


@dataclass
class Character:
    id: int
    name: str
    role: str
    portrait: str


class Catalog:
    def __init__(self, path):
        self.path = Path(path)
        self.refresh()

    def refresh(self):
        self.items = (
            [Character(**row) for row in json.loads(self.path.read_text(encoding="utf-8"))]
            if self.path.exists()
            else [Character(1, "Міра", "Мандрівниця", "portraits/mira.svg")]
        )

    def find(self, identifier):
        return next((item for item in self.items if item.id == identifier), None)

    def create(self, name, role, portrait=""):
        name, role, portrait = name.strip(), role.strip(), portrait.strip()
        if not name or not role:
            raise ValueError("Ім’я та роль обов’язкові.")
        self.refresh()
        item = Character(max((row.id for row in self.items), default=0) + 1,
                         name, role, portrait)
        updated = [*self.items, item]
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(json.dumps([asdict(row) for row in updated],
                                        indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temporary.replace(self.path)
        self.items = updated
        return item


def display(catalog):
    for item in catalog.items:
        print(f"{item.id}. {item.name} ({item.role})")
    if not catalog.items:
        print("Каталог порожній.")


def show(catalog, identifier):
    item = catalog.find(identifier)
    if item is None:
        raise ValueError(f"Персонажа №{identifier} не знайдено.")
    print(f"{item.id}. {item.name} ({item.role})")
    print(f"Портрет: {item.portrait or 'не зазначено'}")


def run(catalog, command, identifier=None, name=None, role=None, portrait=None):
    if command == "list":
        display(catalog)
    elif command == "refresh":
        catalog.refresh()
        display(catalog)
    elif command == "show":
        show(catalog, identifier if identifier is not None else int(input("Номер: ")))
    elif command == "create":
        name = name if name is not None else input("Ім’я: ")
        role = role if role is not None else input("Роль: ")
        portrait = portrait if portrait is not None else input("Шлях портрета (необов’язково): ")
        item = catalog.create(name, role, portrait)
        print(f"Збережено: №{item.id} {item.name}")


def main():
    parser = argparse.ArgumentParser(description="Каталог персонажів")
    parser.add_argument("--data", type=Path, default=Path(__file__).with_name("characters.json"))
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("list")
    commands.add_parser("refresh")
    commands.add_parser("show").add_argument("identifier", type=int)
    create = commands.add_parser("create")
    create.add_argument("--name")
    create.add_argument("--role")
    create.add_argument("--portrait")
    args = parser.parse_args()
    try:
        catalog = Catalog(args.data)
        if args.command:
            portrait = getattr(args, "portrait", None)
            if portrait is None and getattr(args, "name", None) is not None and getattr(args, "role", None) is not None:
                portrait = ""
            run(catalog, args.command, getattr(args, "identifier", None),
                getattr(args, "name", None), getattr(args, "role", None), portrait)
            return 0
        while True:
            command = input("list / refresh / show / create / exit: ").strip().lower()
            if command == "exit":
                return 0
            if command not in {"list", "refresh", "show", "create"}:
                print("Невідома команда.")
                continue
            try:
                run(catalog, command)
            except (ValueError, OSError) as error:
                print(f"Помилка: {error}")
    except EOFError:
        return 0 if not args.command else 1
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Помилка: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
