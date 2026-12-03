"""
Perda de percurso com relevo (Longley-Rice/ITM, modo ponto a ponto) para cada par estação × sítio de gateway.

Entradas: joinville_geo.json (estações e sítios), modelo digital de superfície Copernicus GLO-30
(blocos S27 W049 e W050, baixados de copernicus-dem-30m.s3.amazonaws.com para a pasta indicada em DEM_DIR).
Saída: itm_joinville.json, embutido no simulador como JITM.

ITM: itmlogic 1.2.2 (Oughton et al., MIT), em terceiros/itmlogic. Conferido contra o caso de referência
do pacote (Crystal Palace–Mursley, 41,5 MHz: 128,597 dB para confiabilidade 1 % e confiança 50 %).
Perda de clutter no terminal: ITU-R P.2108-1, modelo de ganho de altura (seção 3.1).
"""
import json, math, os, sys, glob
import numpy as np
import tifffile
from pyproj import Transformer

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "terceiros"))
from itmlogic.misc.qerfi import qerfi
from itmlogic.preparatory_subroutines.qlrpfl import qlrpfl
from itmlogic.statistics.avar import avar

DEM_DIR = os.environ.get("DEM_DIR", os.path.join(AQUI, "dem"))
F_MHZ, HM = 915.0, 1.5                 # frequência e altura da antena do nó (como no simulador)
H_BORDA, H_PREF, H_TORRE = 8.0, 20.0, 30.0   # alturas sobre o solo (hipóteses; torre: mastro de 30 m no topo do morro)
PASSO_M, ABERTURA = 30.0, 2           # passo do perfil; meia-janela da abertura morfológica (5 x 5 células, ~150 m)

# ---------------------------------------------------------------- ITM ponto a ponto (mediana)
def itm_p2p(perfil_m, d_km, hg, klim=3, ens0=350.0, eps=15.0, sgm=0.005, ipol=1, qr=50.0, qc=50.0):
    prop = {"fmhz": F_MHZ, "d": d_km, "hg": list(hg), "ipol": ipol, "eps": eps, "sgm": sgm, "klim": klim, "ens0": ens0}
    pfl = [len(perfil_m) - 1, d_km * 1000 / (len(perfil_m) - 1)] + list(map(float, perfil_m))
    prop.update(pfl=pfl, kwx=0, wn=F_MHZ / 47.7, ens=ens0, lvar=5, gma=157e-9, klimx=0, mdvarx=11)
    prop["gme"] = prop["gma"] * (1 - 0.04665 * math.exp(prop["ens"] / 179.3))
    zq = complex(eps, 376.62 * sgm / prop["wn"])
    prop["zgnd"] = np.sqrt(zq - 1) / (zq if ipol else 1)
    zr, zc = qerfi([qr / 100]), qerfi([qc / 100])
    prop = qlrpfl(prop)
    fs = 8.685890 * np.log(2 * prop["wn"] * prop["dist"])
    a, prop = avar(zr[0], 0, zc[0], prop)
    return float(fs + a), visada(perfil_m, d_km, hg), prop["kwx"]

def visada(perfil_m, d_km, hg, k=4 / 3, R=6371e3):
    """Visada geométrica com curvatura efetiva da Terra (k = 4/3): a reta entre as antenas passa acima de todo o perfil?"""
    n = len(perfil_m) - 1; D = d_km * 1000
    za, zb = perfil_m[0] + hg[0], perfil_m[-1] + hg[1]
    for i in range(1, n):
        x = D * i / n
        if perfil_m[i] + x * (D - x) / (2 * k * R) > za + (zb - za) * x / D: return "obstruído"
    return "visada"

def fspl(d_km):
    return 32.45 + 20 * math.log10(F_MHZ) + 20 * math.log10(max(d_km, 0.05))

def teste_referencia():
    """Caso de referência do itmlogic (tests/test_p2p.py)."""
    perfil = [96, 84, 65, 46, 46, 46, 61, 41, 33, 27, 23, 19, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 17, 19, 21, 23, 25, 27,
              29, 35, 46, 41, 35, 30, 33, 35, 37, 40, 35, 30, 51, 62, 76, 46, 46, 46, 46, 46, 46, 50, 56, 67, 106, 83, 95, 112, 137, 137,
              76, 103, 122, 122, 83, 71, 61, 64, 67, 71, 74, 77, 79, 86, 91, 83, 76, 68, 63, 76, 107, 107, 107, 119, 127, 133, 135, 137, 142, 148,
              152, 152, 107, 137, 104, 91, 99, 120, 152, 152, 137, 168, 168, 122, 137, 137, 170, 183, 183, 187, 194, 201, 192, 152, 152, 166, 177, 198, 156, 127,
              116, 107, 104, 101, 98, 95, 103, 91, 97, 102, 107, 107, 107, 103, 98, 94, 91, 105, 122, 122, 122, 122, 122, 137, 137, 137, 137, 137, 137, 137,
              137, 140, 144, 147, 150, 152, 159]
    global F_MHZ
    f0, F_MHZ = F_MHZ, 41.5
    L, _, _ = itm_p2p(perfil, 77.8, [143.9, 8.5], klim=5, ens0=314, ipol=0, qr=1, qc=50)
    F_MHZ = f0
    return L

