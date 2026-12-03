"""
Cobertura da rede da primeira fase na geometria real de Joinville (mesmas fórmulas do simulador).
Gera figuras/s_joinville_cobertura.pdf e cobertura_joinville.json.
"""
import json, math, os
from statistics import NormalDist
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import locale
for _l in ("pt_BR.UTF-8", "Portuguese_Brazil.1252"):
    try: locale.setlocale(locale.LC_NUMERIC, _l); break
    except locale.Error: pass

AQUI = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(AQUI, "joinville_geo.json"), encoding="utf-8"))
PHI = NormalDist().cdf
SENS = {7: -123, 8: -126, 9: -129, 10: -132, 11: -134.5, 12: -137}
F = 915.0
def hata(d, hb, env, hm=1.5):
    d = max(d, 0.05)
    a = (1.1 * math.log10(F) - 0.7) * hm - (1.56 * math.log10(F) - 0.8)
    L = 69.55 + 26.16 * math.log10(F) - 13.82 * math.log10(hb) - a + (44.9 - 6.55 * math.log10(hb)) * math.log10(d)
    if env == "suburbano": L -= 2 * math.log10(F / 28) ** 2 + 5.4
    return L
def pcov(d, sf, hb, env, s=8.0):
    return PHI((20 + 2 + 5 - 2 - SENS[sf] - hata(d, hb, env)) / s)
E = G["estacoes"]; C = G["candidatos"]
env = lambda e: "urbano" if e["bacia"] == "CA" else "suburbano"
def ps(e, gws, sf=10):
    return sorted([pcov(math.hypot(e["xy"][0] - g[0], e["xy"][1] - g[1]), sf, g[2], env(e)) for g in gws], reverse=True)
def cobertas(gws, sf=10):
    return sum(1 for e in E if ps(e, gws, sf)[0] >= 0.95)
def guloso(base, k, h_borda, cand):
    esc = []
    def val(sel):
        v = 0
        for e in E:
            p = ps(e, base + [(c["xy"][0], c["xy"][1], h_borda) for c in sel])
            v += (p[0] >= 0.95) + 0.5 * (len(p) > 1 and p[1] >= 0.95) + 0.01 * p[0]
        return v
    for _ in range(k):
        best = max((c for c in cand if c not in esc and math.hypot(*c["xy"]) >= 1), key=lambda c: val(esc + [c]))
        esc.append(best)
    return esc

central = [(0.0, 0.0, 20.0)]
R = {}
# (a) configuração da primeira fase: central 20 m + 6 de borda a 8 m
esc6 = guloso(central, 6, 8.0, C)
gws6 = central + [(c["xy"][0], c["xy"][1], 8.0) for c in esc6]
R["fase1"] = {"sitios": [c["nome"] for c in esc6], "cobertas": cobertas(gws6),
              "fora": [e["nome"] for e in E if ps(e, gws6)[0] < 0.95]}
# (b) variações
torre = next(c for c in C if c["nome"] == "Torre CELESC")
var = {}
for nome, base, hb, k in [("Central 20 m, borda 8 m", central, 8, 6), ("Central 20 m, borda 15 m", central, 15, 6),
                          ("Central no Morro do Boa Vista (100 m), borda 8 m", [(torre["xy"][0], torre["xy"][1], 100.0)], 8, 6),
                          ("Central no Morro do Boa Vista (100 m), borda 15 m", [(torre["xy"][0], torre["xy"][1], 100.0)], 15, 6)]:
    curva = []
    for kk in range(0, 11):
        esc = guloso(base, kk, hb, C)
        curva.append(cobertas(base + [(c["xy"][0], c["xy"][1], hb) for c in esc]))
    var[nome] = curva
R["curvas"] = var
# sítios dedicados a montante (fora dos prédios municipais): pontos sobre estações descobertas
alvo = [e for e in E if e["nome"] in R["fase1"]["fora"]]
R["fora_por_bacia"] = {b: sum(1 for e in alvo if e["bacia"] == b) for b in ("CU", "PI", "CA", "VL", "VS")}
dists = {e["nome"]: round(min(math.hypot(e["xy"][0] - g[0], e["xy"][1] - g[1]) for g in gws6), 1) for e in alvo}
R["dist_fora_km"] = dists
json.dump(R, open(os.path.join(AQUI, "cobertura_joinville.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(R, ensure_ascii=False, indent=1))

# ---------------- figura
C1, C2, C3, C4, INK, INK2 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#0b0b0b", "#52514e"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8.5, "axes.grid": True,
                     "grid.color": "#e4e3df", "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "pdf.fonttype": 42, "axes.formatter.use_locale": True, "axes.edgecolor": INK2})
fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 3.7), gridspec_kw={"width_ratios": [1.15, 1]})
for p in G["baia"]:
    xs, ys = zip(*p["p"]); a.fill(xs, ys, color="#cfe3f7", lw=0)
for p in G["bacias"]:
    xs, ys = zip(*p["p"]); a.plot(xs, ys, color="#9aa9b2", lw=0.5)
for p in G["rios"]:
    xs, ys = zip(*p["p"]); a.fill(xs, ys, color="#3c86cf", lw=0)
for g in gws6:
    r = None
for e in E:
    ok = ps(e, gws6)[0] >= 0.95
    a.plot(*e["xy"], "o", ms=4.5, color=C3 if ok else C2, markeredgecolor="white", markeredgewidth=0.5, zorder=4)
for c in esc6:
    a.plot(*c["xy"], "^", ms=7, color=C1, markeredgecolor="white", zorder=5)
a.plot(0, 0, "s", ms=7, color=C2, markeredgecolor="white", zorder=5)
a.plot(*torre["xy"], "D", ms=5, color=INK, markerfacecolor="none", zorder=5)
a.text(torre["xy"][0] + 0.6, torre["xy"][1] - 0.2, "Morro do\nBoa Vista", fontsize=6.5, color=INK2, va="top")
a.plot([], [], "o", color=C3, label="estação coberta ($P \\geq 0{,}95$)"); a.plot([], [], "o", color=C2, label="estação descoberta")
a.plot([], [], "^", color=C1, label="gateway de borda (8 m)"); a.plot([], [], "s", color=C2, label="central, Prefeitura (20 m)")
a.legend(loc="upper center", fontsize=6.5, ncol=2, bbox_to_anchor=(0.5, -0.16)); a.set_aspect("equal")
a.set_xlim(-20, 14); a.set_ylim(-12, 21); a.set_xlabel("x (km)"); a.set_ylabel("y (km)")
a.text(-0.12, 1.02, "(a)", transform=a.transAxes, fontweight="bold")
for (nome, curva), cor, ls in zip(var.items(), (C2, C4, C1, C3), ("-", "--", "-.", ":")):
    b.plot(range(len(curva)), curva, color=cor, ls=ls, marker="o", ms=3.5, label=nome)
b.axhline(25, color=INK2, lw=0.7, ls=":"); b.axvline(6, color=INK2, lw=0.6, ls="--")
b.set_xlabel("Gateways de borda (escolha gulosa)"); b.set_ylabel("Estações com $P_{\\mathrm{cob}} \\geq 0{,}95$ (de 25)")
b.legend(loc="lower right", fontsize=6.5); b.set_ylim(0, 26); b.text(-0.14, 1.02, "(b)", transform=b.transAxes, fontweight="bold")
fig.tight_layout(); fig.savefig(os.path.join(AQUI, "..", "figuras", "s_joinville_cobertura.pdf"), bbox_inches="tight")
fig.savefig(os.path.join(AQUI, "..", "figuras", "s_joinville_cobertura.png"), dpi=160, bbox_inches="tight")
