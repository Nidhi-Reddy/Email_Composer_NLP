import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"mathtext.fontset": "stix", "font.family": "STIXGeneral"})
EQ = {
 "e1": r"$\mathrm{Read}(q)\subseteq\mathcal{D}_{c(q)}=\left(E_{c(q)},\,K_{c(q)},\,R_{c(q)},\,P_{c(q)}\right)$",
 "e2": r"$L=\frac{1}{|Q|}\sum_{q\in Q}\mathbb{1}\!\left[\,\mathrm{top}_{k}(q)\cap\left(E\setminus E_{c(q)}\right)\neq\emptyset\,\right]$",
 "e3": r"$\mathrm{rrf}(d)=\frac{k_0+1}{|\mathcal{R}|}\sum_{r\in\mathcal{R}_d}\frac{1}{k_0+\mathrm{rank}_r(d)}$",
 "e4": r"$s(d)=\frac{\sum_{i\in I(d)}w_i\,x_i(d)}{\sum_{i\in I(d)}w_i}$",
 "e5": r"$x_{\mathrm{temp}}(d)=2^{-a(d)/h}$",
 "e6": r"$V(y)=\frac{n_{\mathrm{sup}}}{n_{\mathrm{sup}}+n_{\mathrm{uns}}+n_{\mathrm{con}}}$",
 "e7": r"$\mathrm{DCG@}k=\sum_{i=1}^{k}\frac{2^{g_i}-1}{\log_2(i+1)}$",
 "e8": r"$w_i=\frac{\max(0,\beta_i)}{\sum_{j}\max(0,\beta_j)}$",
}
import json
meta = {}
for k, t in EQ.items():
    fig = plt.figure(figsize=(3.2, 0.6), dpi=600)
    fig.text(0.5, 0.5, t, fontsize=10.5, ha="center", va="center")
    fig.savefig(f"eq/{k}.png", bbox_inches="tight", pad_inches=0.02, transparent=False, facecolor="white")
    plt.close(fig)
    from PIL import Image
    im = Image.open(f"eq/{k}.png"); meta[k] = [im.width / 600 * 96, im.height / 600 * 96]
json.dump(meta, open("eq/meta.json", "w"))
print(meta)
