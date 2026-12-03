"""
Figuras da versão 3: s_propagacao (E10, E11, E13) e s_morris (E12).
Lê resultados_e10.json, resultados_e11.json, resultados_e13.json e resultados_e12.json.
"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import locale
for _l in ("pt_BR.UTF-8", "Portuguese_Brazil.1252"):
    try: locale.setlocale(locale.LC_NUMERIC, _l); break
    except locale.Error: pass

AQUI = os.path.dirname(os.path.abspath(__file__)); FIG = os.path.join(AQUI, "..", "figuras")
ler = lambda e: json.load(open(os.path.join(AQUI, f"resultados_{e}.json"), encoding="utf-8"))[e.upper()]
C1, C2, C3, C4, INK, INK2, GRID = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8.5, "axes.grid": True,
                     "grid.color": GRID, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "pdf.fonttype": 42, "axes.formatter.use_locale": True, "axes.edgecolor": INK2, "axes.axisbelow": True})
COR = {"prefeitura": C2, "boavista": C1}; ROT = {"prefeitura": "Prefeitura", "boavista": "Boa Vista"}
MOD = {"hata": "Hata", "itm_mdt": "ITM (MDT)", "itm_mdt_p2108": "ITM + P.2108", "itm_mds": "ITM (MDS)"}
E10, E11, E13 = ler("e10"), ler("e11"), ler("e13")

MK = {"hata": "o", "itm_mdt": "s", "itm_mdt_p2108": "^", "itm_mds": "D"}
fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.1, 2.9), gridspec_kw={"width_ratios": [1.1, 1, 1.1]})
pt = dict(ms=5.5, markeredgecolor="white", markeredgewidth=0.6, zorder=3)
# (a) E10: entrega por modelo de propagação (pontos; o eixo não começa em zero)
mods = ["hata", "itm_mdt", "itm_mdt_p2108", "itm_mds"]
for j, cen in enumerate(["prefeitura", "boavista"]):
    for i, m in enumerate(mods):
        y = 100 * next(r for r in E10 if r["central"] == cen and r["prop"] == m)["der"]["m"]
        a.plot(i + (j - 0.5) * 0.28, y, marker=MK[m], color=COR[cen], ls="none", **pt)
a.set_xticks(range(len(mods))); a.set_xticklabels([MOD[m].replace(" + ", "\n+ ").replace(" (", "\n(") for m in mods], fontsize=6.8)
a.set_xlim(-0.6, 3.6)
# (b) E11: entrega × perda de entrada nos prédios de borda
pens = [0, 14.3, 18.5]
for cen in ["prefeitura", "boavista"]:
    for prop, ls in [("hata", "-"), ("itm_mdt", "--")]:
        rs = {r["penBorda"]: r for r in E11 if r["central"] == cen and r["prop"] == prop}
        b.plot(range(3), [100 * rs[p]["der"]["m"] for p in pens], ls=ls, lw=1.4, marker=MK[prop], color=COR[cen], **pt)
b.set_xticks(range(3)); b.set_xticklabels(["externa", "14,3", "18,5"]); b.set_xlim(-0.3, 2.3)
b.set_xlabel("Perda de entrada na borda (dB)")
# (c) E13: ganho da antena (central / borda), borda interna 14,3 dB, diagrama vertical
combos = [(5, 5), (5, 8), (8, 5), (8, 8)]
for cen in ["prefeitura", "boavista"]:
    for prop, off in [("hata", -0.12), ("itm_mdt", 0.12)]:
        ys = [100 * next(r for r in E13 if r["central"] == cen and r["prop"] == prop and r["GgC"] == gc and r["GgB"] == gb)["der"]["m"] for gc, gb in combos]
        c.plot([i + off for i in range(4)], ys, ls="none", marker=MK[prop], color=COR[cen], **pt)
c.set_xticks(range(4)); c.set_xticklabels([f"{gc} / {gb}" for gc, gb in combos]); c.set_xlabel("Ganho central / borda (dBi)")
for ax, rot in zip((a, b, c), ("(a)", "(b)", "(c)")):
    ax.axhline(95, color=INK2, lw=0.7, ls="--"); ax.set_ylim(68, 100); ax.text(-0.2, 1.03, rot, transform=ax.transAxes, fontweight="bold")
a.set_ylabel("Entrega em evento (%)"); a.text(3.55, 95.5, "meta 95\u2009%", ha="right", va="bottom", fontsize=6.5, color=INK2)
from matplotlib.lines import Line2D
leg = [Line2D([], [], color=COR[k], lw=6, label=f"Central: {ROT[k]}") for k in ("prefeitura", "boavista")] + \
      [Line2D([], [], color=INK2, marker=MK[m], ls="none", ms=5, label=MOD[m]) for m in mods]
fig.legend(handles=leg, loc="lower center", ncol=6, fontsize=6.6, bbox_to_anchor=(0.5, -0.04), handlelength=1.2, columnspacing=1.2)
fig.tight_layout(rect=(0, 0.07, 1, 1), w_pad=1.2)
for ext in ("pdf", "png"): fig.savefig(os.path.join(FIG, "s_propagacao." + ext), dpi=170, bbox_inches="tight")
# ---------------------------------------------------------------- Morris
E12 = ler("e12"); NOME = {"sigma": "σ", "hbB": "altura borda", "hbC": "altura central", "cel": "celeridade", "pers": "persistência",
                          "penBorda": "entrada no prédio", "GgB": "ganho borda", "tp": "tempo de pico"}
fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.7))
for ax, (saida, rot, esc) in zip(axs, [("der", "Entrega em evento (pontos %)", 100), ("pa20", "Pré-alertas com ≥ 20 min (pontos %)", 100)]):
    res = E12["res"][saida]
    xs = [esc * r["muEstrela"] for r in res]; ys = [esc * r["sigma"] for r in res]
    ax.scatter(xs, ys, s=30, color=C1, edgecolor="white", linewidth=0.6, zorder=3)
    top = [i for i in sorted(range(len(res)), key=lambda i: -xs[i])[:5] if xs[i] > 0.05]
    m0 = max(max(xs), max(ys), 1e-6); usados = set(); postos = []
    for i in top:                                            # pontos quase coincidentes recebem um rótulo só
        if i in usados: continue
        grupo = [k for k in top if abs(xs[k] - xs[i]) < 0.04 * m0 and abs(ys[k] - ys[i]) < 0.04 * m0]; usados.update(grupo)
        perto = any(abs(xs[i] - px) < 0.3 * m0 and abs(ys[i] - py) < 0.08 * m0 for px, py in postos); postos.append((xs[i], ys[i]))
        ax.annotate(", ".join(NOME.get(res[k]["fator"], res[k]["fator"]) for k in grupo), (xs[i], ys[i]), xytext=(-5, 4) if perto else (5, -3), ha="right" if perto else "left",
                    textcoords="offset points", fontsize=6.5, color=INK2)
    nulos = [NOME.get(r["fator"], r["fator"]) for r, x in zip(res, xs) if x <= 0.05]
    if nulos: ax.text(0.98, 0.04, "efeito nulo: " + ", ".join(nulos), transform=ax.transAxes, ha="right", fontsize=6, color=INK2, wrap=True)
    m = max(max(xs), max(ys), 1e-6) * 1.15
    ax.plot([0, m], [0, m], color=INK2, lw=0.6, ls=":"); ax.set_xlim(0, m); ax.set_ylim(0, m)
    ax.set_xlabel("μ* (efeito médio absoluto)"); ax.set_ylabel("σ (não linearidade e interações)"); ax.set_title(rot, fontsize=8)
fig.tight_layout()
for ext in ("pdf", "png"): fig.savefig(os.path.join(FIG, "s_morris." + ext), dpi=170, bbox_inches="tight")
print("ok")