# ---------------------------------------------------------------- clutter no terminal (ITU-R P.2108-1, 3.1)
def clutter_p2108(h, ambiente, f_ghz=F_MHZ / 1000, ws=27.0):
    """ITU-R P.2108-1 §3.1, Tabela 3: urbano R = 15 m e suburbano R = 10 m usam a eq. (2a), difração sobre o obstáculo.
    A perda Ah é somada à perda básica calculada até a altura R (não até a antena), conforme o §3.1."""
    R = 15.0 if ambiente == "urbano" else 10.0
    if h >= R: return 0.0
    hdif = R - h; th = math.degrees(math.atan(hdif / ws)); nu = 0.342 * math.sqrt(f_ghz) * math.sqrt(hdif * th)
    J = 6.9 + 20 * math.log10(math.sqrt((nu - 0.1) ** 2 + 1) + nu - 0.1) if nu > -0.78 else 0.0
    return J - 6.03

def altura_clutter(ambiente): return 15.0 if ambiente == "urbano" else 10.0
# ---------------------------------------------------------------- modelo de superfície
class DEM:
    """Mosaico dos blocos GLO-30 recortado na área de estudo. abertura > 0 aplica abertura morfológica
    (mínimo e depois máximo numa janela de (2*abertura+1)^2 células) para aproximar o terreno nu (MDT):
    remove edificações e grupos de árvores menores que a janela; dossel contínuo permanece."""
    def __init__(self, pasta, caixa=(-49.25, -26.50, -48.55, -26.00), abertura=0):
        blocos = []
        for f in sorted(glob.glob(os.path.join(pasta, "*.tif"))):
            with tifffile.TiffFile(f) as t:
                pg = t.pages[0]; z = pg.asarray().astype(np.float32)
                sx, sy, _ = pg.tags["ModelPixelScaleTag"].value
                tp = pg.tags["ModelTiepointTag"].value
                blocos.append((tp[3], tp[4], sx, sy, z))
        assert blocos, f"sem DEM em {pasta}"
        sx, sy = blocos[0][2], blocos[0][3]
        lo0, la0, lo1, la1 = caixa
        nc, nr = int(round((lo1 - lo0) / sx)), int(round((la1 - la0) / sy))
        M = np.full((nr, nc), np.nan, np.float32)
        for blon, blat, _, _, z in blocos:                         # cola cada bloco na grade comum
            c0, r0 = int(round((blon - lo0) / sx)), int(round((la1 - blat) / sy))
            rs, cs = max(0, r0), max(0, c0); re, ce = min(nr, r0 + z.shape[0]), min(nc, c0 + z.shape[1])
            if re > rs and ce > cs: M[rs:re, cs:ce] = z[rs - r0:re - r0, cs - c0:ce - c0]
        assert not np.isnan(M).any(), "mosaico incompleto"
        if abertura:
            w = 2 * abertura + 1
            def filt(A, op):
                for ax in (0, 1):
                    P = np.pad(A, [(abertura, abertura) if a == ax else (0, 0) for a in (0, 1)], mode="edge")
                    A = op(np.lib.stride_tricks.sliding_window_view(P, w, axis=ax), axis=-1)
                return A
            M = filt(filt(M, np.min), np.max)
        self.lon0, self.lat0, self.sx, self.sy, self.z = lo0, la1, sx, sy, M
    def __call__(self, lon, lat):
        z = self.z
        c = min(max((lon - self.lon0) / self.sx - 0.5, 0.0), z.shape[1] - 1.001)
        r = min(max((self.lat0 - lat) / self.sy - 0.5, 0.0), z.shape[0] - 1.001)
        c0, r0 = int(c), int(r); fc, fr = c - c0, r - r0
        q = z[r0:r0 + 2, c0:c0 + 2]
        return float(q[0, 0] * (1 - fc) * (1 - fr) + q[0, 1] * fc * (1 - fr) + q[1, 0] * (1 - fc) * fr + q[1, 1] * fc * fr)
