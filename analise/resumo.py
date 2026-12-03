"""Resumo textual de resultados_lote.json (geometria real de Joinville)."""
import json, os, statistics as st
R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados_lote.json"), encoding="utf-8"))
f = lambda x, k=1: "-" if x is None else f"{x['m']:.{k}f}±{x['ic']:.{k}f}"
print("rep", R["rep"])
print("E1")
for n, e in R["E1"].items():
    print(f"{n:24s} DER {f(e['der'],4)} col/1000 {f(e['colisPor1000'])} perd {f(e['perd'])} antMin {f(e['antMin'])} ant20 {f(e['ant20'],3)} pares {f(e['nPares'])} | pool n {e['antPool']['n']} p20 {e['antPool']['p20']:.3f} p5 {e['antPool']['p5']} med {e['antPool']['med']} | lat med {e['latPool']['med']} p95 {e['latPool']['p95']} | carga {f(e['cargaMed'],2)} sil {f(e['silenciosas'],2)} foraCob {f(e['foraCob'])} lte {f(e['gwLTE'])}")
    print("   gws:", e["gws"], "SF:", "".join(str(s) if s < 10 else "X" for s in e["sf"]))
print("E2")
for r in R["E2"]: print(r["C"], r["J"], f(r["der"], 4), "lat p95", r["latPool"]["p95"], "col", f(r["colisPor1000"]))
print("E3")
for r in R["E3"]: print(r["central"], r["nB"], f(r["der"], 4), "foraCob", f(r["foraCob"]), "sil", f(r["silenciosas"], 2), "carga", f(r["cargaMed"], 2), r["gws"])
print("E4")
for r in R["E4"]: print(r["sombra"], r["sigma"], f(r["der"], 4), "foraCob", f(r["foraCob"]))
print("E5")
for r in R["E5"]: print(r["k"], r["modo"], f(r["der"], 4), "sil", f(r["silenciosas"], 2), "lte", f(r["gwLTE"]))
print("E6")
for r in R["E6"]: print(r["onda"], r["filtro"], f(r["transPorEst"], 2))
print("E7")
for k in ("silencio", "downlink"):
    for fase in ("regime", "evento"):
        v = [x["min"] for x in R["E7"][k] if x["fase"] == fase and x["min"] is not None]
        nn = sum(1 for x in R["E7"][k] if x["fase"] == fase)
        print(k, fase, "n", len(v), "/", nn, "med", st.median(v) if v else None, "min", min(v) if v else None, "max", max(v) if v else None)
print("E8")
for r in R["E8"]: print(r["surto"], "costA1", f(r["costA1"], 2), "costA2", f(r["costA2"], 2), "trans", f(r["transPorEst"], 2))
print("E9")
for r in R["E9"]: print(r["TR"], "DER", f(r["der"], 4), "carga", f(r["cargaMed"], 3), "antMin", f(r["antMin"]), "trans", f(r["transPorEst"], 2))
