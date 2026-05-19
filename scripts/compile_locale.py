#!/usr/bin/env python3
"""Compila los catálogos gettext .po a .mo usando polib.

Reemplaza al comando msgfmt (que requiere instalar gettext en el sistema operativo).
Se ejecuta desde los entrypoints de Docker antes de levantar Django/Flask.
"""

from __future__ import annotations

import sys
from pathlib import Path

import polib

ROOT = Path(__file__).resolve().parent.parent
LOCALE_DIR = ROOT / "locale"


def compile_locale_dir(locale_dir: Path) -> int:
    if not locale_dir.exists():
        print(f"[compile_locale] No existe {locale_dir}, no hay nada que compilar.")
        return 0
    count = 0
    for po_path in locale_dir.rglob("*.po"):
        mo_path = po_path.with_suffix(".mo")
        try:
            po = polib.pofile(str(po_path))
            po.save_as_mofile(str(mo_path))
            print(f"[compile_locale] {po_path.relative_to(ROOT)} -> {mo_path.name}")
            count += 1
        except Exception as exc:
            print(f"[compile_locale] ERROR compilando {po_path}: {exc}", file=sys.stderr)
    return count


def main() -> int:
    total = compile_locale_dir(LOCALE_DIR)
    print(f"[compile_locale] {total} catálogos compilados.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
