"""
Perda de entrada em edificação, ITU-R P.2109-0 (eqs. 1-6), para os gateways de borda com antena interna.
Coeficientes da Tabela 1 da Rec. ITU-R P.2109-0 (06/2017), conferidos no PDF oficial.
"""
import math
from statistics import NormalDist

COEF = {  # r, s, t, u, v, w, x, y, z
    "tradicional": (12.64, 3.72, 0.96, 9.6, 2.0, 9.1, -3.0, 4.5, -2.0),
    "termicamente eficiente": (28.19, -3.00, 8.48, 13.5, 3.8, 27.8, -2.9, 9.4, -2.1),
}

def p2109(f_ghz, prob, tipo="tradicional", elev_graus=0.0):
    r, s, t, u, v, w, x, y, z = COEF[tipo]
    lf = math.log10(f_ghz)
    Lh = r + s * lf + t * lf ** 2
    Le = 0.212 * abs(elev_graus)
    mu1, s1 = Lh + Le, u + v * lf
    mu2, s2 = w + x * lf, y + z * lf
    q = NormalDist().inv_cdf(prob)
    A, B, C = q * s1 + mu1, q * s2 + mu2, -3.0
    return 10 * math.log10(10 ** (0.1 * A) + 10 ** (0.1 * B) + 10 ** (0.1 * C))

if __name__ == "__main__":
    for tipo in COEF:
        print(tipo, " ".join(f"P{int(p * 100)}={p2109(0.915, p, tipo):.1f}" for p in (0.1, 0.3, 0.5, 0.7, 0.9)))
