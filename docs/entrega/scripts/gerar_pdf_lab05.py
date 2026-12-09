"""Gera docs/entrega/Lab05S01_Moeda_Estudantil.pdf a partir de RELATORIO_Lab05S01.md (Markdown -> HTML -> PDF).

Uso: python docs/entrega/scripts/gerar_pdf_lab05.py .  [caminho-do-chrome]
Requer: pip install markdown; Google Chrome/Chromium (headless).
"""
import base64
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import markdown

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
entrega = root / "docs/entrega"
md = (entrega / "RELATORIO_Lab05S01.md").read_text(encoding="utf-8")

corpo = markdown.markdown(md, extensions=["tables", "fenced_code"])


def embutir(m: re.Match) -> str:
    alt, src = m.group(1), m.group(2)
    b64 = base64.b64encode((entrega / src).resolve().read_bytes()).decode()
    return f'<figure><img src="data:image/png;base64,{b64}" alt="{alt}"><figcaption>{alt}</figcaption></figure>'


corpo = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>', embutir, corpo)

css = """
@page { size: A4; margin: 15mm 14mm 16mm; }
body { font-family: "Segoe UI", Helvetica, Arial, sans-serif; color: #1f2933; font-size: 10pt; line-height: 1.45; }
h1 { font-size: 19pt; color: #2F5597; border-bottom: 3px solid #2F5597; padding-bottom: 6px; margin: 0 0 8px; }
h2 { font-size: 13.5pt; color: #2F5597; border-bottom: 1px solid #d9e2ec; padding-bottom: 2px; margin: 20px 0 6px;
     page-break-after: avoid; }
h3 { font-size: 11pt; color: #1B2333; margin: 14px 0 4px; page-break-after: avoid; }
p, li { text-align: left; }
a { color: #2F5597; }
code { font-family: Consolas, "DejaVu Sans Mono", monospace; font-size: 8.8pt; background: #F3F4F6; padding: 0 2px; border-radius: 2px; }
pre { background: #F5F7FA; border: 1px solid #d9e2ec; padding: 8px; font-size: 8pt; line-height: 1.3; white-space: pre-wrap; }
pre code { background: none; font-size: 8pt; }
table { border-collapse: collapse; width: 100%; font-size: 8.8pt; margin: 6px 0 10px; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #cbd2d9; padding: 4px 5px; text-align: left; vertical-align: top; }
th { background: #2F5597; color: #fff; }
tr:nth-child(even) td { background: #F5F7FA; }
hr { border: 0; page-break-after: always; margin: 0; }
figure { margin: 8px 0 12px; text-align: center; page-break-inside: avoid; }
figure img { max-width: 100%; max-height: 225mm; border: 1px solid #d9e2ec; }
figcaption { font-size: 8.5pt; color: #52606d; margin-top: 3px; font-style: italic; }
"""
doc = (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
       f'<title>Lab05S01 - Sistema de Moeda Estudantil</title><style>{css}</style></head><body>{corpo}</body></html>')

html_path = pathlib.Path(tempfile.gettempdir()) / "Lab05S01.html"
html_path.write_text(doc, encoding="utf-8")
pdf = entrega / "Lab05S01_Moeda_Estudantil.pdf"

chrome = sys.argv[2] if len(sys.argv) > 2 else (
    shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    or r"C:\Program Files\Google\Chrome\Application\chrome.exe")
subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
                f"--print-to-pdf={pdf}", html_path.as_uri()], check=True, timeout=180,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
assert pdf.stat().st_size > 50_000, "PDF parece vazio"
print(pdf)
