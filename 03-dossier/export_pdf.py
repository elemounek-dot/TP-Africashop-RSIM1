#!/usr/bin/env python3
"""Convertit dossier.md en HTML prêt à imprimer, puis en PDF via Microsoft Edge.

Usage :
    python export_pdf.py
    # puis la commande Edge affichée par le script
"""
from pathlib import Path
import mistune

HERE = Path(__file__).parent
md = HERE / "dossier.md"
html = HERE / "dossier.html"

renderer = mistune.create_markdown(
    plugins=["table", "task_lists", "strikethrough", "url"]
)
body = renderer(md.read_text(encoding="utf-8"))

CSS = """
@page { size: A4; margin: 16mm 14mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10pt; color: #263238; line-height: 1.35; }
h1 { font-size: 20pt; color: #0d47a1; border-bottom: 3px solid #0d47a1; padding-bottom: 6px; }
h2 { font-size: 14pt; color: #1565c0; margin-top: 18pt; border-bottom: 1px solid #90caf9; padding-bottom: 3px; }
h3 { font-size: 11pt; color: #37474f; }
table { border-collapse: collapse; width: 100%; margin: 8pt 0; font-size: 8.5pt; }
th, td { border: 1px solid #90a4ae; padding: 4pt 5pt; vertical-align: top; }
th { background: #e3f2fd; text-align: left; }
tr:nth-child(even) td { background: #fafafa; }
code { background: #eceff1; padding: 1pt 3pt; border-radius: 3px; font-size: 8.5pt; }
pre { background: #eceff1; padding: 8pt; border-left: 3px solid #1565c0; white-space: pre-wrap; }
blockquote { border-left: 3px solid #90caf9; margin-left: 0; padding-left: 10pt; color: #546e7a; }
ul, ol { margin: 4pt 0 8pt 0; }
hr { border: none; border-top: 1px solid #cfd8dc; margin: 12pt 0; }
"""

doc = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<title>AfricaShop — Dossier d'architecture</title><style>{CSS}</style></head>
<body>{body}</body></html>"""
html.write_text(doc, encoding="utf-8")
print(f"HTML généré : {html}")
print("PDF : msedge --headless=new --disable-gpu --no-first-run --print-to-pdf=... dossier.html")
