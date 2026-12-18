#!/usr/bin/env python3
"""
Exporta a carteirinha (index.html) em PNG.

  carteirinha-max.png             qualidade máxima: escala em que a foto 3x4
                                  aparece na resolução nativa (sem upscale)
  carteirinha-cartao-credito.png  tamanho de cartão de crédito (ISO/IEC 7810 ID-1:
                                  85,60 x 53,98 mm, cantos 3,18 mm) a 600 dpi

Uso:
  uv run --with playwright --with pillow python tools/exportar_png.py [pasta_saida]
Usa o Brave como navegador headless (não há Chrome nesta máquina).
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "export"
BRAVE = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"

CARD_W, CARD_H = 860, 537          # tamanho do #card em CSS px
FOTO_CSS_W = 196                   # largura da foto no layout

# ISO/IEC 7810 ID-1
MM_W, MM_H, MM_R = 85.60, 53.98, 3.18
DPI = 600
MM = DPI / 25.4


def render(scale, arredondado=True):
    """Screenshot do #card com fundo transparente na escala pedida."""
    from playwright.sync_api import sync_playwright
    css = "body{background:transparent!important}#card{box-shadow:none!important}.gerador{display:none!important}"
    if not arredondado:
        css += "#card{border-radius:0!important}"
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=BRAVE, headless=True)
        # viewport = card + padding (48 px) → card cai em coordenada inteira;
        # com y fracionário a borda de cima sai com uma linha escura.
        pg = b.new_page(device_scale_factor=scale,
                        viewport={"width": CARD_W + 96, "height": CARD_H + 96})
        pg.goto((ROOT / "index.html").as_uri())
        pg.add_style_tag(content=css)
        pg.evaluate("document.fonts.ready")
        pg.wait_for_function(
            "[...document.images].every(i => i.complete && i.naturalWidth > 0)")
        pg.wait_for_timeout(500)
        png = pg.locator("#card").screenshot(omit_background=True, type="png")
        b.close()
    from io import BytesIO
    return Image.open(BytesIO(png)).convert("RGBA")


def foto_nativa_escala():
    """Escala em que a foto (a que a página estiver usando) aparece na resolução nativa."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=BRAVE, headless=True)
        pg = b.new_page()
        pg.goto((ROOT / "index.html").as_uri())
        pg.wait_for_timeout(500)
        w = pg.evaluate("(document.querySelector('#foto img') || {}).naturalWidth || 0")
        b.close()
    return max(2.0, w / FOTO_CSS_W) if w else 4.0


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    # 1) qualidade máxima
    s = foto_nativa_escala()
    img = render(s)
    img.save(OUT / "carteirinha-max.png", dpi=(round(96 * s),) * 2, optimize=True)
    print("carteirinha-max.png", img.size, f"escala {s:.2f}x")

    # 2) cartão de crédito: proporção ISO é 1,5858 e o layout é 1,6015 →
    #    corta ~4 px CSS de cada lado (só margem) e redimensiona.
    w_px, h_px = round(MM_W * MM), round(MM_H * MM)
    s2 = max(s, h_px / CARD_H)
    full = render(s2, arredondado=False)
    alvo_w = full.height * (MM_W / MM_H)
    corte = (full.width - alvo_w) / 2
    full = full.crop((round(corte), 0, round(corte + alvo_w), full.height))
    card = full.resize((w_px, h_px), Image.LANCZOS)
    # cantos arredondados ISO (3,18 mm), com antialias via supersampling
    k = 4
    mask = Image.new("L", (w_px * k, h_px * k), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, w_px * k - 1, h_px * k - 1), radius=round(MM_R * MM * k), fill=255)
    card.putalpha(mask.resize((w_px, h_px), Image.LANCZOS))
    card.save(OUT / "carteirinha-cartao-credito.png", dpi=(DPI, DPI), optimize=True)
    print("carteirinha-cartao-credito.png", card.size, f"{DPI} dpi = {MM_W} x {MM_H} mm")


if __name__ == "__main__":
    main()
