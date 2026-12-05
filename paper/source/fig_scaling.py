import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 7.5, "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False})
S = json.load(open("/home/claude/work/proj/backend/eval_results/extra_scaling.json"))["scaling"]
sizes = sorted(S, key=int)
styles = [("rag_all_tfidf", "Naive RAG, all email (TF-IDF)", "#8c8c8c", "s", ":"), ("rag_all_hybrid_ranked", "All email, hybrid + ranking", "#c8661a", "^", "--"),
          ("metadata_filter", "Metadata filter (post-filter)", "#17695d", "D", "-."), ("full", "Full system", "#1f3b73", "o", "-")]
fig, ax = plt.subplots(figsize=(3.45, 2.25), dpi=300)
for key, lab, col, mk, ls in styles:
    m = [S[n]["systems"][key]["ndcg@5"]["mean"] for n in sizes]
    lo = [S[n]["systems"][key]["ndcg@5"]["lo"] for n in sizes]; hi = [S[n]["systems"][key]["ndcg@5"]["hi"] for n in sizes]
    ax.errorbar(range(len(sizes)), m, yerr=[[a - b for a, b in zip(m, lo)], [b - a for a, b in zip(m, hi)]], color=col, marker=mk, ms=3.6, lw=1.1, ls=ls, capsize=1.6, label=lab)
ax.set_xticks(range(len(sizes))); ax.set_xticklabels([f"{n}\n({S[n]['total_emails']:,} emails\nover 3 runs)" for n in sizes], fontsize=6.4)
ax.set_xlabel("Emails per context"); ax.set_ylabel("nDCG@5 (95% CI)"); ax.set_ylim(0, 1.12); ax.set_xlim(-0.2, len(sizes) - 0.8)
ax.legend(fontsize=5.8, frameon=False, loc="upper right", bbox_to_anchor=(1.02, 1.04))
fig.savefig("fig/fig3_scaling.png", bbox_inches="tight", pad_inches=0.03)
