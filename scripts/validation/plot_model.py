import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shared.settings import ROOT
def plot():
    published=json.loads((ROOT/"machine-learning/artifacts/published.json").read_text(encoding="utf-8"))
    source=ROOT/"machine-learning/artifacts"/published["version"]/"metrics.json"
    metrics=json.loads(source.read_text(encoding="utf-8"))
    destination=ROOT/"evidence/09-machine-learning"
    (destination/"metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    fig,ax=plt.subplots(figsize=(8,7))
    matrix=metrics["test"]["confusion_matrix"]
    im=ax.imshow(matrix,cmap="Blues")
    ax.set_xticks(range(len(metrics["labels"])),metrics["labels"],rotation=70,ha="right")
    ax.set_yticks(range(len(metrics["labels"])),metrics["labels"])
    ax.set_xlabel("Clasificación predicha")
    ax.set_ylabel("Clasificación real")
    ax.set_title("Matriz de confusión · conjunto de prueba reservado")
    fig.colorbar(im,ax=ax)
    fig.tight_layout()
    fig.savefig(destination/"confusion_matrix.png",dpi=150)
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,5))
    keys=["accuracy","precision_macro","recall_macro","f1_macro"]
    locations=range(len(keys))
    ax.bar([x-.18 for x in locations],[metrics["baseline"][k] for k in keys],.36,label="Dummy")
    ax.bar([x+.18 for x in locations],[metrics["test"][k] for k in keys],.36,label=metrics["algorithm"])
    ax.set_xticks(list(locations),keys)
    ax.set_ylim(0,1)
    ax.legend()
    ax.set_title("Evaluación final · prueba reservada")
    fig.tight_layout()
    fig.savefig(destination/"baseline_comparison.png",dpi=150)
    plt.close(fig)
if __name__=="__main__":
    plot()

