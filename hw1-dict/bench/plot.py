
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(D, "results.csv"))))
W = [("random", "А. Случайные"), ("sorted", "Б. Отсортированные"),
     ("collisions", "В. Коллизии")]
I = [("hash", "хеш (цепочки)"), ("bst", "BST"), ("tree", "красно-чёрное")]
COL = {"hash": "tab:blue", "bst": "tab:red", "tree": "tab:green"}

fig, axs = plt.subplots(3, 3, figsize=(14, 11))
for r, (impl, il) in enumerate(I):
    for c, (wl, wlab) in enumerate(W):
        ax = axs[r][c]
        pts = [x for x in rows if x["impl"] == impl and x["workload"] == wl]
        ok = [x for x in pts if x["status"] == "ok"]
        n = [int(x["n"]) for x in ok]
        m = [float(x["median"]) for x in ok]
        ax.plot(n, m, "o-", color=COL[impl])
        ax.fill_between(n, [float(x["q1"]) for x in ok],
                        [float(x["q3"]) for x in ok], alpha=.3, color=COL[impl])
        for x in pts:
            if x["status"] == "TIMEOUT":
                ax.axvline(int(x["n"]), ls="--", color="k")
                ax.annotate("> 10 с, прервано", (int(x["n"]), ax.get_ylim()[1]),
                            rotation=90, va="top", ha="right", fontsize=8)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_title(f"{il} / {wlab}", fontsize=10)
        ax.set_xlabel("n"); ax.set_ylabel("время, с"); ax.grid(True, alpha=.3)
plt.tight_layout()
plt.savefig(os.path.join(D, "graphs_3x3.png"), dpi=110)

fig, axs = plt.subplots(1, 3, figsize=(15, 4.5))
for c, (wl, wlab) in enumerate(W):
    for impl, il in I:
        ok = [x for x in rows if x["impl"] == impl and x["workload"] == wl
              and x["status"] == "ok"]
        axs[c].plot([int(x["n"]) for x in ok], [float(x["median"]) for x in ok],
                    "o-", label=il, color=COL[impl])
    axs[c].set_xscale("log"); axs[c].set_yscale("log")
    axs[c].set_title(wlab); axs[c].set_xlabel("n"); axs[c].grid(True, alpha=.3)
axs[0].set_ylabel("время, с"); axs[0].legend()
plt.tight_layout()
plt.savefig(os.path.join(D, "graphs_by_workload.png"), dpi=110)
