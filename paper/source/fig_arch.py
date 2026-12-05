import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 7, "mathtext.fontset": "stix"})
NAVY, ORANGE, GREY, LIGHT, TEAL = "#1f3b73", "#b5560f", "#444444", "#eef2f9", "#17695d"
fig, ax = plt.subplots(figsize=(7.2, 3.1), dpi=300)
ax.set_xlim(-1, 100); ax.set_ylim(0, 47); ax.axis("off")

def box(x, y, w, h, text, fc=LIGHT, ec=NAVY, fs=6.4, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.8", fc=fc, ec=ec, lw=0.9))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", linespacing=1.18)

def arrow(p, q, color=NAVY, ls="-", lw=0.9, style="-|>", rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=7, color=color, lw=lw, ls=ls, connectionstyle=f"arc3,rad={rad}"))

def line(xs, ys, color, ls="-", lw=0.9):
    ax.plot(xs, ys, color=color, ls=ls, lw=lw, solid_capstyle="butt")

w, g, y0, h = 10.6, 1.9, 27.0, 11.0
xs = [i * (w + g) for i in range(8)]
labels = ["1  Command\nanalysis\n(rules | LLM)", "2  Recipient\nand role\nresolution", "3  Scoped\nretrieval and\nranking", "4  Template\nselection",
          "5  Typed\nfact set", "6  Controlled\ngeneration\n(LLM |\nbaseline)", "7  Claim\nverification"]
for i, t in enumerate(labels):
    box(xs[i], y0, w, h, t)
box(xs[7], y0, w, h, "Draft variants\nand per-claim\nreport", fc="#fdf1e6", ec=ORANGE, bold=True)
for i in range(7):
    arrow((xs[i] + w + 0.1, y0 + h / 2), (xs[i + 1] - 0.1, y0 + h / 2))

ax.text(0.0, 44.6, "Natural-language command", fontsize=7, style="italic", ha="left")
arrow((w / 2, 44.0), (w / 2, y0 + h + 0.2))

# repair loop (above the stages)
top = y0 + h + 3.4
line([xs[7] + w / 2, xs[7] + w / 2], [y0 + h + 0.2, top], ORANGE, lw=0.8)
line([xs[7] + w / 2, xs[6] + w / 2], [top, top], ORANGE, lw=0.8)
arrow((xs[6] + w / 2, top), (xs[6] + w / 2, y0 + h + 0.2), color=ORANGE, lw=0.8)
ax.text((xs[6] + xs[7]) / 2 + w / 2, top + 0.9, "remove flagged sentence and re-verify", fontsize=6.2, color=ORANGE, ha="center", style="italic")

# facts -> verification
fy = 22.6
line([xs[4] + w / 2, xs[4] + w / 2], [y0 - 0.1, fy], GREY, ls=(0, (3, 2)), lw=0.8)
line([xs[4] + w / 2, xs[6] + w / 2], [fy, fy], GREY, ls=(0, (3, 2)), lw=0.8)
arrow((xs[6] + w / 2, fy), (xs[6] + w / 2, y0 - 0.1), color=GREY, ls=(0, (3, 2)), lw=0.8)
ax.text((xs[4] + xs[6]) / 2 + w / 2, fy + 0.8, "claims are checked against the fact set", fontsize=6.2, color=GREY, ha="center", style="italic")

# isolation boundary
cx0, cx1, cy0, cy1 = xs[1] - 1.4, xs[5] - 0.6, 0.8, 19.6
ax.add_patch(Rectangle((cx0, cy0), cx1 - cx0, cy1 - cy0, fc="#f6f6f6", ec=TEAL, lw=1.2, ls=(0, (5, 3))))
by, bh = 6.4, 10.2
box(xs[1], by, w, bh, "Contact book\nand role\nrelationships", fc="white", ec=TEAL, fs=6.2)
box(xs[2], by, w, bh, "Emails of c:\nBM25 + TF-IDF\n(+ dense), RRF", fc="white", ec=TEAL, fs=6.2)
box(xs[4], by, w, bh, "Context profile:\nsender, org.,\nformality", fc="white", ec=TEAL, fs=6.2)
ax.text((cx0 + cx1) / 2, 3.9, "Isolation boundary: ScopedRepository(c) reads only context c", fontsize=6.8, color=TEAL, fontweight="bold", ha="center")
ax.text((cx0 + cx1) / 2, 1.9, "rows of other contexts are unreachable (ScopeViolation)", fontsize=6.2, color=TEAL, ha="center", style="italic")
arrow((xs[1] + w / 2, by + bh + 0.1), (xs[1] + w / 2, y0 - 0.1), color=TEAL, lw=0.9)
arrow((xs[2] + w / 2, by + bh + 0.1), (xs[2] + w / 2, y0 - 0.1), color=TEAL, lw=0.9)
arrow((xs[4] + w * 0.2, by + bh + 0.1), (xs[4] + w * 0.2, y0 - 0.1), color=TEAL, lw=0.9)
fig.savefig("fig/fig1_architecture.png", bbox_inches="tight", pad_inches=0.03)
