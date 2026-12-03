"""
Modelos analíticos e simulações do artigo
"Decisão de alerta na borda em redes LoRa de baixo custo para monitoramento de rios, encostas e áreas de risco".

Gera as figuras em ../figuras/*.pdf e os números citados no texto em resultados.json.
Uso:  python modelos.py
Dependências: numpy, matplotlib.
Todos os resultados são de modelo (não são medições de campo).
"""
import json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import locale
for _loc in ("pt_BR.UTF-8", "Portuguese_Brazil.1252", "pt-BR"):
    try:
        locale.setlocale(locale.LC_NUMERIC, _loc); break
    except locale.Error:
        pass

AQUI = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(AQUI, "..", "figuras")
os.makedirs(FIG, exist_ok=True)
RNG = np.random.default_rng(20261002)
R = {}  # resultados numéricos citados no texto

# ---------------------------------------------------------------- estilo
C1, C2, C3, C4 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"   # paleta categórica validada (slots 1-4)
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "lines.linewidth": 1.6, "legend.frameon": False, "pdf.fonttype": 42,
    "axes.formatter.use_locale": True,
})
W_FULL = 7.0  # polegadas: largura de duas colunas IEEE
W_COL = 3.45  # polegadas: uma coluna IEEE

def salvar(fig, nome):
    fig.savefig(os.path.join(FIG, nome + ".pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(FIG, nome + ".png"), dpi=200, bbox_inches="tight")
    plt.close(fig)

def rotulo(ax, txt):
    ax.text(-0.13, 1.18 if ax.get_legend() and ax.get_legend().get_bbox_to_anchor().y0 > 300 else 1.04, txt, transform=ax.transAxes, fontweight="bold", color=INK)

# ---------------------------------------------------------------- rádio
SENS = {7: -123.0, 8: -126.0, 9: -129.0, 10: -132.0, 11: -134.5, 12: -137.0}  # SX1276, BW 125 kHz

PL_APP, PL_OVH = 11, 13          # LoRaWAN: FRMPayload 11 B + MHDR/FHDR/FPort/MIC 13 B
PL_PHY = PL_APP + PL_OVH
C_CANAIS = 8                      # sub-banda AU915 (8 canais de 125 kHz) dos gateways SX1302/SX1303
N_EVT = 25                        # estações de nível ativas na primeira fase

def toa_ms(sf, pl=PL_PHY, bw=125e3, cr=1, n_pre=8, crc=1, ih=0):
    """Tempo no ar LoRa (formulação da Semtech)."""
    de = 1 if (sf >= 11 and bw == 125e3) else 0
    ts = (2 ** sf) / bw
    n = 8 + max(math.ceil((8 * pl - 4 * sf + 28 + 16 * crc - 20 * ih) / (4 * (sf - 2 * de))) * (cr + 4), 0)
    return ((n_pre + 4.25) + n) * ts * 1e3

R["toa_ms"] = {sf: round(toa_ms(sf), 1) for sf in SENS}

P_TX, G_NO, G_GW, L_CABO, MARGEM = 20.0, 2.0, 5.0, 2.0, 10.0
def mapl(sf):  # perda máxima admissível no percurso (dB)
    return P_TX + G_NO + G_GW - L_CABO - MARGEM - SENS[sf]

F_MHZ, HM = 915.0, 1.5
def hata(d_km, hb, amb="urbano"):
    a_hm = (1.1 * math.log10(F_MHZ) - 0.7) * HM - (1.56 * math.log10(F_MHZ) - 0.8)
    L = (69.55 + 26.16 * math.log10(F_MHZ) - 13.82 * math.log10(hb) - a_hm
         + (44.9 - 6.55 * math.log10(hb)) * np.log10(d_km))
    if amb == "suburbano":
        L = L - 2 * (math.log10(F_MHZ / 28)) ** 2 - 5.4
    return L

def weissberger(df_m):  # perda excedente por vegetação (dB)
    df_m = np.asarray(df_m, dtype=float)
    return np.where(df_m <= 0, 0.0, 1.33 * (F_MHZ / 1000) ** 0.284 * np.clip(df_m, 14, 400) ** 0.588)

def alcance_km(sf, hb, amb, lveg=0.0):
    alvo = mapl(sf) - lveg
    a = (44.9 - 6.55 * math.log10(hb))
    L1 = hata(1.0, hb, amb)  # perda a 1 km
    return 10 ** ((alvo - L1) / a)

R["mapl_db"] = {sf: mapl(sf) for sf in SENS}
R["alcance_km"] = {f"{amb}_hb{hb}": {sf: round(alcance_km(sf, hb, amb), 2) for sf in SENS}
                   for amb in ("urbano", "suburbano") for hb in (15, 30)}

# Figura: cobertura
fig, (a, b) = plt.subplots(1, 2, figsize=(W_FULL, 2.55))
sfs = list(SENS)
estilos = [("urbano", 15, C1, "-", "o"), ("urbano", 30, C1, "--", "s"),
           ("suburbano", 15, C2, "-", "o"), ("suburbano", 30, C2, "--", "s")]
for amb, hb, cor, ls, mk in estilos:
    y = [alcance_km(sf, hb, amb) for sf in sfs]
    a.plot(sfs, y, color=cor, ls=ls, marker=mk, ms=4, label=f"{amb}, $h_b$ = {hb} m")
a.set_ylim(0, 11); a.set_xlabel("Fator de espalhamento (SF)"); a.set_ylabel("Alcance máximo (km)")
a.set_xticks(sfs); a.legend(loc="lower left", ncol=2, fontsize=7, bbox_to_anchor=(0, 1.02), handlelength=2.6); rotulo(a, "(a)")
dfv = np.linspace(14, 200, 187)
for sf, cor, ls in ((7, C1, "-"), (9, C2, "--"), (12, C3, "-.")):
    y = [alcance_km(sf, 30, "suburbano", float(weissberger(x))) for x in dfv]
    b.plot(dfv, y, color=cor, ls=ls, label=f"SF{sf}")
    b.annotate(f"SF{sf}", (dfv[-1], y[-1]), xytext=(3, {7: -5, 9: 3, 12: 0}[sf]), textcoords="offset points",
               va="center", fontsize=8, color=INK)
b.set_xlabel("Profundidade de vegetação no percurso (m)"); b.set_ylabel("Alcance máximo (km)")
b.set_ylim(0, None); b.set_xlim(10, 222); rotulo(b, "(b)")
fig.tight_layout(); salvar(fig, "g_cobertura")
R["alcance_veg_km"] = {sf: {d: round(alcance_km(sf, 30, "suburbano", float(weissberger(d))), 2)
                           for d in (0, 50, 100, 200)} for sf in (7, 9, 12)}

# ---------------------------------------------------------------- colisões
def p_sucesso_analitico(n, T, J, C=1):
    """Prob. de um quadro não colidir: n nós, 1 quadro cada, início uniforme em [0, J], canal uniforme entre C."""
    if J <= 0:
        return 1.0 if n == 1 else 0.0
    return (1 - min(1.0, 2 * T / (C * J))) ** (n - 1)

def p_no_mc(n, T, J, r=1, ensaios=20000, C=1):
    """Monte Carlo: cada nó envia r cópias, início uniforme em [0, J] e canal uniforme entre C;
    sucesso se ao menos uma cópia do nó 0 não se sobrepõe a outra no mesmo canal (sem captura)."""
    ok = 0
    for _ in range(ensaios):
        t = RNG.uniform(0, J, n * r); ch = RNG.integers(0, C, n * r)
        for i in range(r):
            outros = np.ones(n * r, bool); outros[i] = False
            if not np.any(outros & (ch == ch[i]) & (np.abs(t - t[i]) < T)):
                ok += 1; break
    return ok / ensaios

Ns = np.arange(1, 51)
T7, T9 = toa_ms(7) / 1e3, toa_ms(9) / 1e3
fig, (a, b) = plt.subplots(1, 2, figsize=(W_FULL, 2.55))
for (C, J, sf, T), cor, ls, mk in zip(((1, 10, 9, T9), (8, 10, 9, T9), (8, 2, 9, T9), (8, 10, 7, T7)),
                                      (INK2, C1, C2, C3), (":", "-", "--", "-."), ("o", "s", "^", "D")):
    a.plot(Ns, [p_sucesso_analitico(n, T, J, C) for n in Ns], color=cor, ls=ls,
           label=f"SF{sf}, $C$ = {C}, $J$ = {J} s")
    nm = [5, 15, 25, 35, 50]
    a.plot(nm, [p_no_mc(n, T, J, 1, 3000, C) for n in nm], ls="none", marker=mk, ms=4, color=cor, markerfacecolor="white")
a.axhline(0.95, color=INK2, lw=0.8, ls=":"); a.axvline(N_EVT, color=INK2, lw=0.6, ls="--")
a.text(N_EVT + 0.8, 0.05, "25 estações", fontsize=7, color=INK2)
a.set_xlabel("Nós que mudam de estado no mesmo instante ($N$)"); a.set_ylabel("Prob. de entrega sem colisão")
a.set_ylim(0, 1.02); a.legend(loc="lower left", fontsize=7); rotulo(a, "(a)")
for r, cor, ls, mk in ((1, C1, "-", "o"), (2, C2, "--", "s"), (3, C3, "-.", "^")):
    nm = [5, 10, 15, 25, 35, 50]
    b.plot(nm, [p_no_mc(n, T9, 10, r, 3000, 1) for n in nm], color=cor, ls=ls, marker=mk, ms=4,
           label=f"{r} cópia" + ("s" if r > 1 else ""))
b.axhline(0.95, color=INK2, lw=0.8, ls=":")
b.set_xlabel("Nós que mudam de estado no mesmo instante ($N$)"); b.set_ylabel("Prob. de entrega do nó")
b.set_ylim(0, 1.02); b.legend(loc="lower left", title="SF9, $C$ = 1, $J$ = 10 s", title_fontsize=7, fontsize=7); rotulo(b, "(b)")
fig.tight_layout(); salvar(fig, "g_colisao")

def J_min(n, T, alvo=0.95, C=1):
    return 2 * T / (C * (1 - alvo ** (1 / (n - 1))))
N_MC = 20000
R["colisao"] = {
    "N": N_EVT, "C": C_CANAIS, "toa_SF7_ms": round(T7 * 1e3, 1), "toa_SF9_ms": round(T9 * 1e3, 1),
    "p_N25_J10_SF9_C1": round(p_sucesso_analitico(N_EVT, T9, 10, 1), 3),
    "p_N25_J10_SF9_C8": round(p_sucesso_analitico(N_EVT, T9, 10, 8), 3),
    "p_N25_J10_SF7_C8": round(p_sucesso_analitico(N_EVT, T7, 10, 8), 3),
    "p_N25_J2_SF9_C8": round(p_sucesso_analitico(N_EVT, T9, 2, 8), 3),
    "Jmin_N25_SF7_C1_s": round(J_min(N_EVT, T7, C=1), 1), "Jmin_N25_SF9_C1_s": round(J_min(N_EVT, T9, C=1), 1),
    "Jmin_N25_SF7_C8_s": round(J_min(N_EVT, T7, C=8), 1), "Jmin_N25_SF9_C8_s": round(J_min(N_EVT, T9, C=8), 1),
    "Jmin_N25_SF10_C8_s": round(J_min(N_EVT, toa_ms(10) / 1e3, C=8), 1),
    "mc_N25_J10_SF9_C8_r1": round(p_no_mc(N_EVT, T9, 10, 1, N_MC, 8), 3),
    "mc_N25_J10_SF9_C1_r1": round(p_no_mc(N_EVT, T9, 10, 1, N_MC, 1), 3),
    "mc_N25_J10_SF9_C1_r2": round(p_no_mc(N_EVT, T9, 10, 2, N_MC, 1), 3),
    "mc_N25_J10_SF9_C1_r3": round(p_no_mc(N_EVT, T9, 10, 3, N_MC, 1), 3),
}
# ---------------------------------------------------------------- redundância (desvanecimento)
p = np.linspace(0.5, 0.99, 100)
fig, a = plt.subplots(figsize=(W_COL, 2.5))
for G, r, cor, ls in ((1, 1, INK2, ":"), (2, 1, C1, "-"), (1, 3, C2, "--"), (2, 3, C3, "-.")):
    y = 1 - (1 - p) ** (G * r)
    a.plot(p, y, color=cor, ls=ls, label=f"$G$ = {G}, $r$ = {r}")
a.axhline(0.99, color=INK2, lw=0.8, ls=":")
a.set_xlabel("Taxa de entrega por enlace, $p$"); a.set_ylabel("Prob. de o alerta chegar")
a.legend(loc="lower right"); a.set_ylim(0.45, 1.005)
fig.tight_layout(); salvar(fig, "g_redundancia")
R["redundancia"] = {f"p{pp}_G{G}_r{r}": round(1 - (1 - pp) ** (G * r), 4)
                    for pp in (0.8, 0.9) for G in (1, 2) for r in (1, 3)}

# ---------------------------------------------------------------- energia
I_SONO_mA, I_ATIVO_mA, T_ATIVO_s, I_TX_mA = 0.015, 40.0, 1.0, 120.0
Q_BASC = 0.0006  # mAh por báscula sem transmissão
# LoRaWAN Classe A: RX1 em 1 s e RX2 em 2 s após o uplink.
# Rádio em recepção ~80 ms no total a 11 mA (~0,9 mA·s) + espera de 2 s em sono leve a 0,8 mA (1,6 mA·s).
Q_CLASSE_A = 2.5        # mA·s, MCU em sono leve durante a espera
Q_ESPERA_ACORDADO = 80  # mA·s adicionais se o MCU ficar ativo (40 mA) durante os 2 s de espera
def q_tx(sf=7, extra=Q_CLASSE_A):
    return (I_ATIVO_mA * T_ATIVO_s + extra + I_TX_mA * toa_ms(sf) / 1e3) / 3600
def q_dia(n_tx, sf=7, basc=0):
    return 24 * I_SONO_mA + n_tx * q_tx(sf) + basc * Q_BASC
ESTADOS = {0: 360, 1: 10, 2: 5, 3: 2}
R["q_tx_mAh"] = {7: round(q_tx(7), 4), 9: round(q_tx(9), 4), 12: round(q_tx(12), 4)}
R["consumo_dia"] = {A: {"tx": int(1440 / T), "SF7": round(q_dia(1440 / T, 7), 2), "SF9": round(q_dia(1440 / T, 9), 2)}
                    for A, T in ESTADOS.items()}

def vida_anos(E, s_mes, C=3500.0, util=0.8, sf=7, cap_anos=None, extra=Q_CLASSE_A):
    qd = lambda n: 24 * I_SONO_mA + n * q_tx(sf, extra)
    anual = (365 - E) * qd(4) + E * qd(720) + 12 * s_mes * C
    v = util * C / anual
    return min(v, cap_anos) if cap_anos else v

Es = np.arange(0, 61)
fig, a = plt.subplots(figsize=(W_COL, 2.6))
for s, cor, ls, nome in ((0.005, C1, "-", "Li-íon, 0,5 %/mês"), (0.01, C2, "--", "Li-íon, 1 %/mês"),
                         (0.02, C3, "-.", "Li-íon, 2 %/mês")):
    y = [vida_anos(E, s) for E in Es]
    a.plot(Es, y, color=cor, ls=ls, label=nome)
y = [vida_anos(E, 0.01 / 12, C=19000.0, util=0.9) for E in Es]
a.plot(Es, np.minimum(y, 10), color=C4, ls=(0, (1, 1)), lw=2, label="Li-SOCl$_2$ 19 Ah (limitado a 10 anos)")
a.axhline(4, color=INK2, lw=0.8, ls=":"); a.text(60, 4.15, "meta: 4 anos", ha="right", fontsize=8, color=INK2)
a.set_xlabel("Dias por ano em Alerta Máximo"); a.set_ylabel("Autonomia (anos)")
a.set_ylim(0, 12.5); a.legend(loc="upper right", fontsize=7, ncol=2)
fig.tight_layout(); salvar(fig, "g_autonomia")
R["vida_anos"] = {f"E{E}_s{s}": round(vida_anos(E, s), 2) for E in (0, 10, 30) for s in (0.005, 0.01, 0.02)}
R["vida_socl2_E10"] = round(vida_anos(10, 0.01 / 12, C=19000.0, util=0.9), 1)
R["classe_a"] = {"q_tx_sono_leve_mAh": round(q_tx(7), 4), "q_tx_acordado_mAh": round(q_tx(7, Q_CLASSE_A + Q_ESPERA_ACORDADO), 4),
                 "vida_sono_leve_E10_s1": round(vida_anos(10, 0.01), 2),
                 "vida_acordado_E10_s1": round(vida_anos(10, 0.01, extra=Q_CLASSE_A + Q_ESPERA_ACORDADO), 2),
                 "dia_A3_sono_leve": round(24 * I_SONO_mA + 720 * q_tx(7), 2),
                 "dia_A3_acordado": round(24 * I_SONO_mA + 720 * q_tx(7, Q_CLASSE_A + Q_ESPERA_ACORDADO), 2)}

# Pareto: política fixa vs adaptativa (s = 1 %/mês, E = 10 dias/ano)
Tfix = np.array([1, 2, 5, 10, 15, 30, 60, 120, 360])
vida_fix = [0.8 * 3500 / (365 * (24 * I_SONO_mA + 1440 / T * q_tx(7)) + 12 * 0.01 * 3500) for T in Tfix]
vida_ad = vida_anos(10, 0.01)
fig, a = plt.subplots(figsize=(W_COL, 2.6))
a.plot(Tfix * 60, vida_fix, color=C1, marker="o", ms=4, label="Período fixo $T$")
for T, v in zip(Tfix, vida_fix):
    if T in (2, 10, 60, 360):
        a.annotate(f"{T} min", (T * 60, v), xytext=((-34, -3) if T == 2 else (4, -10)), textcoords="offset points", fontsize=7, color=INK2)
a.plot([35], [vida_ad], marker="*", ms=12, color=C2, ls="none", label="Adaptativa (esta proposta)")
a.annotate("adaptativa", (35, vida_ad), xytext=(8, 2), textcoords="offset points", fontsize=8, color=INK)
a.set_xscale("log"); a.set_xlabel("Pior atraso para relatar mudança de estado (s)")
a.set_ylabel("Autonomia (anos)"); a.set_ylim(0, 5.6); a.legend(loc="upper center", fontsize=7, ncol=2, bbox_to_anchor=(0.5, 1.16))
fig.tight_layout(); salvar(fig, "g_pareto")
R["pareto"] = {"fixo_2min_anos": round(vida_fix[1], 2), "fixo_10min_anos": round(vida_fix[3], 2),
               "fixo_60min_anos": round(vida_fix[6], 2), "fixo_360min_anos": round(vida_fix[8], 2),
               "adaptativa_anos": round(vida_ad, 2)}

# ---------------------------------------------------------------- hidrograma sintético e antecipação
H, TP, K = 1.8, 3.0, 4.0           # elevação de pico (m), tempo de pico (h), forma
TAU = 45.0                         # tempo de trânsito montante -> jusante (min)
COTAS = [0.9, 1.2, 1.5]            # contatos: Atenção, Alerta, Alerta Máximo (m acima da base)
t = np.linspace(0, 8, 4801)        # horas
def hidro(th):
    x = np.clip(th, 1e-9, None) / TP
    return H * x ** K * np.exp(K * (1 - x))
h_mont = hidro(t); h_jus = hidro(t - TAU / 60)
def cruz(h, cota):
    i = np.argmax(h >= cota); return t[i] * 60  # minutos
c_mont = [cruz(h_mont, c) for c in COTAS]; c_jus = [cruz(h_jus, c) for c in COTAS]
LAT_BORDA = 35 / 60  # min: atraso aleatório até 30 s + entrega ~5 s (pior caso)
alvo = c_jus[2]                              # jusante atinge Alerta Máximo
lead_borda = alvo - (c_mont[2] + LAT_BORDA)
def lead_periodico(T, n=20000):
    fase = RNG.uniform(0, T, n)
    return alvo - (c_mont[2] + fase)
# previsão local por extrapolação da taxa (Eq. de v_k)
v12 = (COTAS[1] - COTAS[0]) / (c_mont[1] - c_mont[0])
t3_prev = c_mont[1] + (COTAS[2] - COTAS[1]) / v12
R["hidrograma"] = {
    "cruzamentos_montante_min": [round(x, 1) for x in c_mont],
    "cruzamentos_jusante_min": [round(x, 1) for x in c_jus],
    "lead_borda_min": round(lead_borda, 1),
    "lead_fixo": {T: {"medio": round(lead_periodico(T).mean(), 1),
                      "p_ge_20": round((lead_periodico(T) >= 20).mean(), 2)} for T in (10, 30, 60, 1440)},
    "v12_m_por_h": round(v12 * 60, 2),
    "t3_previsto_min": round(t3_prev, 1), "erro_previsao_t3_min": round(t3_prev - c_mont[2], 1),
}

fig, (a, b) = plt.subplots(2, 1, figsize=(W_FULL, 3.2), sharex=True, gridspec_kw={"height_ratios": [2.3, 1]})
a.plot(t * 60, h_mont, color=C1, label="Montante")
a.plot(t * 60, h_jus, color=C2, ls="--", label="Jusante")
for c, nome in zip(COTAS, ("Atenção", "Alerta", "Alerta Máximo")):
    a.axhline(c, color=INK2, lw=0.6, ls=":")
    a.text(478, c + 0.02, f"{nome} ({c:.1f} m)".replace(".", ","), ha="right", va="bottom", fontsize=7, color=INK2)
a.plot(c_mont, COTAS, ls="none", marker="o", ms=5, color=C1)
a.plot(c_jus, COTAS, ls="none", marker="s", ms=5, color=C2, markerfacecolor="white")
a.annotate("", xy=(alvo, 1.62), xytext=(c_mont[2], 1.62),
           arrowprops=dict(arrowstyle="<->", color=INK, lw=0.9))
a.text(c_mont[2] - 6, 1.62, f"antecipação ≈ {lead_borda:.0f} min", ha="right", va="center", fontsize=8, color=INK)
a.set_ylabel("Elevação do nível (m)"); a.set_ylim(0, 1.95); a.legend(loc="upper right", ncol=2)
# linha do tempo de transmissões do nó de montante
nivel = np.zeros_like(t, dtype=int)
for k, c in enumerate(COTAS):
    nivel[h_mont >= c] = k + 1
tx_ad = []; prox = 0.0; ultimo = 0
for ti, A in zip(t * 60, nivel):
    if A != ultimo or ti >= prox:
        tx_ad.append(ti); prox = ti + ESTADOS[A]; ultimo = A
tx_fix = np.arange(17, 480, 60.0)
b.vlines(tx_ad, 0.55, 0.95, color=C2, lw=0.8)
b.vlines(tx_fix, 0.05, 0.45, color=C1, lw=1.4)
b.set_yticks([0.25, 0.75]); b.set_yticklabels(["fixo 60 min", "adaptativo"])
b.set_ylim(0, 1); b.grid(False); b.set_xlabel("Tempo (min)"); b.set_xlim(0, 480)
fig.tight_layout(); salvar(fig, "g_hidrograma")
R["hidrograma"]["tx_adaptativo_8h"] = len(tx_ad); R["hidrograma"]["tx_fixo60_8h"] = len(tx_fix)

# ================================================================ ANÁLISES DE INCERTEZA (v4)
from statistics import NormalDist
PHI = NormalDist().cdf
W_COL = 3.45  # polegadas: uma coluna IEEE

def wilson(k, n, z=1.96):
    """Intervalo de confiança de Wilson (95 %) para uma proporção."""
    ph = k / n; den = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / den; m = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return round(c - m, 3), round(c + m, 3)

N_MC = 20000
R["colisao_ic95"] = {k: wilson(round(v * N_MC), N_MC) for k, v in R["colisao"].items() if k.startswith("mc_")}

# --- (1) cobertura probabilística com sombreamento log-normal
def hata_f(d_km, hb, f_mhz, amb="urbano", hm=1.5):
    a_hm = (1.1 * math.log10(f_mhz) - 0.7) * hm - (1.56 * math.log10(f_mhz) - 0.8)
    L = (69.55 + 26.16 * math.log10(f_mhz) - 13.82 * math.log10(hb) - a_hm
         + (44.9 - 6.55 * math.log10(hb)) * np.log10(d_km))
    if amb == "suburbano":
        L = L - 2 * (math.log10(f_mhz / 28)) ** 2 - 5.4
    return L

def p_cobertura(d_km, sf, sigma, hb=30, amb="suburbano"):
    orc = P_TX + G_NO + G_GW - L_CABO - SENS[sf]          # orçamento sem margem fixa
    return np.array([PHI((orc - hata_f(d, hb, F_MHZ, amb)) / sigma) for d in np.atleast_1d(d_km)])

def d_para(pc, sf, sigma, hb=30, amb="suburbano"):
    orc = P_TX + G_NO + G_GW - L_CABO - SENS[sf] - NormalDist().inv_cdf(pc) * sigma
    a = 44.9 - 6.55 * math.log10(hb)
    return 10 ** ((orc - hata_f(1.0, hb, F_MHZ, amb)) / a)

dd = np.linspace(0.3, 16, 300)
fig, a = plt.subplots(figsize=(W_COL, 2.4))
for sf, cor, ls in ((7, C1, "-"), (9, C2, "--"), (12, C3, "-.")):
    a.plot(dd, p_cobertura(dd, sf, 8), color=cor, ls=ls, label=f"SF{sf}")
    a.plot(dd, p_cobertura(dd, sf, 4), color=cor, ls=ls, lw=0.8, alpha=0.55)
a.axhline(0.95, color=INK2, lw=0.7, ls=":"); a.text(15.8, 0.955, "0,95", ha="right", va="bottom", fontsize=7, color=INK2)
a.set_xlabel("Distância ao gateway (km)"); a.set_ylabel("Prob. de cobertura")
a.set_ylim(0, 1.02); a.set_xlim(0, 16); a.legend(loc="lower left", fontsize=7, title="$\\sigma$ = 8 dB (traço fino: 4 dB)", title_fontsize=7)
fig.tight_layout(); salvar(fig, "g_cobertura_prob")
R["cobertura_prob"] = {
    "d95_sigma8_km": {sf: round(d_para(0.95, sf, 8), 2) for sf in (7, 9, 12)},
    "d90_sigma8_km": {sf: round(d_para(0.90, sf, 8), 2) for sf in (7, 9, 12)},
    "d95_sigma4_km": {sf: round(d_para(0.95, sf, 4), 2) for sf in (7, 9, 12)},
    "p_borda_margem10_sigma8": round(PHI(10 / 8), 3),
}

# --- (2) conferência externa: Bien-Aime (2025), 868 MHz, 14 dBm, gateway ~15 m (5º andar), SF7 medido 2,105 km
def alcance_generico(ptx, gt, gr, sens, f, hb, amb, margem=0.0):
    orc = ptx + gt + gr - sens - margem
    a = 44.9 - 6.55 * math.log10(hb)
    return 10 ** ((orc - hata_f(1.0, hb, f, amb)) / a)
R["conferencia_bienaime"] = {
    "modelo_urbano_km": round(alcance_generico(14, 2, 2, -123, 868, 15, "urbano"), 2),
    "modelo_suburbano_km": round(alcance_generico(14, 2, 2, -123, 868, 15, "suburbano"), 2),
    "medido_km": 2.105,
}

# --- (3) sensibilidade da autonomia (um fator por vez)
def vida_param(I_sono=0.015, Q_at=40.0 + Q_CLASSE_A, s=0.01, E=10, eta=0.8, sf=7, C=3500.0):
    qtx = (Q_at + I_TX_mA * toa_ms(sf) / 1e3) / 3600
    qd = lambda n: 24 * I_sono + n * qtx
    return eta * C / ((365 - E) * qd(4) + E * qd(720) + 12 * s * C)
base = vida_param()
fatores = [  # (rótulo, kwargs baixo, kwargs alto)
    ("Autodescarga 0,5–2 %/mês", dict(s=0.005), dict(s=0.02)),
    ("Dias em Alerta Máximo 0–30", dict(E=0), dict(E=30)),
    ("Corrente de sono 5–50 µA", dict(I_sono=0.005), dict(I_sono=0.05)),
    ("Carga ativa 20–120 mA·s", dict(Q_at=20.0), dict(Q_at=120.0)),
    ("Fração utilizável 0,7–0,9", dict(eta=0.7), dict(eta=0.9)),
    ("SF7 → SF9", dict(sf=7), dict(sf=9)),
]
tor = [(n, vida_param(**lo), vida_param(**hi)) for n, lo, hi in fatores]
tor.sort(key=lambda x: abs(x[2] - x[1]))
fig, a = plt.subplots(figsize=(W_COL, 2.4))
for i, (n, lo, hi) in enumerate(tor):
    a.barh(i, lo - base, left=base, color=C1, height=0.55)
    a.barh(i, hi - base, left=base, color=C2, height=0.55)
a.axvline(base, color=INK, lw=0.8)
a.set_yticks(range(len(tor))); a.set_yticklabels([x[0] for x in tor], fontsize=7)
a.set_xlabel("Autonomia (anos)"); a.grid(axis="y", visible=False)
a.set_ylim(-1.0, len(tor) - 0.5); a.text(base + 0.05, -0.75, f"base {base:.1f} anos".replace(".", ","), fontsize=7, color=INK2, va="center")
from matplotlib.patches import Patch
a.legend(handles=[Patch(color=C1, label="parâmetro no valor baixo"), Patch(color=C2, label="parâmetro no valor alto")],
         loc="lower center", fontsize=7, ncol=2, bbox_to_anchor=(0.35, 1.0))
fig.tight_layout(); salvar(fig, "g_tornado")
R["tornado"] = {n: [round(lo, 2), round(hi, 2)] for n, lo, hi in tor}
R["tornado_base"] = round(base, 2)

# --- (4) Monte Carlo de eventos: antecipação sob variabilidade hidrológica
N_EV = 5000
Hs = RNG.uniform(1.5, 2.6, N_EV); TPs = RNG.uniform(1.5, 4.5, N_EV); Ks = RNG.uniform(2.5, 6.0, N_EV)
TAUs = RNG.uniform(20, 70, N_EV); ATs = RNG.uniform(0.85, 1.0, N_EV)  # atenuação do pico a jusante
tt = np.linspace(0, 12, 7201)
leads = {"Adaptativa": [], "Fixa 10 min": [], "Fixa 30 min": [], "Fixa 60 min": []}
validos = 0
for Hh, tp, kk, tau, at in zip(Hs, TPs, Ks, TAUs, ATs):
    x = np.clip(tt, 1e-9, None) / tp
    hm_ = Hh * x ** kk * np.exp(kk * (1 - x))
    xj = np.clip(tt - tau / 60, 1e-9, None) / tp
    hj_ = at * Hh * xj ** kk * np.exp(kk * (1 - xj))
    if hm_.max() < 1.5 or hj_.max() < 1.5:
        continue
    validos += 1
    tm = tt[np.argmax(hm_ >= 1.5)] * 60; tj = tt[np.argmax(hj_ >= 1.5)] * 60
    leads["Adaptativa"].append(tj - tm - LAT_BORDA)
    for T in (10, 30, 60):
        leads[f"Fixa {T} min"].append(tj - tm - RNG.uniform(0, T))
fig, a = plt.subplots(figsize=(W_COL, 2.4))
for (nome, v), cor, ls in zip(leads.items(), (C2, C1, C3, INK2), ("-", "--", "-.", ":")):
    v = np.sort(v); a.plot(v, np.arange(1, len(v) + 1) / len(v), color=cor, ls=ls, label=nome)
a.axvline(20, color=INK2, lw=0.7, ls=":"); a.text(21, 0.9, "meta 20 min", fontsize=7, color=INK2)
a.set_xlabel("Antecipação a jusante (min)"); a.set_ylabel("Fração acumulada dos eventos")
a.set_xlim(-40, 80); a.legend(loc="upper left", fontsize=7)
fig.tight_layout(); salvar(fig, "g_antecipacao_mc")
R["antecipacao_mc"] = {"eventos_validos": validos}
for nome, v in leads.items():
    v = np.array(v); k = int((v >= 20).sum())
    R["antecipacao_mc"][nome] = {"mediana_min": round(float(np.median(v)), 1),
                                 "p5_min": round(float(np.percentile(v, 5)), 1),
                                 "p_ge_20": round(k / len(v), 3), "ic95": wilson(k, len(v))}

# --- (5) geometria ilustrativa: 1 gateway central (RAK7289CV2) + 6 de borda (RAK7266)
H_CENTRAL, H_BORDA = 20.0, 8.0      # alturas de antena assumidas (m) — confirmar em campo
def p_cob_gw(d_km, sf, hb, amb, sigma=8.0):
    d = np.maximum(d_km, 0.05)
    orc = P_TX + G_NO + G_GW - L_CABO - SENS[sf]
    return np.vectorize(lambda x: PHI((orc - hata_f(x, hb, F_MHZ, amb)) / sigma))(d)

def gateways(Rb):
    ang = np.deg2rad(np.arange(6) * 60 + 30)
    xy = np.vstack([[0, 0], np.c_[Rb * np.cos(ang), Rb * np.sin(ang)]])
    hb = np.array([H_CENTRAL] + [H_BORDA] * 6)
    return xy, hb

def avaliar_rede(Rb, sf, amb, n=3000, R_nos=None):
    R_nos = Rb if R_nos is None else R_nos
    rr = R_nos * np.sqrt(RNG.uniform(0, 1, n)); th = RNG.uniform(0, 2 * np.pi, n)
    nos = np.c_[rr * np.cos(th), rr * np.sin(th)]
    xy, hb = gateways(Rb)
    P = np.column_stack([p_cob_gw(np.linalg.norm(nos - g, axis=1), sf, h, amb) for g, h in zip(xy, hb)])
    p_falha = np.prod(1 - P, axis=1)            # nenhum gateway recebe (sombreamento independente)
    g95 = (P >= 0.95).sum(axis=1)
    return nos, P, 1 - p_falha, g95

Rbs = np.arange(2, 12.5, 0.5)
fig, (a, b) = plt.subplots(1, 2, figsize=(W_FULL, 2.9))
# (a) mapa para Rb = 5 km, suburbano, SF9
RB_MAPA, SF_MAPA = 5.0, 9
nos, P, pal, g95 = avaliar_rede(RB_MAPA, SF_MAPA, "suburbano", n=25)
xy, hb = gateways(RB_MAPA)
for (gx, gy), h in zip(xy, hb):
    r95 = d_para(0.95, SF_MAPA, 8, hb=h, amb="suburbano")
    a.add_patch(plt.Circle((gx, gy), r95, fill=True, color=(C2 if h == H_CENTRAL else C1), alpha=0.08, lw=0))
    a.add_patch(plt.Circle((gx, gy), r95, fill=False, color=(C2 if h == H_CENTRAL else C1), lw=0.8, ls="--"))
a.plot(xy[1:, 0], xy[1:, 1], ls="none", marker="^", ms=7, color=C1, label="borda (RAK7266)")
a.plot([0], [0], ls="none", marker="*", ms=12, color=C2, label="central (RAK7289CV2)")
sc = a.scatter(nos[:, 0], nos[:, 1], c=np.minimum(g95, 3), cmap="Greys", vmin=-1, vmax=3, s=16, edgecolors=INK, linewidths=0.5,
               label="estação (tom: gateways com $P \\geq 0{,}95$)")
a.set_aspect("equal"); a.set_xlim(-8.5, 8.5); a.set_ylim(-8.5, 8.5)
a.set_xlabel("x (km)"); a.set_ylabel("y (km)"); a.grid(False)
a.legend(loc="upper center", bbox_to_anchor=(0.5, 1.28), fontsize=6.5, ncol=1, handletextpad=0.3); rotulo(a, "(a)")
# (b) indicadores por raio do anel
res = {}
for (sf, amb), cor, ls in zip(((7, "suburbano"), (9, "suburbano"), (9, "urbano"), (10, "urbano")), (C1, C2, C3, INK2), ("-", "--", "-.", ":")):
    f99 = []; g2 = []
    for Rb in Rbs:
        _, _, pal_, g95_ = avaliar_rede(Rb, sf, amb, n=2000)
        f99.append((pal_ >= 0.99).mean()); g2.append((g95_ >= 2).mean())
    b.plot(Rbs, f99, color=cor, ls=ls, label=f"SF{sf}, {amb}")
    res[f"SF{sf}_{amb}"] = {"f99": dict(zip([float(x) for x in Rbs], [round(v, 3) for v in f99])),
                           "g2": dict(zip([float(x) for x in Rbs], [round(v, 3) for v in g2]))}
b.axhline(0.95, color=INK2, lw=0.7, ls=":")
b.set_xlabel("Raio do anel de gateways de borda (km)"); b.set_ylabel("Estações com $P_{\\mathrm{alerta}} \\geq 0{,}99$")
b.set_ylim(0, 1.02); b.legend(loc="lower left", fontsize=7); rotulo(b, "(b)")
fig.tight_layout(); salvar(fig, "g_rede")
R["rede"] = {"H_central": H_CENTRAL, "H_borda": H_BORDA,
             "r95_km": {f"SF{sf}_{amb}_h{int(h)}": round(d_para(0.95, sf, 8, hb=h, amb=amb), 2)
                        for sf in (7, 9, 10) for amb in ("urbano", "suburbano") for h in (H_BORDA, H_CENTRAL)},
             "mapa": {"Rb": RB_MAPA, "SF": SF_MAPA, "g95_hist": np.bincount(np.minimum(g95, 4), minlength=5).tolist(),
                      "p_alerta_min": round(float(pal.min()), 4)},
             "varredura": res}

# --- (6) ToA e restrição de permanência (400 ms) com quadro LoRaWAN de 24 B
R["dwell"] = {sf: {"toa_ms": round(toa_ms(sf), 1), "cabe_400ms": toa_ms(sf) <= 400} for sf in SENS}

with open(os.path.join(AQUI, "resultados.json"), "w", encoding="utf-8") as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
print(json.dumps(R, ensure_ascii=False, indent=1))
