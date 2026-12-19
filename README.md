# Carteirinha DNE

Carteirinha do estudante em HTML puro — sem dependências, abre direto no navegador.

## Como editar as informações principais

Abra o arquivo [index.html](index.html) e procure pelo bloco comentado:

```js
/* ✏️ EDITE AQUI */
const CARTEIRINHA = {
  nome: "Vitória Batista de Castro",
  cpf: "999.999.999-99",
  nascimento: "01/11/2003",
  curso: "Tecnologia da informação",
  instituicao: "Universidade do Estado de São Paulo",
  codigo: "78G-AM4F6",
  foto: "",              // caminho da foto 3x4 (ex.: "assets/foto.jpg"); vazio = placeholder
  qr: ""                 // caminho da imagem do QR code (ex.: "assets/qr.png"); vazio = placeholder
};
```

Altere os valores entre aspas, salve e recarregue a página (**F5**). Os campos são preenchidos automaticamente.

- **foto**: deixe vazio (`""`) para mostrar o placeholder cinza; coloque um caminho de imagem (ex.: `"assets/foto.jpg"`) para usar sua foto 3x4.
- **qr**: deixe vazio (`""`) para mostrar o placeholder do QR code; coloque um caminho de imagem (ex.: `"assets/qr.png"`) ou use o botão **Subir QR code** no painel.

## Gerador (botões no próprio HTML)

Abaixo da carteirinha tem um painel para editar os dados ao vivo, trocar a foto, subir o QR code e baixar os PNGs:

- **PNG qualidade máxima**: na escala em que a foto aparece na resolução original (~4765 × 2975 px).
- **PNG cartão de crédito**: 85,60 × 53,98 mm a 600 dpi (2022 × 1275 px), cantos 3,18 mm.

Funciona com dois cliques no `index.html`, sem servidor: logos, foto padrão e fonte ficam embutidos em `assets/embutidos.js`. Se trocar um logo ou o caminho da foto no código, rode `python3 tools/embutir_assets.py` (ou use o botão **Trocar foto**).

## GitHub Pages

O site é 100% estático: é só ativar o Pages (Settings → Pages → Deploy from a branch → `main` / `/ (root)`).
A versão publicada abre com os dados de exemplo e sem foto; cada pessoa preenche os próprios dados,
que ficam salvos só no navegador dela (localStorage). O `.nojekyll` evita o processamento do Jekyll.

## Seus dados reais (pasta `privado/`, fora do Git)

`privado/dados.js` sobrescreve os dados de exemplo quando você abre o `index.html` na sua máquina,
e `privado/foto_*.png` é a sua foto. A pasta inteira está no `.gitignore`, então nunca vai para o
GitHub nem para o Pages. Depois de trocar a foto, rode `python3 tools/embutir_assets.py`.

## Como abrir

1. Dê dois cliques no `index.html` (abre no navegador padrão), ou
2. No terminal: `open index.html`

> A fonte (Nunito Sans) fica em `assets/fonts/` — funciona sem internet.

## Estrutura da pasta

```
index.html          ← carteirinha (edite só aqui)
assets/             ← imagens usadas pela página
  vetores/           logos em SVG (DNE e UNE · UBES · ANPG), usados pelo index.html
    oficiais/        versões coloridas oficiais
  logo-dne.png, logos-entidades.png  PNGs antigos (não usados mais)
tools/vetorizar_logos.py  ← regenera assets/vetores/ a partir de referencias/oficiais/
referencias/        ← screenshots e referências de design (não são usados pela página)
  oficiais/          SVGs oficiais do documentodoestudante.com.br
```

## Observações

- O arquivo antigo `Carteirinha DNE.dc.html` (formato Design Canvas, truncado/corrompido) foi substituído pelo `index.html`.
- O ano é a arte vetorial `assets/vetores/ano-2026.svg`, reconstruída com geometria (círculos + hastes) a partir da carteirinha oficial — gerada por `tools/vetorizar_ano.py` (`uv run --with shapely python tools/vetorizar_ano.py`).
- PNGs: `uv run --with playwright --with pillow python tools/exportar_png.py [pasta]` gera a versão em qualidade máxima e a do tamanho de cartão de crédito (85,60 × 53,98 mm, 600 dpi).