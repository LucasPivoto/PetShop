# Documento final (ERS v2.1.0)

- `Documento_Final_Pet_Care.md` — fonte da Especificação de Requisitos de Software.
  As figuras ficam em `docs/img` e são referenciadas pelo endereço do GitHub.
- `gerar_documento.py` — gera o PDF diagramado a partir do Markdown:

```bash
python -m pip install markdown playwright
python -m playwright install chromium
python docs/ers/gerar_documento.py docs/ers/Documento_Final_Pet_Care.md Documento_Final_Pet_Care.pdf
```
