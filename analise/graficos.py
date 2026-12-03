"""
Gráficos do artigo 2 a partir de resultados_lote.json (gerado por lote.js).
Uso: python graficos.py
"""
import json, os, locale
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
for _loc in ("pt_BR.UTF-8", "Portuguese_Brazil.1252", "pt-BR"):
    try:
        locale.setlocale(locale.LC_NUMERIC, _loc); break
    except locale.Error:
        pass

AQUI = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(AQUI, "..", "figuras"); os.makedirs(FIG, exist_ok=True)
R = json.load(open(os.path.join(AQUI, "resultados_lote.json"), encoding="utf-8"))
C1, C2, C3, C4, C5 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#a0479a"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8.5,
    "axes.labelsize": 8.5, "legend.fontsize": 7.5, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "lines.linewidth": 1.6, "legend.frameon": False, "pdf.fonttype": 42,
    "axes.formatter.use_locale": True})
W1, W2 = 3.45, 7.0
def salvar(fig, nome):
    fig.savefig(os.path.join(FIG, nome + ".pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(FIG, nome + ".png"), dpi=170, bbox_inches="tight"); plt.close(fig)
def rot(ax, t): ax.text(-0.14, 1.04, t, transform=ax.transAxes, fontweight="bold", color=INK)
def ecdf(ax, v, **kw):
    v = np.sort(np.asarray(v, float)); ax.plot(v, np.arange(1, len(v) + 1) / len(v), **kw)

# ---------------- S1: cenários — antecipação e latência (ECDF agrupada)
cen = [("Planejada (Prefeitura)", C1, "-"), ("Futuro: central no Mirante", "#9aa9b2", (0, (3, 1, 1, 1))), ("Chuva extrema", C3, "-."),
       ("Quedas em 2 gateways", C4, (0, (1, 1))), ("Canal único (P2P)", INK2, ":"), ("Fixa 60 min", C2, "--")]
fig, (a, b) = plt.subplots(1, 2, figsize=(W2, 2.6))
for nome, cor, ls in cen:
    e = R["E1"][nome]; nome = nome.replace("Futuro: central no Mirante", "Futuro: Mirante")
    if e["antAll"]: ecdf(a, e["antAll"], color=cor, ls=ls, label=nome)
    if e["latAll"]: ecdf(b, np.maximum(e["latAll"], 0.5), color=cor, ls=ls, label=nome)
a.axvline(20, color=INK2, lw=0.7, ls=":"); a.text(19, 0.93, "meta 20 min", fontsize=7, color=INK2, ha="right")
a.set_xlabel("Antecipação a jusante (min)"); a.set_ylabel("Fração acumulada"); a.set_xlim(-40, 200); rot(a, "(a)")
b.set_xscale("log"); b.set_xlabel("Latência mudança de nível → central (s)"); b.set_ylabel("Fração acumulada"); rot(b, "(b)")
h, l = b.get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=3, fontsize=7, bbox_to_anchor=(0.5, 1.12), handlelength=2.4)
fig.tight_layout(); salvar(fig, "s_cenarios")

# ---------------- S2: janela J × canais
fig, (a, b) = plt.subplots(1, 2, figsize=(W2, 2.5))
for C, cor, ls, mk in ((1, INK2, ":", "o"), (8, C1, "-", "s")):
    rows = [r for r in R["E2"] if r["C"] == C]; J = [r["J"] for r in rows]
    der = np.array([r["der"]["m"] for r in rows]); ic = np.array([r["der"]["ic"] for r in rows])
    a.errorbar(J, 100 * der, yerr=100 * ic, color=cor, ls=ls, marker=mk, ms=4, capsize=2, label=f"$C$ = {C}")
    b.plot(J, [r["latPool"]["p95"] for r in rows], color=cor, ls=ls, marker=mk, ms=4, label=f"$C$ = {C}")
a.axhline(95, color=INK2, lw=0.7, ls=":"); a.set_xlabel("Janela do atraso aleatório $J$ (s)"); a.set_ylabel("Entrega em evento (%)"); a.legend(loc="lower right"); rot(a, "(a)")
b.set_xlabel("Janela do atraso aleatório $J$ (s)"); b.set_ylabel("Latência P95 (s)"); b.legend(loc="upper left"); rot(b, "(b)")
fig.tight_layout(); salvar(fig, "s_janela")

# ---------------- S3: local do central × gateways de borda (geometria real)
fig, (a, b) = plt.subplots(1, 2, figsize=(W2, 2.5))
for cen_, cor, ls, nome in (("prefeitura", C2, "--", "fase 1: central na Prefeitura (20 m)"), ("boavista", C1, "-", "futuro: central no Mirante (100 m)")):
    rows = [r for r in R["E3"] if r["central"] == cen_]; nb = [r["nB"] for r in rows]
    a.errorbar(nb, [100 * r["der"]["m"] for r in rows], yerr=[100 * r["der"]["ic"] for r in rows], color=cor, ls=ls, marker="o", ms=4, capsize=2, label=nome)
    b.plot(nb, [25 - r["foraCob"]["m"] for r in rows], color=cor, ls=ls, marker="o", ms=4, label=nome)
a.axhline(95, color=INK2, lw=0.7, ls=":"); a.set_xlabel("Gateways de borda (RAK7266)"); a.set_ylabel("Entrega em evento (%)"); a.legend(loc="lower right", fontsize=7); rot(a, "(a)")
b.axhline(25, color=INK2, lw=0.7, ls=":"); b.set_xlabel("Gateways de borda (RAK7266)"); b.set_ylabel("Estações com $P_{\\mathrm{cob}} \\geq 0{,}95$"); b.set_ylim(0, 26); rot(b, "(b)")
fig.tight_layout(); salvar(fig, "s_central")

# ---------------- S4: sombreamento × correlação ; S5: falhas
fig, (a, b) = plt.subplots(1, 2, figsize=(W2, 2.5))
for som, cor, ls, nome in (("H3", C1, "-", "independente por quadro (H3)"), ("fixo", C2, "--", "fixo por enlace")):
    rows = [r for r in R["E4"] if r["sombra"] == som]
    a.errorbar([r["sigma"] for r in rows], [100 * r["der"]["m"] for r in rows], yerr=[100 * r["der"]["ic"] for r in rows],
               color=cor, ls=ls, marker="o", ms=4, capsize=2, label=nome)
a.axhline(95, color=INK2, lw=0.7, ls=":"); a.set_xlabel("Desvio do sombreamento $\\sigma$ (dB)"); a.set_ylabel("Entrega em evento (%)")
a.legend(loc="lower left", title="central na Prefeitura, 6 de borda", title_fontsize=7); rot(a, "(a)")
for modo, cor, ls, mk in (("Wi-Fi, sem LTE", C2, "--", "o"), ("Wi-Fi, com LTE", C1, "-", "s"), ("Energia, sem nobreak", INK2, ":", "^")):
    rows = [r for r in R["E5"] if r["modo"] == modo]
    b.errorbar([r["k"] for r in rows], [100 * r["der"]["m"] for r in rows], yerr=[100 * r["der"]["ic"] for r in rows],
               color=cor, ls=ls, marker=mk, ms=4, capsize=2, label=modo)
b.axhline(95, color=INK2, lw=0.7, ls=":"); b.set_xticks([0, 2, 4, 6]); b.set_xlabel("Gateways de borda em falha (de 6)"); b.set_ylabel("Entrega em evento (%)")
b.legend(loc="lower left"); rot(b, "(b)")
fig.tight_layout(); salvar(fig, "s_sombra_falhas")

# ---------------- S6: alarme falso com ondulação
fig, a = plt.subplots(figsize=(W1, 2.4))
for (nome, cor, ls, mk) in (("Sem filtro", INK2, ":", "o"), ("Só persistência", C4, "-.", "^"), ("Só histerese", C2, "--", "s"), ("Completo (artigo)", C1, "-", "D")):
    rows = [r for r in R["E6"] if r["filtro"] == nome]
    a.plot([100 * r["onda"] for r in rows], [r["transPorEst"]["m"] for r in rows], color=cor, ls=ls, marker=mk, ms=4, label=nome)
a.set_yscale("log"); a.set_xlabel("Ondulação da superfície (cm)"); a.set_ylabel("Mudanças de nível por estação")
a.legend(loc="upper left", fontsize=7)
fig.tight_layout(); salvar(fig, "s_ruido")
# ---------------- S7: maré meteorológica (E8) e tempo de retorno da chuva (E9)
fig, (a, b) = plt.subplots(1, 2, figsize=(W2, 2.4))
rows = R["E8"]; s = [100 * r["surto"] for r in rows]
a.plot(s, [r["costA1"]["m"] for r in rows], color=C4, marker="o", ms=4, label="atingem Atenção ($A \\geq 1$)")
a.plot(s, [r["costA2"]["m"] for r in rows], color=C2, marker="s", ms=4, ls="--", label="atingem Alerta ($A \\geq 2$)")
a.set_xlabel("Maré meteorológica (cm), sem cheia fluvial"); a.set_ylabel(f"Estações sob maré (de {R['E8'][0]['nCostTotal'] if 'nCostTotal' in R['E8'][0] else 12})"); a.legend(loc="upper left", fontsize=7); rot(a, "(a)")
rows = R["E9"]; T = [r["TR"] for r in rows]
b.plot(T, [r["cargaMed"]["m"] for r in rows], color=C1, marker="o", ms=4)
b.set_xscale("log"); b.set_xticks(T); b.set_xticklabels([str(x) for x in T]); b.set_xlabel("Tempo de retorno da chuva (anos), IDF de Joinville"); b.set_ylabel("Carga média por nó (mAh)"); rot(b, "(b)")
fig.tight_layout(); salvar(fig, "s_mare_tr")
print("figuras ok")