def main():
    ref = teste_referencia()
    print(f"referência itmlogic: {ref:.3f} dB (esperado 128.597)"); assert abs(ref - 128.5969) < 0.01
    G = json.load(open(os.path.join(AQUI, "joinville_geo.json"), encoding="utf-8"))
    ox, oy = G["origem_utm"]
    tr = Transformer.from_crs("EPSG:31982", "EPSG:4326", always_xy=True)
    modelos = {"mdt": DEM(DEM_DIR, abertura=ABERTURA), "mds": DEM(DEM_DIR)}
    z = {k: (lambda x, y, d=d: d(*tr.transform(x, y))) for k, d in modelos.items()}
    solo = z["mdt"]                                             # cota do solo nas pontas: MDT aproximado
    E = G["estacoes"]
    amb = ["urbano" if e["bacia"] == "CA" else "suburbano" for e in E]
    sitios = {"Prefeitura@20": (0.0, 0.0, H_PREF)}
    for c in G["candidatos"]: sitios[c["nome"] + "@8"] = (c["xy"][0], c["xy"][1], H_BORDA)
    torre = next(c for c in G["candidatos"] if c["nome"] == "Torre CELESC")
    sitios["Torre CELESC@30"] = (torre["xy"][0], torre["xy"][1], H_TORRE)
    out = {"meta": {"modelo": "ITM 1.2.2 ponto a ponto (itmlogic), mediana 50/50", "f_MHz": F_MHZ, "hm": HM,
                    "dem": "Copernicus GLO-30; mdt = abertura morfológica %dx%d células sobre o MDS; mds = superfície" % (2 * ABERTURA + 1, 2 * ABERTURA + 1),
                    "klim": 3, "N0": 350, "eps": 15, "sgm": 0.005, "pol": "vertical", "passo_m": PASSO_M,
                    "clutter": "ITU-R P.2108-1 §3.1, eq. (2a), urbano R=15 m (Cachoeira), suburbano R=10 m; mdtR = ITM até a altura R, à qual se soma Ah"},
           "estacoes": [e["nome"] for e in E], "ambiente": amb,
           "cota_solo_est": [round(solo(ox + e["xy"][0] * 1000, oy + e["xy"][1] * 1000), 1) for e in E],
           "clutter_est": [round(clutter_p2108(HM, a), 2) for a in amb],
           "altura_R": [altura_clutter(a) for a in amb],
           "sitios": {}, "L": {"mdt": {}, "mds": {}, "mdtR": {}}, "visada": {"mdt": {}, "mds": {}}}
    for k, (sx, sy, hb) in sitios.items():
        gx, gy = ox + sx * 1000, oy + sy * 1000
        out["sitios"][k] = {"x": sx, "y": sy, "hb": hb, "cota_solo": round(solo(gx, gy), 1), "topo_mds": round(z["mds"](gx, gy), 1)}
        for m in ("mdt", "mds"):
            Ls, vis = [], []
            for e in E:
                ex, ey = ox + e["xy"][0] * 1000, oy + e["xy"][1] * 1000
                d = math.hypot(ex - gx, ey - gy)
                if d < 150:                                     # estação no próprio sítio: espaço livre a 50 m
                    Ls.append(round(fspl(0.05), 2)); vis.append(1); continue
                n = max(10, int(d / PASSO_M))
                perfil = [z[m](gx + (ex - gx) * i / n, gy + (ey - gy) * i / n) for i in range(n + 1)]
                perfil[0], perfil[-1] = solo(gx, gy), solo(ex, ey)
                L, tp, _ = itm_p2p(perfil, d / 1000, [hb, HM])
                Ls.append(round(L, 2)); vis.append(1 if tp == "visada" else 0)
            out["L"][m][k], out["visada"][m][k] = Ls, vis
        LR = []                                                 # perda até a altura representativa do obstáculo (P.2108 §3.1)
        for i, e in enumerate(E):
            ex, ey = ox + e["xy"][0] * 1000, oy + e["xy"][1] * 1000
            d = math.hypot(ex - gx, ey - gy)
            if d < 150: LR.append(round(fspl(0.05), 2)); continue
            n = max(10, int(d / PASSO_M))
            perfil = [z["mdt"](gx + (ex - gx) * q / n, gy + (ey - gy) * q / n) for q in range(n + 1)]
            perfil[0], perfil[-1] = solo(gx, gy), solo(ex, ey)
            LR.append(round(itm_p2p(perfil, d / 1000, [hb, out["altura_R"][i]])[0], 2))
        out["L"]["mdtR"][k] = LR
        a, b = out["L"]["mdt"][k], out["L"]["mds"][k]
        print(f"{k:30s} solo {out['sitios'][k]['cota_solo']:6.1f} m | MDT méd {np.mean(a):6.1f} dB visada {sum(out['visada']['mdt'][k]):2d} | MDS méd {np.mean(b):6.1f} dB visada {sum(out['visada']['mds'][k]):2d}")
    json.dump(out, open(os.path.join(AQUI, "itm_joinville.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if __name__ == "__main__":
    main()
