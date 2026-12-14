#!/usr/bin/env python3
"""Génère le schéma AfricaShop en SVG et en source draw.io (diagrams.net).

Aucune dépendance externe. Modifier NOEDS/EDGES puis relancer:
    python generate_diagram.py
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).parent
W, H = 1600, 980

# id, label, x, y, w, h, remplissage, contour, conteneur ?
NODES = [
    ("user",    "Utilisateurs\n(mobile / web)",        40,  90, 160, 62, "#EDE7F6", "#5E35B1", False),
    ("cf",      "CloudFront + WAF\nHTTPS · cache · rate-limit", 250, 90, 250, 62, "#F8BBD0", "#880E4F", False),
    ("s3front", "S3 frontend\n(bucket privé, OAC)",   250, 300, 200, 62, "#C8E6C9", "#1B5E20", False),
    ("s3media", "S3 photos\n(URL pré-signée 5 min)", 250, 430, 200, 62, "#C8E6C9", "#1B5E20", False),
    ("vpc",     "VPC 10.0.0.0/16 — eu-west-3 (lab : us-east-1)", 100, 190, 1320, 650, "#E3F2FD", "#1565C0", True),
    ("nat",     "NAT Gateway\nsortie contrôlée",      150, 240, 150, 56, "#E1F5FE", "#0277BD", False),
    ("alb",     "ALB public\n10.0.1.0/24 + 10.0.2.0/24", 520, 235, 430, 58, "#E1F5FE", "#0277BD", False),
    ("app1",    "ASG — AZ a\n10.0.11.0/24\nt4g.medium · IMDSv2", 300, 390, 260, 76, "#FFE0B2", "#E65100", False),
    ("app2",    "ASG — AZ b\n10.0.12.0/24\nt4g.medium · IMDSv2", 900, 390, 260, 76, "#FFE0B2", "#E65100", False),
    ("rds",     "RDS PostgreSQL Multi-AZ\n10.0.21.0/24 + 10.0.22.0/24\nchiffré · PITR 7 j", 520, 550, 430, 82, "#C8E6C9", "#1B5E20", False),
    ("secrets", "Secrets\nManager",                  1470, 370, 120, 62, "#F8BBD0", "#880E4F", False),
    ("cw",      "CloudWatch\n4 alarmes +\ndashboard", 1470, 480, 120, 76, "#FFF9C4", "#F9A825", False),
    ("sns",     "SNS\névénements\ncommande",        1470, 600, 120, 76, "#EDE7F6", "#5E35B1", False),
]

# de, vers, libellé, points de passage (optionnels), couleur
EDGES = [
    ("user", "cf",      "1 · HTTPS",        [], "#5E35B1"),
    ("cf", "s3front",   "2 · OAC (pages)",  [(300, 190)], "#1B5E20"),
    ("cf", "s3media",   "3 · /media/*",     [(360, 190), (360, 400)], "#1B5E20"),
    ("cf", "alb",       "4 · /api/*",       [(510, 190), (730, 190)], "#0277BD"),
    ("alb", "app1",     "ALB → 8080",       [], "#0277BD"),
    ("alb", "app2",     "ALB → 8080",       [], "#0277BD"),
    ("app1", "rds",     "5 · PostgreSQL 5432", [], "#1B5E20"),
    ("app2", "rds",     "5 · PostgreSQL 5432", [], "#1B5E20"),
    ("app1", "secrets", "6 · secret DB",    [(1290, 420)], "#880E4F"),
    ("app1", "s3media", "PUT direct",       [(230, 420)], "#1B5E20"),
    ("app1", "cw",      "métriques",        [(1290, 470)], "#F9A825"),
    ("rds", "cw",       "CPU / PITR",       [(1290, 590)], "#F9A825"),
    ("app1", "sns",     "CommandeValidée",  [(1290, 640)], "#5E35B1"),
]

N = {n[0]: n for n in NODES}


def center(node_id):
    _, _, x, y, w, h, *_ = N[node_id]
    return x + w / 2, y + h / 2


def anchors(a, b):
    """Point de sortie / d'entrée selon la direction relative."""
    _, _, ax, ay, aw, ah, *_ = N[a]
    _, _, bx, by, bw, bh, *_ = N[b]
    acx, acy = ax + aw / 2, ay + ah / 2
    bcx, bcy = bx + bw / 2, by + bh / 2
    if abs(bcx - acx) > abs(bcy - acy):
        sx = ax + aw if bcx > acx else ax
        sy = acy
        ex = bx if bcx > acx else bx + bw
        ey = bcy
    else:
        sx = acx
        sy = ay + ah if bcy > acy else ay
        ex = bcx
        ey = by if bcy > acy else by + bh
    return (sx, sy), (ex, ey)


