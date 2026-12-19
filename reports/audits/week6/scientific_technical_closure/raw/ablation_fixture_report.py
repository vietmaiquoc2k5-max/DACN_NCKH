"""Exercise diagrams and uncertainty calculations on synthetic data only."""
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from src.event_eval import exact_poisson_ci

from scripts.week6.synthetic_event_ablation import run_fixture

def poisson95(count, seconds):
    if not seconds:
        return None
    return list(exact_poisson_ci(count, seconds / 3600))

def wilson95(success, count):
    if not count:
        return None
    z=1.959963984540054
    p=success/count
    d=1+z*z/count
    c=(p+z*z/(2*count))/d
    radius=z*math.sqrt(p*(1-p)/count+z*z/(4*count**2))/d
    return [max(0,c-radius),min(1,c+radius)]

out=Path(sys.argv[1])
fixture=run_fixture()
assert fixture["scope"]=="SYNTHETIC_ONLY"
assert poisson95(0,0) is None and poisson95(0,3600)[0]==0 and wilson95(0,0) is None
assert fixture["strata"]["day"]["baseline"]["far_per_hour"] is None
assert fixture["strata"]["night"]["baseline"]["event_recall"] is None
rows=fixture["kn"]
kn=[f'{r["k"]}/{r["n"]}' for r in rows]
fig,axes=plt.subplots(1,3,figsize=(11,3.7))
for ax,key,label in zip(axes,("far_per_hour","event_recall","mean_delay_sec"),("FAR / hour","Event recall","Mean delay (s)")):
    for side,title in (("baseline","Baseline"),("temporal","Temporal")):
        series=[float("nan") if row[side][key] is None else row[side][key] for row in rows]
        ax.plot(kn,series,marker="o",label=title)
    ax.set(xlabel="K/N",ylabel=label)
    ax.grid(alpha=.25)
axes[0].legend()
fig.suptitle("Synthetic fixture only")
fig.tight_layout()
fig.savefig(out/"FAR_RECALL_DELAY_FIXTURE.png",dpi=150)
plt.close(fig)
intervals=[]
for row in rows:
    for side in ("baseline","temporal"):
        m=row[side]
        neg=m["negative_observation_sec"]
        far=m["far_per_hour"]
        tp=round(m["event_recall"]) if m["event_recall"] is not None else 0
        intervals.append({"k":row["k"],"n":row["n"],"pipeline":side,
                          "far_95_exact_poisson":poisson95(round(far*neg/3600),neg) if far is not None else None,
                          "recall_95_wilson":wilson95(tp,1) if m["event_recall"] is not None else None,
                          "paired_delay_ci":None,"paired_delay_ci_status":"INSUFFICIENT_INDEPENDENT_UNITS"})
receipt={"scope":fixture["scope"],"fixture":fixture,"intervals":intervals,"numpy":np.__version__}
(out/"ABLATION_FIXTURE_RECEIPT.json").write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n",encoding="utf-8")
print("Validated synthetic FAR/Recall/Delay plot and zero-denominator CI behavior.")
