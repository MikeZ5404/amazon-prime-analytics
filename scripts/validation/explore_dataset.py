import json
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shared.settings import RAW, ROOT
from etl.src.ingestion import inspect_source

def explore():
    metadata = inspect_source()
    frame = pd.read_csv(RAW)
    destination = ROOT / "evidence/01-dataset"
    destination.mkdir(parents=True, exist_ok=True)
    result = dict(metadata, types=frame.dtypes.astype(str).to_dict(),
                  nulls=frame.isna().sum().to_dict(), duplicate_rows=int(frame.duplicated().sum()),
                  duplicate_ids=int(frame.show_id.duplicated().sum()))
    for field in ["type","release_year","rating","listed_in","country","duration"]:
        series = frame[field].dropna().astype(str)
        if field in ["listed_in","country"]:
            series = series.str.split(",").explode().str.strip()
        counts = series.value_counts()
        result[field] = {str(k): int(v) for k,v in counts.items()}
        counts.rename_axis(field).reset_index(name="total").to_csv(destination / f"{field}.csv", index=False)
        if field in ["type","rating","listed_in","country","release_year"]:
            fig, ax = plt.subplots(figsize=(9,5))
            counts.head(15).sort_values().plot.barh(ax=ax, color="#159bc1")
            detail=" · 15 más frecuentes" if len(counts)>15 else ""
            ax.set_title(f"Catálogo histórico · {field}{detail}")
            ax.set_xlabel({"listed_in":"Relaciones título–género","country":"Relaciones título–país"}.get(field,"Cantidad de títulos"))
            fig.tight_layout()
            fig.savefig(destination / f"{field}.png", dpi=150)
            plt.close(fig)
    (destination / "profile.json").write_text(json.dumps(result, indent=2, default=int), encoding="utf-8")
    print(json.dumps({k:result[k] for k in ["rows","bytes","sha256","nulls","duplicate_ids"]}, default=int))
    return result

if __name__ == "__main__":
    explore()

