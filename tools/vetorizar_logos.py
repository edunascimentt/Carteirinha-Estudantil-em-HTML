#!/usr/bin/env python3
"""
Gera os logos da carteirinha em vetor (SVG) a partir dos SVGs oficiais.

Fonte: os SVGs oficiais publicados em documentodoestudante.com.br
(guardados em referencias/oficiais/). Não é auto-trace: os caminhos são
os originais, só recoloridos para a versão usada na carteirinha.

Saída: assets/vetores/
  dne.svg               DNE como na carteirinha (sem ®)
  dne-oficial.svg       DNE com ® (logo preferencial oficial)
  une.svg / ubes.svg    círculos azuis monocromáticos (versão da carteirinha)
  anpg.svg              ANPG azul + amarelo + subtítulo em curvas
  logos-entidades.svg   UNE · UBES · ANPG na mesma disposição do PNG
  logos-carteirinha.svg tudo num arquivo só (para abrir no Affinity)
  oficiais/             versões coloridas originais

Uso:  python3 tools/vetorizar_logos.py
Precisa de: fonttools (pip install --user fonttools) — só para o subtítulo da ANPG.
"""
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "referencias" / "oficiais"
OUT = ROOT / "assets" / "vetores"

# Cores da carteirinha (amostradas do PNG original; DNE usa a cor oficial)
AZUL_DNE = "#214DA6"
AZUL_ENT = "#004C96"
AMARELO = "#FFCC00"
BRANCO = "#FFFFFF"

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

SUBTITULO_ANPG = "ASSOCIAÇÃO NACIONAL DE PÓS-GRADUANDOS"
FONTE_SUB = ("/System/Library/Fonts/Avenir Next Condensed.ttc", "Avenir Next Condensed Bold")


# ---------------------------------------------------------------- helpers
def paths_of(svg_file):
    """Lista (d, fill, fill-rule) de todos os <path> visíveis do SVG."""
    tree = ET.parse(svg_file)
    out = []
    for el in tree.iter(f"{{{SVG_NS}}}path"):
        out.append({
            "id": el.get("id", ""),
            "d": el.get("d"),
            "fill": (el.get("fill") or "").upper(),
            "rule": el.get("fill-rule", "nonzero"),
        })
    return out


def path_el(d, fill, rule="nonzero", pid=None):
    a = f' id="{pid}"' if pid else ""
    r = f' fill-rule="{rule}"' if rule != "nonzero" else ""
    return f'<path{a}{r} fill="{fill}" d="{d}"/>'


def svg_doc(w, h, body, title):
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="{SVG_NS}" width="{w:g}" height="{h:g}" viewBox="0 0 {w:g} {h:g}">\n'
        f"<title>{title}</title>\n{body}\n</svg>\n"
    )


def fmt(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- logos
def dne(com_registro):
    """DNE: 31 paths; o último (Vector_31) é o ®."""
    ps = paths_of(SRC / "dne.svg")
    desc = [p for p in ps if p["id"] not in ("Vector_29", "Vector_30", "Vector_31")]
    marca = [p for p in ps if p["id"] in ("Vector_29", "Vector_30")]
    reg = [p for p in ps if p["id"] == "Vector_31"]
    # Na versão da carteirinha (sem ®) o texto fica mais perto do símbolo:
    # desloca 12.7 un. para a esquerda, medido contra o PNG original.
    dx = 0 if com_registro else -12.7
    g = ['<g id="DNE">',
         '<g id="simbolo-dne">' + "".join(path_el(p["d"], AZUL_DNE, p["rule"]) for p in marca) + "</g>",
         f'<g id="documento-nacional-do-estudante" transform="translate({dx} 0)">'
         + "".join(path_el(p["d"], AZUL_DNE, p["rule"]) for p in desc) + "</g>"]
    if com_registro:
        g.append('<g id="registrado">' + "".join(path_el(p["d"], AZUL_DNE, p["rule"]) for p in reg) + "</g>")
    g.append("</g>")
    return "\n".join(g), (519 + dx, 141)


def une_mono():
    ps = paths_of(SRC / "une.svg")
    body = []
    for p in ps:
        cor = BRANCO if p["fill"] == "WHITE" else AZUL_ENT
        body.append(path_el(p["d"], cor, p["rule"]))
    return '<g id="UNE">' + "".join(body) + "</g>", (140, 140)


def ubes_mono():
    # círculo branco = mapa; mares (azul/verde/amarelo) e letras viram azul
    ps = paths_of(SRC / "ubes.svg")
    body = []
    for p in ps:
        cor = BRANCO if p["fill"] == "WHITE" else AZUL_ENT
        body.append(path_el(p["d"], cor, p["rule"]))
    return '<g id="UBES">' + "".join(body) + "</g>", (140, 140)


FONTE_SUB_COR = ("/System/Library/Fonts/Avenir Next.ttc", "Avenir Next Bold")


def subtitulo_paths(texto, largura, y_centro, fonte=FONTE_SUB, tracking=40):
    """Texto em curvas (sem depender de fonte instalada), ajustado à largura."""
    from fontTools.ttLib import TTCollection
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.boundsPen import BoundsPen

    font = next(f for f in TTCollection(fonte[0]).fonts
                if f["name"].getDebugName(4) == fonte[1])
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]

    # mede a largura real (da tinta) em unidades da fonte
    x = 0
    itens = []
    for ch in texto:
        gname = cmap[ord(ch)]
        itens.append((gname, x))
        x += hmtx[gname][0] + tracking
    bp = BoundsPen(gs)
    for gname, gx in itens:
        tp = TransformPen(bp, (1, 0, 0, 1, gx, 0))
        gs[gname].draw(tp)
    xmin, ymin, xmax, ymax = bp.bounds
    escala = largura / (xmax - xmin)
    cap = font["OS/2"].sCapHeight * escala
    baseline = y_centro + cap / 2

    pen = SVGPathPen(gs, ntos=fmt)
    for gname, gx in itens:
        # y invertido (fonte cresce p/ cima, SVG p/ baixo)
        tp = TransformPen(pen, (escala, 0, 0, -escala, (gx - xmin) * escala, baseline))
        gs[gname].draw(tp)
    return pen.getCommands(), baseline + (-ymin) * escala if ymin < 0 else baseline


