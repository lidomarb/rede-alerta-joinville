import json, os, statistics as st
R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados_lote.json"), encoding="utf-8"))
f = lambda x, k=4: "-" if x is None else f"{x['m']:.{k}f}±{x['ic']:.{k}f}"
for n, e in R["E1"].items(): print("E1", n, "der", f(e["der"]), "derCob", f(e["derCob"]))
for r in R["E3"]: print("E3", r["central"], r["nB"], f(r["derCob"]), f(r["der"]))
for r in R["E5"]: print("E5", r["k"], r["modo"], f(r["derCob"]))
for r in R["E4"]: print("E4", r["sombra"], r["sigma"], f(r["derCob"]))
for r in R["E2"]: print("E2", r["C"], r["J"], f(r["derCob"]))
for k in ("silencio", "downlink"):
    for A in range(4):
        v = [x["min"] for x in R["E7"][k] if x["A"] == A and x["min"] is not None]; nn = sum(1 for x in R["E7"][k] if x["A"] == A)
        print("E7", k, "A", A, "n", len(v), "/", nn, "med", round(st.median(v), 1) if v else None, "min", round(min(v), 1) if v else None, "max", round(max(v), 1) if v else None)
