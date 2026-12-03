"""
Cobertura analítica da primeira fase por modelo de propagação (Hata do artigo × ITM com relevo).
Mesmas regras do simulador: P_cob = Phi((B(SF10) - L)/sigma), sigma = 8 dB, escolha gulosa de 6 gateways de borda.
Gera cobertura_itm.json.
"""
import json, math, os
from statistics import NormalDist

AQUI = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(AQUI, "joinville_geo.json"), encoding="utf-8"))
I = json.load(open(os.path.join(AQUI, "itm_joinville.json"), encoding="utf-8"))
PHI = NormalDist().cdf
SENS = {7: -123, 8: -126, 9: -129, 10: -132}
B = lambda sf: 20 + 2 + 5 - 2 - SENS[sf]
E, C = G["estacoes"], G["candidatos"]

def hata(d, hb, env, hm=1.5, f=915.0):
    d = max(d, 0.05); a = (1.1 * math.log10(f) - 0.7) * hm - (1.56 * math.log10(f) - 0.8)
    L = 69.55 + 26.16 * math.log10(f) - 13.82 * math.log10(hb) - a + (44.9 - 6.55 * math.log10(hb)) * math.log10(d)
    return L - (2 * math.log10(f / 28) ** 2 + 5.4 if env == "suburbano" else 0)

def perda(modelo, chave, i):
    s = I["sitios"][chave]
    if modelo == "hata":
        e = E[i]; hb = 100.0 if chave == "Torre CELESC@30" else s["hb"]     # Hata do artigo: 100 m efetivos no Morro do Boa Vista
        return hata(math.hypot(e["xy"][0] - s["x"], e["xy"][1] - s["y"]), hb, I["ambiente"][i])
    if modelo == "itm_mdt_p2108": return I["L"]["mdtR"][chave][i] + I["clutter_est"][i]   # P.2108 §3.1
    return I["L"]["mds" if modelo == "itm_mds" else "mdt"][chave][i]

def pc(modelo, chave, i, sf=10, sigma=8.0): return PHI((B(sf) - perda(modelo, chave, i)) / sigma)

def avaliar(modelo, central, k=6, borda_morro=False):
    cx, cy = I["sitios"][central]["x"], I["sitios"][central]["y"]
    cands = [c["nome"] + "@8" for c in C if math.hypot(c["xy"][0] - cx, c["xy"][1] - cy) >= 1 and (borda_morro or c["nome"] != "Torre CELESC")]   # Mirante só como borda futura
    def val(sel):
        v = 0
        for i in range(len(E)):
            p = sorted([pc(modelo, central, i)] + [pc(modelo, s, i) for s in sel], reverse=True)
            v += (p[0] >= 0.95) + 0.5 * (len(p) > 1 and p[1] >= 0.95) + 0.01 * p[0]
        return v
    esc = []
    for _ in range(k):
        esc.append(max((c for c in cands if c not in esc), key=lambda c: val(esc + [c])))
    gws = [central] + esc
    pmax = [max(pc(modelo, g, i) for g in gws) for i in range(len(E))]
    cob = [i for i in range(len(E)) if pmax[i] >= 0.95]
    so_central = sum(pc(modelo, central, i) >= 0.95 for i in range(len(E)))
    fora = [E[i]["nome"] for i in range(len(E)) if pmax[i] < 0.95]
    # SF mínimo por estação com P >= 0,95 (SF7..SF10)
    sfs = []
    for i in range(len(E)):
        s = next((sf for sf in (7, 8, 9, 10) if max(pc(modelo, g, i, sf) for g in gws) >= 0.95), None); sfs.append(s)
    return {"central": central, "borda": [s[:-2] for s in esc], "cobertas": len(cob), "so_central": int(so_central), "fora": fora,
            "sf_medio": round(sum(s for s in sfs if s) / max(1, sum(1 for s in sfs if s)), 2)}

R = {}
for modelo in ("hata", "itm_mdt", "itm_mdt_p2108", "itm_mds"):
    for central in ("Prefeitura@20", "Torre CELESC@30"):
        r = avaliar(modelo, central); R[f"{modelo}|{central}"] = r
        if central == "Prefeitura@20" and modelo != "hata":
            R[f"{modelo}|{central}|mirante"] = avaliar(modelo, central, borda_morro=True)
        print(f"{modelo:15s} {central:16s} central sozinha {r['so_central']:2d}/25 · com 6 de borda {r['cobertas']:2d}/25 · SF médio {r['sf_medio']} · fora: {', '.join(r['fora'])}")
json.dump(R, open(os.path.join(AQUI, "cobertura_itm.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
