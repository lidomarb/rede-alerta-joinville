import json, math, os
import numpy as np
G = os.path.dirname(os.path.abspath(__file__))

# ---------- Prefeitura por trilateração (distâncias do mapa de 2011, Plano do Cubatão p.27)
est = {  # PMGRD Anexo IX, UTM SIRGAS2000 22S
 "Unidade de Obras": (717050, 7087928, 1946.6), "Cia. Águas": (715743, 7086810, 2330.5),
 "Terminal Guanabara": (717420, 7087056, 2805.9), "FlotFlux": (714772, 7091980, 2957.7),
 "Iate Clube": (721677, 7090035, 6122.7), "CEASA": (708601, 7094644, 8751.7), "Jd. Paraíso": (717863, 7098188, 9301.3)}
P = np.array([[v[0], v[1]] for v in est.values()], float); D = np.array([v[2] for v in est.values()])
x = P.mean(0)
for _ in range(200):
    d = np.linalg.norm(P - x, axis=1); J = (x - P) / d[:, None]; r = d - D
    x = x - np.linalg.lstsq(J, r, rcond=None)[0]
res = np.linalg.norm(P - x, axis=1) - D
print("Prefeitura UTM:", x.round(0), "residuos (m):", res.round(0))
X0, Y0 = x

def km(c):
    return [round((c[0] - X0) / 1000, 3), round((c[1] - Y0) / 1000, 3)]

def simpl(ring, tol=0.15):
    out = [ring[0]]
    for p in ring[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= tol: out.append(p)
    return out

def polys(fn, tol, keyf=None, minpts=3):
    gj = json.load(open(os.path.join(G, fn), encoding="utf-8"))
    out = []
    for f in gj["features"]:
        g = f["geometry"]; props = f["properties"]
        rings = g["coordinates"] if g["type"] == "Polygon" else [r for p in g["coordinates"] for r in p]
        for r in rings:
            rr = simpl([km(c) for c in r], tol)
            if len(rr) >= minpts: out.append({"p": rr, **({"k": keyf(props)} if keyf else {})})
    return out, gj["features"][0]["properties"] if gj["features"] else {}

bac, p0 = polys("bacias.geojson", 0.12, lambda p: p.get("sigla") or p.get("SIGLA") or p.get("nome"))
print("campos bacias:", list(p0.keys()))
baia, _ = polys("baia.geojson", 0.15)
rios, _ = polys("rios10m.geojson", 0.06)
print(len(bac), len(baia), len(rios), "aneis")

# ---------- 25 estações: 8 fluviômetros em operação + 14 sugeridos (PMGRD Anexo IX, Tab. 3.2.2-1) + 3 sítios PMJ
st = [
 ("Central Flot Flux", "CA", 714772, 7091980, "operação"), ("Companhia de Águas", "CA", 715743, 7086810, "operação"),
 ("Unidade de Obras", "CA", 717050, 7087928, "operação"), ("Terminal Guanabara", "CA", 717420, 7087056, "operação"),
 ("Joinville Iate Clube", "VL", 721677, 7090035, "operação"), ("Jardim Paraíso", "CU", 717863, 7098188, "operação"),
 ("Cubatão", "CU", 708627, 7101019, "operação"), ("Arataca", "PI", 710415, 7087404, "operação"),
 ("Cachoeira-1", "CA", 713737, 7092767, "sugerida"), ("Cubatão-1", "CU", 699832, 7107053, "sugerida"),
 ("Cubatão-2", "CU", 698776, 7103128, "sugerida"), ("Cubatão-3", "CU", 701245, 7100352, "sugerida"),
 ("Cubatão-4", "CU", 703789, 7104033, "sugerida"), ("Cubatão-5", "CU", 711296, 7099198, "sugerida"),
 ("Piraí-1", "PI", 703235, 7091849, "sugerida"), ("Piraí-2", "PI", 704555, 7087513, "sugerida"),
 ("Piraí-3", "PI", 708528, 7085334, "sugerida"), ("Vertente Leste-1", "VL", 720500, 7091062, "sugerida"),
 ("Vertente Leste-2", "VL", 720216, 7093063, "sugerida"), ("Vertente Leste-3", "VL", 723151, 7097349, "sugerida"),
 ("Vertente Sul-1", "VS", 721069, 7085047, "sugerida"), ("Vertente Sul-2", "VS", 726864, 7084584, "sugerida"),
 ("Itaum", "CA", 716846, 7085513, "sítio PMJ"), ("CEASA", "PI", 708601, 7094644, "sítio PMJ"), ("Rod. do Arroz", "PI", 705279, 7086311, "sítio PMJ")]
estacoes = [{"nome": n, "bacia": b, "xy": km((x_, y_)), "status": s} for n, b, x_, y_, s in st]
# sítios municipais candidatos a gateway de borda (estações PMJ automáticas e repetidora; PMGRD Anexo IX e Plano de Drenagem p.168)
sitios = [("Sede SEPROT", 713592, 7087730), ("Torre CELESC", 716900, 7090116), ("CEASA", 708601, 7094644),
          ("Arataca", 710415, 7087404), ("Itaum", 716846, 7085513), ("Rod. do Arroz", 705279, 7086311),
          ("Joinville Iate Clube", 721677, 7090035), ("Jardim Paraíso", 717863, 7098188), ("Cubatão", 708627, 7101019),
          ("CEMADEN Aventureiro", 720037, 7094869), ("CEMADEN Itinga", 717489, 7080061), ("CEMADEN Paranaguamirim", 721450, 7083983),
          ("CEMADEN Nova Brasília", 712095, 7085925), ("CEMADEN Est. Geral Salto", 700874, 7089972), ("CEMADEN Costa e Silva", 713200, 7092323)]
cand = [{"nome": n, "xy": km((x_, y_))} for n, x_, y_ in sitios]
out = {"origem_utm": [round(X0), round(Y0)], "bacias": bac, "baia": baia, "rios": rios, "estacoes": estacoes, "candidatos": cand}
json.dump(out, open(os.path.join(G, "joinville_geo.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("bytes:", os.path.getsize(os.path.join(G, "joinville_geo.json")))
