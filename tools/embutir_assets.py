#!/usr/bin/env python3
"""
Gera assets/embutidos.js: as imagens usadas pelo index.html em data URI.

Por quê: aberto direto do disco (file://), o navegador bloqueia a leitura das
imagens na hora de gerar o PNG. Com elas embutidas num .js, os botões
"Baixar PNG" funcionam com dois cliques no index.html, sem servidor.

Rode de novo sempre que trocar um logo ou a foto padrão:
  python3 tools/embutir_assets.py
"""
import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "index.html"
OUT = ROOT / "assets" / "embutidos.js"
LOCAL = ROOT / "privado" / "dados.js"            # dados reais (fora do Git)
OUT_LOCAL = ROOT / "privado" / "embutidos.js"
MIME = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg", ".webp": "image/webp"}


PADRAO = r'["\']((?:assets|privado)/[^"\']+\.(?:svg|png|jpe?g|webp))["\']'


def embutir(refs):
    mapa = {}
    for ref in refs:
        f = ROOT / ref
        if not f.exists():
            print("não existe, pulando:", ref)
            continue
        mime = MIME[f.suffix.lower()]
        mapa[ref] = f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode()
        print(f"{ref}  {f.stat().st_size // 1024} KB")
    return mapa


def main():
    publicos = set(re.findall(PADRAO, HTML.read_text(encoding="utf-8")))
    mapa = embutir(sorted(r for r in publicos if r.startswith("assets/")))
    # Fonte: o mesmo CSS de assets/fonts/, com os .woff2 em data URI (vai dentro do PNG)
    css_fonte = ROOT / "assets" / "fonts" / "nunito-sans.css"
    fonte = re.sub(
        r'url\("([^"]+\.woff2)"\)',
        lambda m: 'url("data:font/woff2;base64,' + base64.b64encode(
            (css_fonte.parent / m.group(1)).read_bytes()).decode() + '")',
        css_fonte.read_text(encoding="utf-8"))
    OUT.write_text(
        "/* Gerado por tools/embutir_assets.py — não editar à mão. */\n"
        f"window.EMBUTIDOS = {json.dumps(mapa, indent=0)};\n"
        f"window.FONTE_CSS = {json.dumps(fonte)};\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}  {OUT.stat().st_size // 1024} KB")

    # imagens citadas só em privado/dados.js (ex.: sua foto) → privado/embutidos.js
    if LOCAL.exists():
        locais = set(re.findall(PADRAO, LOCAL.read_text(encoding="utf-8"))) - publicos
        OUT_LOCAL.write_text(
            "/* Gerado por tools/embutir_assets.py — privado, fora do Git. */\n"
            f"window.EMBUTIDOS_LOCAIS = {json.dumps(embutir(sorted(locais)), indent=0)};\n",
            encoding="utf-8")
        print(f"{OUT_LOCAL.relative_to(ROOT)}  {OUT_LOCAL.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
