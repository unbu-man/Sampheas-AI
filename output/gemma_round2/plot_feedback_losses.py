"""Plot actual optimizer and validation losses saved by the feedback training run."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

root = Path(__file__).resolve().parent
result = json.loads((root / "feedback-results.json").read_text(encoding="utf-8"))
training = [(row["step"],row["train_loss"]) for row in result["history"] if "train_loss" in row]
validation = [(row["step"],row["validation_loss"]) for row in result["history"] if "validation_loss" in row]
if not training or not validation:
    raise SystemExit("The run has not recorded both training and validation loss.")

plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"text.color":"#18324e","axes.labelcolor":"#36506d"})
fig, ax = plt.subplots(figsize=(9,5.2))
fig.patch.set_facecolor("#f2f6fa")
ax.set_facecolor("#ffffff")
fig.subplots_adjust(left=.10,right=.96,bottom=.17,top=.79)
fig.text(.10,.93,"Gemma 4 E4B behavioral feedback",fontsize=20,fontweight="bold")
fig.text(.10,.858,"Training and validation on a Colab Tesla T4",color="#49637e")
ax.plot(*zip(*training),color="#246ba6",lw=1.8,marker=".",ms=5,label="Training")
ax.plot(*zip(*validation),color="#b65024",lw=2.2,marker="o",ms=6,label="Validation")
if "selected_step" in result:
    selected=result["selected_step"]
    loss=next(y for x,y in validation if x==selected)
    ax.scatter([selected],[loss],s=106,facecolors="none",edgecolors="#172f48",linewidths=1.4,
               zorder=4,label=f"Selected checkpoint (step {selected})")
ax.set_xlabel("Optimizer update")
ax.set_ylabel("Feedback token loss")
ax.grid(axis="y",color="#dfe7ef")
ax.spines[["top","right"]].set_visible(False)
ax.legend(frameon=False,loc="best")
fig.text(.10,.058,"Validation was measured on six reserved behavioral feedback examples.",fontsize=9.5,color="#49637e")
fig.savefig(root/"gemma-feedback-training-validation-loss.png",dpi=155)
