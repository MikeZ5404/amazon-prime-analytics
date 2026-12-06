import csv
import hashlib
import json
from datetime import datetime, timezone
from shared.settings import RAW, ROOT, COLUMNS
from shared.io import write_json

def inspect_source(path=RAW):
    if not path.is_file():
        raise FileNotFoundError(f"Dataset original ausente: {path}")
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"Esquema inesperado: {reader.fieldnames}")
        rows = list(reader)
    if not rows or any(None in row for row in rows):
        raise ValueError("CSV vacío o filas con columnas excedentes")
    result = {
        "source": "https://www.kaggle.com/datasets/shivamb/amazon-prime-movies-and-tv-shows",
        "author": "shivamb", "historical_catalog": True,
        "redistribution": "Pendiente de verificar licencia; excluido del ZIP por defecto.",
        "rows": len(rows), "columns": COLUMNS, "bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "captured_at": datetime.now(timezone.utc).isoformat(),
    }
    license_file = ROOT / "data/metadata/kaggle_license.json"
    if license_file.is_file():
        license_data = json.loads(license_file.read_text(encoding="utf-8"))
        result["license"] = license_data.get("license")
        if result["license"] == "CC0: Public Domain":
            result["redistribution"] = "CC0 confirmado mediante API pública de Kaggle; conservar atribución de procedencia."
    (ROOT / "data/metadata").mkdir(parents=True, exist_ok=True)
    write_json(ROOT / "data/metadata/source.json",result)
    return result

if __name__ == "__main__":
    print(json.dumps(inspect_source(), indent=2))

