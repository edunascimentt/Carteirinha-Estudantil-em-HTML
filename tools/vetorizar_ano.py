#!/usr/bin/env python3
"""
Gera o "2026" da carteirinha (arte do DNE) em vetor: assets/vetores/ano-2026.svg

Não existe SVG oficial dessa arte, então ela foi reconstruída com geometria:
os dígitos são anéis (círculos) e hastes retas com a mesma inclinação, com
"respiros" (gaps) onde um dígito passa na frente do outro. As medidas foram
ajustadas por otimização contra a carteirinha oficial do site
documentodoestudante.com.br (erro abaixo de 1 px na escala original).

As curvas saem como arcos de verdade (comando A do SVG), não polígonos.

Uso:  uv run --with shapely python tools/vetorizar_ano.py
"""
import math
from pathlib import Path

from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapely import affinity

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "vetores" / "ano-2026.svg"
COR = "#214DA6"  # azul oficial do DNE

# Medidas (unidades arbitrárias; resultado do ajuste)
P = dict(
    R=204.17, r=92.10,          # anéis dos "2" e do "6": raio externo / interno
    R0=278.48, r0=162.24,       # anel do "0"
    ax=262.02, ay=243.75,       # centro do 1º "2"
    d2=731.15,                  # distância até o 2º "2"
    ox=631.66, oy=360.06,       # centro do "0"
    sx=1299.93, sy=425.02,      # centro do "6"
    th=48.86,                   # inclinação da diagonal dos "2" (graus)
    th6=54.50,                  # inclinação da haste do "6"
    off=2.31,                   # diagonal do "2": afastamento da tangente ao furo
    wd=108.52,                  # espessura da diagonal do "2"
    yb=615.73, hb=112.32,       # base dos "2": linha de base e altura
    cut=169.91,                 # corte horizontal do fim da curva do "2"
    st=59.61, sw=111.58,        # haste do "6": topo e espessura
    g=9.77,                     # respiro entre dígitos sobrepostos
)
Q = 512  # segmentos por quarto de círculo antes de virar arco
W = 5000


def ring(c, R, r):
    return Point(c).buffer(R, quad_segs=Q).difference(Point(c).buffer(r, quad_segs=Q))


def construir():
    circles = []

    def dirs(theta):
        t = math.radians(theta)
        return (math.cos(t), -math.sin(t)), (math.sin(t), math.cos(t))

    def lado(p0, d, n, sinal, largura=W):
        """Faixa de 'largura' de um lado da reta que passa por p0 com direção d."""
        a = (p0[0] - d[0] * W, p0[1] - d[1] * W)
        b = (p0[0] + d[0] * W, p0[1] + d[1] * W)
        return Polygon([a, b,
                        (b[0] + sinal * n[0] * largura, b[1] + sinal * n[1] * largura),
                        (a[0] + sinal * n[0] * largura, a[1] + sinal * n[1] * largura)])

    R, r, g = P["R"], P["r"], P["g"]
    oc, sc = (P["ox"], P["oy"]), (P["sx"], P["sy"])
    d, n = dirs(P["th"])

    def dois(cx, cy, fim_base, prox_c, prox_R, prox_r):
        circles.extend([((cx, cy), R), ((cx, cy), r), (prox_c, prox_R + g)])
        k = r + P["off"]
        t1 = (cx + n[0] * k, cy + n[1] * k)                    # borda esquerda da diagonal
        t2 = (t1[0] + n[0] * P["wd"], t1[1] + n[1] * P["wd"])   # borda direita
        curva = ring((cx, cy), R, r).intersection(box(-W, -W, W, cy + P["cut"]))
        diag = lado(t1, d, n, +1, P["wd"]).intersection(box(-W, cy, W, P["yb"]))
        base = lado(t1, d, n, +1).intersection(box(-W, P["yb"] - P["hb"], fim_base, P["yb"]))
        baixo = unary_union([diag, base])
        baixo = baixo.difference(Point(prox_c).buffer(prox_r, quad_segs=Q))        # não invade o furo
        baixo = baixo.difference(Point(prox_c).buffer(prox_R + g, quad_segs=Q)
                                 .intersection(lado(t2, d, n, +1)))               # respiro p/ o próximo
        respiro = lado(t1, d, n, -1, g).intersection(box(-W, t1[1], W, W))
        return curva.difference(respiro), baixo, respiro

    c1, b1, _ = dois(P["ax"], P["ay"], oc[0], oc, P["R0"], P["r0"])
    c2, b2, resp2 = dois(P["ax"] + P["d2"], P["ay"], sc[0], sc, R, r)
    circles.extend([(oc, P["R0"]), (oc, P["r0"]), (sc, R), (sc, r)])
    zero = ring(oc, P["R0"], P["r0"]).difference(resp2)

    d6, n6 = dirs(P["th6"])
    t2s = (sc[0] - n6[0] * r, sc[1] - n6[1] * r)   # haste tangente ao furo do 6
    haste = lado(t2s, d6, n6, -1, P["sw"]).intersection(box(-W, P["st"], W, sc[1]))
    seis = ring(sc, R, r).difference(lado(t2s, d6, n6, +1, g).intersection(box(-W, -W, W, t2s[1])))

    return unary_union([c1, b1, zero, c2, b2, seis, haste]), circles


