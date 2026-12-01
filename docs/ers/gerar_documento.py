"""Gera o PDF diagramado da ERS a partir do Markdown.

Uso:
    python docs/ers/gerar_documento.py ENTRADA.md SAIDA.pdf [--ct13-status TEXTO] [--ct13-resultado TEXTO]

As imagens referenciadas por URL do GitHub (raw.githubusercontent.com/.../docs/img/...)
são lidas da pasta docs/img deste repositório quando existirem localmente.
Convenção nas imagens: ![Figura N — Legenda|LARGURA%](url) — a largura é opcional.
O bloco entre <!-- capa --> e <!-- /capa --> vira a página de capa.

Requisitos (só para gerar o PDF, não para rodar o sistema):
    pip install markdown playwright && python -m playwright install chromium
Variável opcional CHROMIUM_PATH: usa um Chromium já instalado.
"""
import argparse
import html
import os
import re
import sys
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parents[2]
IMG_LOCAL = RAIZ / "docs" / "img"

CSS = r"""
@page { size: A4; margin: 17mm 15mm 16mm 15mm; }
* { box-sizing: border-box; }
body { font-family: Inter, "Segoe UI", Arial, sans-serif; font-size: 9.4pt; line-height: 1.42;
       color: #1d2b2a; margin: 0; }
h1, h2, h3, h4 { font-family: Inter, "Segoe UI", Arial, sans-serif; color: #0e3b37;
       break-after: avoid; page-break-after: avoid; }
h2 { font-size: 14.5pt; margin: 16pt 0 5pt; padding-bottom: 3pt; border-bottom: 2px solid #0b6c65; }
h3 { font-size: 11pt; margin: 11pt 0 4pt; }
p { margin: 4pt 0 6pt; text-align: justify; }
ul, ol { margin: 3pt 0 6pt 15pt; padding: 0; } li { margin: 1.5pt 0; }
a { color: #0b6c65; text-decoration: none; word-break: break-all; }
code { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: 8.2pt; background: #eef4f3;
       padding: 0 3px; border-radius: 3px; }
pre { background: #f4f8f7; border: 1px solid #d4e3e0; border-radius: 6px; padding: 7pt 9pt;
      font-size: 7.9pt; line-height: 1.38; break-inside: avoid; page-break-inside: avoid; white-space: pre; overflow: hidden; }
pre code { background: none; padding: 0; font-size: inherit; }
table { width: 100%; border-collapse: collapse; margin: 4pt 0 8pt; font-size: 8.2pt; line-height: 1.33; }
thead { display: table-header-group; }
tr { break-inside: avoid; page-break-inside: avoid; }
th { background: #0e3b37; color: #fff; font-weight: 600; text-align: left; padding: 4pt 5pt; }
td { border-bottom: 1px solid #dbe5e3; padding: 3.5pt 5pt; vertical-align: top; }
tr:nth-child(even) td { background: #f6faf9; }
td strong { color: #0e3b37; }
.tabela-curta { break-inside: avoid; page-break-inside: avoid; }
.legenda-tabela { font-weight: 700; color: #0e3b37; margin: 9pt 0 2pt; break-after: avoid; page-break-after: avoid; }
figure { margin: 7pt auto 9pt; text-align: center; break-inside: avoid; page-break-inside: avoid; }
figure img { max-width: 100%; border: 1px solid #d4e3e0; border-radius: 5px; }
figure.diagrama img { border: none; }
figcaption { font-size: 8pt; color: #4b5f5c; font-style: italic; margin-top: 3pt; }
.par { display: flex; gap: 2%; justify-content: center; align-items: flex-start; break-inside: avoid; page-break-inside: avoid; }
.par figure { margin: 6pt 0 8pt; }
hr { border: none; border-top: 1px solid #d4e3e0; margin: 8pt 0; }
.sumario { background: #f4f8f7; border-left: 4px solid #0b6c65; padding: 6pt 9pt; border-radius: 4px; }
/* capa */
.capa { height: 262mm; display: flex; flex-direction: column; justify-content: space-between;
        page-break-after: always; break-after: page; text-align: center; }
.capa .faixa { height: 5px; background: linear-gradient(90deg, #0e3b37, #0ea898); border-radius: 3px; margin-top: 8mm; }
.capa h1 { font-size: 15pt; margin: 12mm 0 2mm; border: none; color: #0e3b37; letter-spacing: .02em; }
.capa h3 { font-size: 10.5pt; margin: 1mm 0; font-weight: 500; color: #2f5d58; }
.capa .titulo h1 { font-size: 25pt; line-height: 1.12; margin: 0 0 5mm; }
.capa .titulo h2 { font-size: 13pt; border: none; font-weight: 500; color: #36504d; margin: 0 14mm; }
.capa .selo { display: inline-block; margin-top: 7mm; padding: 4pt 12pt; border-radius: 12pt; background: #fff3d6;
              color: #7a5300; font-weight: 700; font-size: 8.6pt; letter-spacing: .08em; border: 1px solid #f0d28c; }
.capa table { width: 100%; font-size: 9.6pt; text-align: left; border: 1px solid #d4e3e0; border-left: 5px solid #0b6c65; }
.capa table thead { display: none; }
.capa table td { padding: 5pt 9pt; background: #f7fbfa !important; }
.capa table td:first-child { width: 34%; }
.capa hr { display: none; }
"""

