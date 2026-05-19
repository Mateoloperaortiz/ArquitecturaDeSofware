"""Compila archivos gettext `.po` a `.mo` usando polib."""

from pathlib import Path

import polib


def main():
    root = Path(__file__).resolve().parents[1]
    for po_file in root.glob("locale/*/LC_MESSAGES/*.po"):
        mo_file = po_file.with_suffix(".mo")
        polib.pofile(po_file).save_as_mofile(mo_file)
        print(f"Compiled {po_file} -> {mo_file}")


if __name__ == "__main__":
    main()