def fmt(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def anel_para_path(coords, circles, dx, dy, esc):
    """Converte uma sequência de vértices em path com arcos onde os pontos estão num círculo."""
    pts = list(coords)[:-1]
    N = len(pts)

    def no_circ(p, c):
        (cx, cy), rad = c
        return abs(math.hypot(p[0] - cx, p[1] - cy) - rad) < 1e-3

    def aresta_circ(i):
        a, b = pts[i], pts[(i + 1) % N]
        for c in circles:
            passo = 2 * c[1] * math.sin(math.pi / (4 * Q)) * 1.6
            if math.hypot(b[0] - a[0], b[1] - a[1]) <= passo and no_circ(a, c) and no_circ(b, c):
                return c
        return None

    tipos = [aresta_circ(i) for i in range(N)]
    # começa num vértice onde o tipo muda (para não partir um arco no meio)
    start = next((i for i in range(N) if tipos[i] != tipos[i - 1]), 0)
    T = lambda p: (fmt((p[0] - dx) * esc), fmt((p[1] - dy) * esc))
    cmds = ["M%s %s" % T(pts[start])]
    i = 0
    while i < N:
        k = (start + i) % N
        c = tipos[k]
        if c is None:
            cmds.append("L%s %s" % T(pts[(k + 1) % N]))
            i += 1
            continue
        # junta as arestas consecutivas no mesmo círculo
        j = i
        ang = 0.0
        (cx, cy), rad = c
        while j < N and tipos[(start + j) % N] == c:
            a = pts[(start + j) % N]; b = pts[(start + j + 1) % N]
            a1 = math.atan2(a[1] - cy, a[0] - cx); a2 = math.atan2(b[1] - cy, b[0] - cx)
            da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
            ang += da
            j += 1
        fim = pts[(start + j) % N]
        sweep = 1 if ang > 0 else 0
        rr = fmt(rad * esc)
        if abs(ang) > 1.9 * math.pi:  # círculo inteiro: dois arcos
            ini = pts[(start + i) % N]
            meio = (2 * cx - ini[0], 2 * cy - ini[1])
            cmds.append(f"A{rr} {rr} 0 0 {sweep} %s %s" % T(meio))
            cmds.append(f"A{rr} {rr} 0 0 {sweep} %s %s" % T(fim))
        else:
            large = 1 if abs(ang) > math.pi else 0
            cmds.append(f"A{rr} {rr} 0 {large} {sweep} %s %s" % T(fim))
        i = j
    cmds.append("Z")
    return "".join(cmds)


def main():
    geom, circles = construir()
    minx, miny, maxx, maxy = geom.bounds
    esc = 100 / (maxy - miny)   # altura final = 100 unidades
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    partes = []
    for p in polys:
        partes.append(anel_para_path(p.exterior.coords, circles, minx, miny, esc))
        for h in p.interiors:
            partes.append(anel_para_path(h.coords, circles, minx, miny, esc))
    w, h = (maxx - minx) * esc, 100
    svg = (f'<?xml version="1.0" encoding="UTF-8"?>\n'
           f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmt(w)}" height="{h}" '
           f'viewBox="0 0 {fmt(w)} {h}">\n<title>DNE 2026</title>\n'
           f'<path id="ano-2026" fill="{COR}" fill-rule="evenodd" d="{"".join(partes)}"/>\n</svg>\n')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8")
    narcos = svg.count("A")
    print(f"{OUT.relative_to(ROOT)}  {fmt(w)}x{h}  {len(polys)} formas, {narcos} arcos, {len(svg)} bytes")


if __name__ == "__main__":
    main()