CABECALHO = """<div style="font-family:Inter,Arial,sans-serif;font-size:7pt;color:#55706c;width:100%;
 padding:0 15mm;display:flex;justify-content:space-between;"><span style="font-weight:700;color:#0e3b37">
 UNIFEI · ECOT11A</span><span>Pet Care — Especificação de Requisitos de Software · v2.0.0</span></div>"""
RODAPE = """<div style="font-family:Inter,Arial,sans-serif;font-size:7pt;color:#55706c;width:100%;
 padding:0 15mm;display:flex;justify-content:space-between;"><span>Laboratório de Engenharia de Software I —
 Entrega final (Aulas 7 e 8)</span><span>Página <span class="pageNumber"></span> de <span class="totalPages"></span></span></div>"""


def _origem(url: str) -> str:
    """URL do GitHub -> arquivo local de docs/img, quando existir."""
    nome = url.rsplit("/", 1)[-1]
    local = IMG_LOCAL / nome
    return local.as_uri() if "docs/img/" in url and local.exists() else url


def _figura(alt: str, url: str) -> str:
    largura = 100
    if "|" in alt:
        alt, _, n = alt.rpartition("|")
        largura = int(n)
    classe = "diagrama" if "/uml_" in url or "kanban" in url else ""
    return (f'<figure class="{classe}" style="width:{largura}%"><img src="{_origem(url)}" alt="{html.escape(alt)}">'
            f'<figcaption>{html.escape(alt)}</figcaption></figure>')


def converter(texto: str) -> str:
    padrao = re.compile(r"!\[([^\]]+)\]\(([^)]+)\)")
    linhas_saida, grupo = [], []

    def fechar_grupo():
        # figuras em linhas consecutivas ficam lado a lado
        if grupo:
            figs = "".join(grupo)
            linhas_saida.append(f'\n<div class="par">{figs}</div>\n' if len(grupo) > 1 else f"\n{figs}\n")
            grupo.clear()

    for linha in texto.splitlines():
        figuras = padrao.findall(linha)
        if figuras and padrao.sub("", linha).strip() == "":
            grupo.extend(_figura(a, u) for a, u in figuras)
        else:
            fechar_grupo()
            linhas_saida.append(linha)
    fechar_grupo()
    texto = "\n".join(linhas_saida)

    capa = ""
    m = re.search(r"<!-- capa -->(.*?)<!-- /capa -->", texto, re.S)
    if m:
        bloco = m.group(1)
        partes = re.split(r"(?m)^---\s*$", bloco)
        inst = markdown.markdown(partes[0], extensions=["tables"])
        meio = markdown.markdown(partes[1], extensions=["tables"])
        titulo, _, tabela = meio.partition("<table>")
        capa = (f'<section class="capa"><div><div class="faixa"></div>{inst}</div>'
                f'<div class="titulo">{titulo}<div class="selo">VERSÃO FINAL CONSOLIDADA · 2.0.0</div></div>'
                f'<div><table>{tabela}</div></section>')
        texto = texto.replace(m.group(0), "")

    corpo = markdown.markdown(texto, extensions=["tables", "fenced_code", "sane_lists"])
    # legendas "**Tabela N — ...**" ficam presas à tabela seguinte
    corpo = re.sub(r"<p><strong>(Tabela \d+[^<]*)</strong>([^<]*)</p>",
                   r'<p class="legenda-tabela">\1\2</p>', corpo)
    corpo = corpo.replace("<h2>Sumário</h2>\n<p>", '<h2>Sumário</h2>\n<p class="sumario">')
    return (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f"<body>{capa}{corpo}</body></html>")


def gerar_pdf(html_doc: str, destino: Path, html_tmp: Path) -> None:
    from playwright.sync_api import sync_playwright
    html_tmp.write_text(html_doc, encoding="utf-8")
    with sync_playwright() as p:
        opcoes = {"executable_path": os.environ["CHROMIUM_PATH"]} if os.environ.get("CHROMIUM_PATH") else {}
        navegador = p.chromium.launch(**opcoes)
        pagina = navegador.new_page()
        pagina.goto(html_tmp.as_uri(), wait_until="networkidle")
        pagina.pdf(path=str(destino), format="A4", print_background=True, display_header_footer=True,
                   header_template=CABECALHO, footer_template=RODAPE,
                   margin={"top": "17mm", "bottom": "16mm", "left": "0", "right": "0"})
        navegador.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("entrada"); ap.add_argument("saida")
    ap.add_argument("--ct13-status"); ap.add_argument("--ct13-resultado")
    args = ap.parse_args()
    texto = Path(args.entrada).read_text(encoding="utf-8")
    if args.ct13_status:
        texto = texto.replace("{{CT13_STATUS}}", args.ct13_status)
    if args.ct13_resultado:
        texto = texto.replace("{{CT13_RESULTADO}}", args.ct13_resultado)
    if "{{CT13_" in texto:
        sys.exit("O documento ainda tem marcadores {{CT13_...}}: informe --ct13-status e --ct13-resultado.")
    destino = Path(args.saida)
    gerar_pdf(converter(texto), destino, destino.with_suffix(".tmp.html"))
    destino.with_suffix(".tmp.html").unlink(missing_ok=True)
    print(f"PDF gerado: {destino}")


if __name__ == "__main__":
    main()
