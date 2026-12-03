"""
Figura s_relevo: (a) relevo aproximado (MDT do GLO-30) com a cobertura ITM da configuração Boa Vista + 6 de borda;
(b) dois perfis de enlace com a linha de visada e a 1.ª zona de Fresnel.
Requer DEM_DIR (blocos Copernicus GLO-30), itm_joinville.json e cobertura_itm.json.
"""
import json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from pyproj import Transformer
from statistics import NormalDist
import relevo_itm as R
import locale
for _l in ("pt_BR.UTF-8", "Portuguese_Brazil.1252"):
    try: locale.setlocale(locale.LC_NUMERIC, _l); break
    except locale.Error: pass

AQUI = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(AQUI, "joinville_geo.json"), encoding="utf-8"))
I = json.load(open(os.path.join(AQUI, "itm_joinville.json"), encoding="utf-8"))
CB = json.load(open(os.path.join(AQUI, "cobertura_itm.json"), encoding="utf-8"))
ox, oy = G["origem_utm"]
tr = Transformer.from_crs("EPSG:31982", "EPSG:4326", always_xy=True)
mdt = R.DEM(R.DEM_DIR, abertura=R.ABERTURA)
PHI = NormalDist().cdf

C1, C2, C3, INK, INK2 = "#2a78d6", "#eb6834", "#1baf7a", "#0b0b0b", "#52514e"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8.5, "axes.grid": False,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42,
                     "axes.formatter.use_locale": True, "axes.edgecolor": INK2})
fig = plt.figure(figsize=(7.0, 3.9))
a = fig.add_axes([0.06, 0.12, 0.42, 0.80]); b1 = fig.add_axes([0.57, 0.58, 0.41, 0.34]); b2 = fig.add_axes([0.57, 0.12, 0.41, 0.34])

# (a) relevo sombreado
xs = np.linspace(-20, 14, 260); ys = np.linspace(-12, 21, 250)
X, Y = np.meshgrid(xs, ys)
lon, lat = tr.transform(ox + X.ravel() * 1000, oy + Y.ravel() * 1000)
Z = np.array([mdt(lo, la) for lo, la in zip(lon, lat)]).reshape(X.shape)
ls = LightSource(azdeg=315, altdeg=40)
from matplotlib.colors import LinearSegmentedColormap
relevo = LinearSegmentedColormap.from_list("relevo", ["#f4f1e8", "#ddd2b6", "#b49c74", "#7d6448", "#5a4632"])
rgb = ls.shade(np.clip(Z, 0, 1200), cmap=relevo, vert_exag=2, blend_mode="soft", vmin=0, vmax=1300)
a.imshow(rgb, extent=(xs[0], xs[-1], ys[0], ys[-1]), origin="lower", interpolation="bilinear")
for p in G["baia"]:
    bx, by = zip(*p["p"]); a.fill(bx, by, color="#bcd6ee", lw=0, zorder=2)
cs = a.contour(X, Y, Z, levels=[200, 500, 1000], colors="#4a4a4a", linewidths=0.35, alpha=0.6)
a.clabel(cs, fmt=lambda v: f"{v:.0f} m", fontsize=5.5, inline=True)
cfg = CB["itm_mdt|Prefeitura@20"]; gws = ["Prefeitura@20"] + [s + "@8" for s in cfg["borda"]]
budget = 20 + 2 + 5 - 2 + 132
for i, e in enumerate(G["estacoes"]):
    p = max(PHI((budget - I["L"]["mdt"][g][i]) / 8) for g in gws)
    a.plot(*e["xy"], "o", ms=4.5, color=C3 if p >= 0.95 else C2, markeredgecolor="white", markeredgewidth=0.5, zorder=4)
for g in gws[1:]:
    s = I["sitios"][g]; a.plot(s["x"], s["y"], "^", ms=6.5, color=C1, markeredgecolor="white", zorder=5)
a.plot(0, 0, "s", ms=6.5, color=C2, markeredgecolor="white", zorder=6)
t = I["sitios"]["Torre CELESC@30"]; a.plot(t["x"], t["y"], "D", ms=4.5, color=INK, markerfacecolor="none", zorder=6)
a.text(t["x"] - 0.4, t["y"] + 1.2, "Mirante (futuro)", fontsize=6, color=INK2, ha="right")
a.plot([], [], "o", color=C3, label="coberta (ITM)"); a.plot([], [], "o", color=C2, label="descoberta")
a.plot([], [], "^", color=C1, label="gateway de borda"); a.plot([], [], "s", color=C2, label="central, Prefeitura")
a.plot([], [], "D", color=INK, markerfacecolor="none", label="Mirante do Boa Vista")
a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=3, fontsize=6.3, handletextpad=0.3, columnspacing=0.8)
a.set_xlim(xs[0], xs[-1]); a.set_ylim(ys[0], ys[-1]); a.set_aspect("equal")
a.set_xlabel("x (km)", labelpad=1); a.set_ylabel("y (km)", labelpad=1)
a.text(-0.13, 1.02, "(a)", transform=a.transAxes, fontweight="bold")

# (b) perfis
def perfil(site, nome_est, ax, rot):
    s = I["sitios"][site]; e = next(e for e in G["estacoes"] if e["nome"] == nome_est); i = G["estacoes"].index(e)
    gx, gy, ex, ey = ox + s["x"] * 1000, oy + s["y"] * 1000, ox + e["xy"][0] * 1000, oy + e["xy"][1] * 1000
    D = math.hypot(ex - gx, ey - gy); n = int(D / 30)
    d = np.linspace(0, D, n + 1)
    z = np.array([mdt(*tr.transform(gx + (ex - gx) * k / n, gy + (ey - gy) * k / n)) for k in range(n + 1)])
    bulge = d * (D - d) / (2 * 4 / 3 * 6371e3)
    zt = z + bulge
    za, zb = z[0] + s["hb"], z[-1] + R.HM
    linha = za + (zb - za) * d / D
    lam = 3e8 / 915e6; r1 = np.sqrt(lam * d * (D - d) / D)
    ax.fill_between(d / 1000, zt.min() - 20, zt, color="#c9b99a", lw=0)
    ax.plot(d / 1000, linha, color=INK, lw=0.8)
    ax.fill_between(d / 1000, linha - 0.6 * r1, linha + 0.6 * r1, color=C1, alpha=0.18, lw=0)
    ax.plot([0, 0], [z[0], za], color=C2, lw=1.5); ax.plot([D / 1000] * 2, [z[-1], zb], color=C3, lw=1.5)
    L, Lh = I["L"]["mdt"][site][i], None
    ax.set_xlim(0, D / 1000); ax.set_ylim(min(zt.min(), 0) - 10, max(zt.max(), za) * 1.08 + 10)
    ax.set_ylabel("cota (m)", labelpad=1); ax.text(0.01, 0.96, f"{rot}\nITM: {L:.0f} dB", transform=ax.transAxes, va="top", fontsize=6.8)
    return ax
perfil("Prefeitura@20", "Vertente Leste-2", b1, "Prefeitura (20 m) → Vertente Leste-2")
perfil("Torre CELESC@30", "Cubatão-3", b2, "Mirante, futuro (30 m) → Cubatão-3")
b2.set_xlabel("distância (km)", labelpad=1)
b1.text(-0.12, 1.04, "(b)", transform=b1.transAxes, fontweight="bold")
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(AQUI, "..", "figuras", "s_relevo." + ext), dpi=170, bbox_inches="tight")
print("ok")
