import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 7.5, "mathtext.fontset": "stix", "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.spines.top": False, "axes.spines.right": False})
R = json.load(open("/home/claude/work/proj/backend/eval_results/latest.json"))
NAVY, ORANGE, GREY, TEAL, LIGHT = "#1f3b73", "#c8661a", "#8c8c8c", "#17695d", "#b8c4dc"
W = 3.45

# ---- Fig 2: retrieval systems
S = R["retrieval"]["systems"]
order = [("2_rag_all_tfidf (no isolation)", "Naive RAG, all email\n(TF-IDF)"),
         ("2b_rag_all_hybrid+ranking (no isolation)", "All email, hybrid\n+ ranking"),
         ("3_rag_metadata_filter_only", "Metadata filter\n(post-filter)"),
         ("4b_scoped_hybrid (retrieval order, no multi-signal ranker)", "Scoped hybrid\n(retrieval order)"),
         ("4_full_system", "Full system")]
fig, (a, b) = plt.subplots(1, 2, figsize=(W, 2.25), dpi=300, gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.06}, sharey=True)
y = np.arange(len(order))[::-1]
for yi, (k, lab) in zip(y, order):
    c = S[k]["ndcg@5"]
    col = NAVY if k == "4_full_system" else LIGHT
    a.barh(yi, c["mean"], color=col, edgecolor="black", lw=0.5, height=0.62)
    a.errorbar(c["mean"], yi, xerr=[[c["mean"] - c["lo"]], [c["hi"] - c["mean"]]], color="black", capsize=1.8, lw=0.7)
    a.text(c["hi"] + 0.015, yi, f"{c['mean']:.3f}", va="center", fontsize=6.6)
    l = S[k]["leak_query"]["mean"] * 100
    b.barh(yi, l, color=ORANGE if l > 0 else TEAL, edgecolor="black", lw=0.5, height=0.62)
    b.text(l + 2, yi, f"{l:.1f}", va="center", fontsize=6.6)
a.set_yticks(y); a.set_yticklabels([lab for _, lab in order], fontsize=6.6)
a.set_xlim(0, 1.0); a.set_xticks([0, 0.25, 0.5, 0.75]); a.set_xlabel("nDCG@5 (95% CI)"); b.set_xlim(0, 125); b.set_xlabel("Queries with a leak (%)")
b.set_xticks([0, 25, 50, 75, 100]); b.tick_params(axis="y", length=0)
a.set_title("(a) Retrieval quality", fontsize=7, pad=3); b.set_title("(b) Cross-context leakage", fontsize=7, pad=3)
fig.savefig("fig/fig2_retrieval.png", bbox_inches="tight", pad_inches=0.03); plt.close(fig)

# ---- Fig 4: ablations
A = R["ablations"]
items = [("without_isolation", "isolation removed (all email)"), ("without_recipient_signal", "recipient signal"), ("without_semantic_signal", "semantic signal"),
         ("retrieval_tfidf_only", "BM25 removed (TF-IDF only)"), ("without_entity_signal", "entity signal"), ("without_thread_signal", "thread signal"),
         ("decay_linear", "decay: linear instead of exp."), ("without_temporal_signal", "temporal signal"), ("decay_none", "decay: none"),
         ("without_action_signal", "action signal"), ("retrieval_bm25_only", "TF-IDF removed (BM25 only)"), ("without_intent_signal", "intent signal")]
vals = [(lab, A[k]["delta_ndcg@5_vs_full"]) for k, lab in items]
vals.sort(key=lambda t: t[1])
fig, ax = plt.subplots(figsize=(W, 2.55), dpi=300)
yy = np.arange(len(vals))[::-1]
for yi, (lab, v) in zip(yy, vals):
    ax.barh(yi, v, color=(ORANGE if v < 0 else TEAL), edgecolor="black", lw=0.5, height=0.62)
    ax.text(v + (0.006 if v >= 0 else -0.006), yi, f"{v:+.3f}", va="center", ha="left" if v >= 0 else "right", fontsize=6.4)
ax.axvline(0, color="black", lw=0.6)
ax.set_yticks(yy); ax.set_yticklabels([l for l, _ in vals], fontsize=6.6)
ax.set_xlim(-0.34, 0.10); ax.set_xlabel(r"Change in nDCG@5 relative to the full system ($\Delta$)")
fig.savefig("fig/fig4_ablation.png", bbox_inches="tight", pad_inches=0.03); plt.close(fig)

# ---- Fig 5: weights
Wt = R["ranking_weights"]
sig = ["semantic", "intent", "entity", "temporal", "thread", "recipient", "action"]
hs = [Wt["hand_set"]["weights"][s] for s in sig]; ln = [Wt["learned"]["mean_weights"][s] for s in sig]
fig, ax = plt.subplots(figsize=(W, 1.9), dpi=300)
x = np.arange(len(sig)); bw = 0.38
ax.bar(x - bw / 2, hs, bw, color=LIGHT, edgecolor="black", lw=0.5, label="Hand-set")
ax.bar(x + bw / 2, ln, bw, color=NAVY, edgecolor="black", lw=0.5, label="Learned (mean of 3 seeds)")
ax.set_xticks(x); ax.set_xticklabels(sig, fontsize=6.6); ax.set_ylabel("Normalised weight")
ax.legend(fontsize=6.4, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
fig.savefig("fig/fig5_weights.png", bbox_inches="tight", pad_inches=0.03); plt.close(fig)

# ---- Fig 6: verification recall by error type (pooled over the three stored runs)
RAW = json.load(open("/home/claude/work/proj/backend/eval_results/extra_suites_raw.json"))["suites_raw"]
vs = [RAW[k]["verification"] for k in sorted(RAW)]
def pooled(kind, key):
    n = sum(v["per_error_type"][kind]["n"] for v in vs)
    return sum(v["per_error_type"][kind][key] for v in vs) / n
types = [("wrong_date", "wrong\ndate"), ("wrong_number", "wrong\nnumber"), ("wrong_amount", "wrong\namount"), ("wrong_recipient", "wrong\ngreeting"),
         ("invented_amount", "invented\namount"), ("invented_name", "invented\nname"), ("invented_commitment", "invented\ncommitment")]
fig, ax = plt.subplots(figsize=(W, 2.0), dpi=300)
x = np.arange(len(types)); bw = 0.38
ax.bar(x - bw / 2, [pooled(k, "legacy_detected") for k, _ in types], bw, color=LIGHT, edgecolor="black", lw=0.5, label="Previous rule")
ax.bar(x + bw / 2, [pooled(k, "detected") for k, _ in types], bw, color=NAVY, edgecolor="black", lw=0.5, label="This verifier")
ax.set_xticks(x); ax.set_xticklabels([t for _, t in types], fontsize=6.0); ax.set_ylabel("Recall"); ax.set_ylim(0, 1.18)
ax.legend(fontsize=6.4, frameon=False, ncol=2, loc="upper center")
fig.savefig("fig/fig6_verifier.png", bbox_inches="tight", pad_inches=0.03)
print("ok")