def anpg_mono():
    ps = paths_of(SRC / "anpg.svg")
    body = []
    for p in ps:
        f = p["fill"]
        if f == "WHITE":
            cor = BRANCO
        elif f == "#EDC121":
            cor = AMARELO
        else:
            cor = AZUL_ENT
        body.append(path_el(p["d"], cor, p["rule"]))
    # subtítulo: mesma largura do logotipo (395), centrado em y≈159
    d_sub, fundo = subtitulo_paths(SUBTITULO_ANPG, 395, 159)
    g = ('<g id="ANPG"><g id="marca-anpg">' + "".join(body) + "</g>"
         f'<g id="associacao-nacional-de-pos-graduandos">{path_el(d_sub, AZUL_ENT)}</g></g>')
    return g, (395, round(fundo + 3))


def cores_oficiais(nome, gid):
    ps = paths_of(SRC / nome)
    body = "".join(path_el(p["d"], BRANCO if p["fill"] == "WHITE" else p["fill"], p["rule"]) for p in ps)
    return f'<g id="{gid}">{body}</g>', (140, 140)


def anpg_oficial_com_subtitulo():
    """ANPG colorida como na carteirinha oficial: subtítulo em peso médio, não condensado."""
    ps = paths_of(SRC / "anpg.svg")
    body = "".join(path_el(p["d"], BRANCO if p["fill"] == "WHITE" else p["fill"], p["rule"]) for p in ps)
    d_sub, fundo = subtitulo_paths(SUBTITULO_ANPG, 395, 155.6, FONTE_SUB_COR, 0)
    return (f'<g id="ANPG"><g id="marca-anpg">{body}</g>'
            f'<g id="associacao-nacional-de-pos-graduandos">{path_el(d_sub, "#100B10")}</g></g>'), (395, round(fundo + 3))


def entidades():
    """Mesma disposição do logos-entidades.png (226x53 px → ×2.8)."""
    une, _ = une_mono()
    ubes, _ = ubes_mono()
    anpg, (aw, ah) = anpg_mono()
    s = 252 / 395  # ANPG ocupa 90 px no PNG = 252 un.
    body = (
        '<g id="logos-entidades">'
        f'<g transform="translate(0 0)">{une}</g>'
        f'<g transform="translate(187.6 0)">{ubes}</g>'
        f'<g transform="translate(375.2 14) scale({fmt(s)})">{anpg}</g>'
        "</g>"
    )
    return body, (375.2 + 252, 140)


def entidades_cor():
    """Coloridas, na disposição da carteirinha oficial (documentodoestudante.com.br)."""
    une, _ = cores_oficiais("une.svg", "UNE")
    ubes, _ = cores_oficiais("ubes.svg", "UBES")
    anpg, _ = anpg_oficial_com_subtitulo()
    s = 254.8 / 395
    body = (
        '<g id="logos-entidades">'
        f'<g>{une}</g>'
        f'<g transform="translate(173.6 0)">{ubes}</g>'
        f'<g transform="translate(341.6 18.9) scale({fmt(s)})">{anpg}</g>'
        "</g>"
    )
    return body, (596.4, 140)


# ---------------------------------------------------------------- main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "oficiais").mkdir(exist_ok=True)

    saidas = {
        "dne.svg": (dne(False), "DNE — Documento Nacional do Estudante"),
        "dne-oficial.svg": (dne(True), "DNE — logo preferencial (com ®)"),
        "une.svg": (une_mono(), "UNE"),
        "ubes.svg": (ubes_mono(), "UBES"),
        "anpg.svg": (anpg_mono(), "ANPG"),
        "logos-entidades.svg": (entidades(), "UNE · UBES · ANPG"),
        "logos-entidades-cor.svg": (entidades_cor(), "UNE · UBES · ANPG (coloridas)"),
        "anpg-cor.svg": (anpg_oficial_com_subtitulo(), "ANPG (colorida)"),
    }
    for nome, ((body, (w, h)), titulo) in saidas.items():
        (OUT / nome).write_text(svg_doc(w, h, body, titulo), encoding="utf-8")

    # arquivo único para o Affinity: DNE em cima, entidades embaixo
    dne_b, (dw, dh) = dne(False)
    ent_b, (ew, eh) = entidades()
    W = max(dw, ew) + 80
    H = 40 + dh + 60 + eh + 40
    tudo = (f'<g transform="translate(40 40)">{dne_b}</g>'
            f'<g transform="translate(40 {40 + dh + 60})">{ent_b}</g>')
    (OUT / "logos-carteirinha.svg").write_text(svg_doc(W, H, tudo, "Logos da carteirinha"), encoding="utf-8")

    # oficiais coloridos (+ ANPG oficial com subtítulo)
    for f in ("dne.svg", "une.svg", "ubes.svg", "anpg.svg"):
        shutil.copy(SRC / f, OUT / "oficiais" / f)
    b, (w, h) = anpg_oficial_com_subtitulo()
    (OUT / "oficiais" / "anpg-com-subtitulo.svg").write_text(svg_doc(w, h, b, "ANPG"), encoding="utf-8")

    for p in sorted(OUT.rglob("*.svg")):
        print(p.relative_to(ROOT))


if __name__ == "__main__":
    main()
