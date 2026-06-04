"""
00_download.py
--------------
Descarga el dataset Billboard Hot 100 de Kaggle.

Requisitos:
  - Tener instalado el paquete kaggle: pip install kaggle
  - Tener configuradas las credenciales de Kaggle en ~/.kaggle/kaggle.json
    (descárgalas desde https://www.kaggle.com/settings > API > Create New Token)

Uso:
  python pipeline/00_download.py
"""

import os
import sys
from pathlib import Path

RAW_DIR = Path(__file__).parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

TARGET = RAW_DIR / "charts.csv"


def download_kaggle():
    try:
        import kaggle  # noqa: F401
    except ImportError:
        print("❌ El paquete kaggle no está instalado. Ejecuta: pip install kaggle")
        sys.exit(1)

    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    if not kaggle_json.exists():
        print(
            "❌ No se encontraron credenciales de Kaggle.\n"
            "   1. Ve a https://www.kaggle.com/settings\n"
            "   2. Sección API → 'Create New Token'\n"
            "   3. Coloca el archivo kaggle.json en ~/.kaggle/kaggle.json"
        )
        sys.exit(1)

    print("⬇️  Descargando dataset Billboard Hot 100...")
    os.system(
        f"kaggle datasets download -d dhruvildave/billboard-the-hot-100-songs "
        f"--path {RAW_DIR} --unzip"
    )

    if TARGET.exists():
        size_mb = TARGET.stat().st_size / 1_048_576
        print(f"✅ Dataset descargado: {TARGET} ({size_mb:.1f} MB)")
    else:
        print("❌ No se encontró charts.csv tras la descarga. Verifica manualmente.")
        sys.exit(1)


def manual_instructions():
    print(
        "\n📋 Descarga manual:\n"
        "   1. Ve a https://www.kaggle.com/datasets/dhruvildave/billboard-the-hot-100-songs\n"
        f"  2. Descarga el archivo y colócalo en: {TARGET}\n"
    )


if __name__ == "__main__":
    if TARGET.exists():
        size_mb = TARGET.stat().st_size / 1_048_576
        print(f"✅ Dataset ya existe: {TARGET} ({size_mb:.1f} MB)")
    else:
        download_kaggle()
        manual_instructions()