def svg():
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
         '<path d="M 0 0 L 10 5 L 0 10 z" fill="context-stroke"/></marker></defs>',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         '<text x="40" y="42" font-family="Segoe UI,Arial" font-size="26" font-weight="bold" fill="#263238">AfricaShop — architecture cible (M1)</text>',
         '<text x="40" y="68" font-family="Segoe UI,Arial" font-size="14" fill="#546E7A">Flux numérotés 1 à 6 · deux AZ · L3 : RDS mono-AZ, WAF désactivé</text>']

    for nid, label, x, y, w, h, fill, stroke, container in NODES:
        dash = ' stroke-dasharray="8 5"' if container else ''
        p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"{dash}/>')
        lines = label.split("\n")
        fsize = 15 if container else 13
        start = y + (h / 2 - (len(lines) - 1) * (fsize + 3) / 2)
        for i, line in enumerate(lines):
            weight = ' font-weight="bold"' if i == 0 and not container else ''
            p.append(f'<text x="{x + w / 2}" y="{start + i * (fsize + 3)}" text-anchor="middle" '
                     f'font-family="Segoe UI,Arial" font-size="{fsize}"{weight} fill="#263238">{escape(line)}</text>')

    for src, dst, label, way, color in EDGES:
        (sx, sy), (ex, ey) = anchors(src, dst)
        pts = [(sx, sy)] + way + [(ex, ey)]
        d = "M " + " L ".join(f"{px:.0f} {py:.0f}" for px, py in pts)
        p.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" marker-end="url(#arrow)"/>')
        mx, my = pts[len(pts) // 2]
        p.append(f'<text x="{mx + 6}" y="{my - 6}" font-family="Segoe UI,Arial" font-size="11" fill="{color}">{escape(label)}</text>')

    p.append('</svg>')
    return "\n".join(p)


def drawio():
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for nid, label, x, y, w, h, fill, stroke, container in NODES:
        style = ("rounded=1;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=%s;strokeWidth=2;" % (fill, stroke))
        if container:
            style += "dashed=1;swimlane=1;startSize=26;horizontal=1;collapsible=0;"
        cells.append(f'<mxCell id="{nid}" value="{escape(label).replace(chr(10), "&#10;")}" style="{style}" '
                     f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    for i, (src, dst, label, way, color) in enumerate(EDGES):
        pts = "".join(f'<mxPoint x="{px}" y="{py}" as="point"/>' for px, py in way)
        cells.append(f'<mxCell id="e{i}" value="{escape(label)}" style="edgeStyle=orthogonalEdgeStyle;rounded=1;'
                     f'html=1;strokeColor={color};strokeWidth=2;endArrow=block;" edge="1" parent="1" '
                     f'source="{src}" target="{dst}"><mxGeometry relative="1" as="geometry">'
                     f'<Array as="points">{pts}</Array></mxGeometry></mxCell>')
    return ('<mxfile host="app.diagrams.net" version="21.0.0"><diagram id="africashop" name="Architecture cible">'
            '<mxGraphModel dx="1600" dy="980" grid="0" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
            'fold="1" page="0" pageScale="1" pageWidth="1654" pageHeight="1169" math="0" shadow="0"><root>'
            + "".join(cells) + '</root></mxGraphModel></diagram></mxfile>')


(OUT / "architecture.svg").write_text(svg(), encoding="utf-8")
(OUT / "architecture.drawio").write_text(drawio(), encoding="utf-8")
print("Généré : architecture.svg et architecture.drawio")
