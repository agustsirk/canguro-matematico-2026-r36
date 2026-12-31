#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extrae los 264 reactivos oficiales del Canguro Matemático 2026 (10 niveles)
en recortes PNG nítidos y genera assets/bank_2026.json con las claves oficiales
de soluciones2026.xlsx.
"""

import json
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from typing import Dict, List, Tuple
import pymupdf
from PIL import Image, ImageChops

PDF_DIR = "/home/antigravity/upload/457dc046-f242-489f-8e33-6ad0c3589fc0"
XLSX_PATH = "/home/antigravity/.gemini/jetski/brain/6f92069d909b720becf377c87fc4a50f/browser_sandbox/downloads/soluciones2026.xlsx"
OUT_ROOT = "/home/antigravity/canguro-matematico-2026-r36/assets"

LEVELS = [
    {
        "id": "preecolier_1",
        "excel_name": "PreEcolier 1",
        "pdf": "preecolier-1-ace48r.pdf",
        "category": "Pre-Ecolier",
        "title": "Pre-Ecolier 1°",
        "subtitle": "Primer Grado · Primaria",
        "grade_tag": "1°",
        "expected_n": 12,
        "duration_min": 60,
        "accent": [244, 140, 48],
    },
    {
        "id": "preecolier_2",
        "excel_name": "PreEcolier 2",
        "pdf": "preecolier-2-8vtzjz.pdf",
        "category": "Pre-Ecolier",
        "title": "Pre-Ecolier 2°",
        "subtitle": "Segundo Grado · Primaria",
        "grade_tag": "2°",
        "expected_n": 24,
        "duration_min": 60,
        "accent": [236, 114, 62],
    },
    {
        "id": "ecolier_3",
        "excel_name": "Ecolier 3",
        "pdf": "ecolier-3-id8fgt.pdf",
        "category": "Ecolier",
        "title": "Ecolier 3°",
        "subtitle": "Tercer Grado · Primaria",
        "grade_tag": "3°",
        "expected_n": 24,
        "duration_min": 60,
        "accent": [48, 178, 118],
    },
    {
        "id": "ecolier_4",
        "excel_name": "Ecolier 4",
        "pdf": "ecolier-4-nrcqov.pdf",
        "category": "Ecolier",
        "title": "Ecolier 4°",
        "subtitle": "Cuarto Grado · ¡Nivel Iker!",
        "grade_tag": "4°",
        "expected_n": 24,
        "duration_min": 60,
        "accent": [34, 120, 238],
    },
    {
        "id": "benjamin_5",
        "excel_name": "Benjamin 5",
        "pdf": "benjamin-5-uzixgg.pdf",
        "category": "Benjamín",
        "title": "Benjamín 5°",
        "subtitle": "Quinto Grado · ¡Nivel Itzel!",
        "grade_tag": "5°",
        "expected_n": 30,
        "duration_min": 75,
        "accent": [156, 84, 224],
    },
    {
        "id": "benjamin_6",
        "excel_name": "Benjamin 6",
        "pdf": "benjamin-6-sp44cn.pdf",
        "category": "Benjamín",
        "title": "Benjamín 6°",
        "subtitle": "Sexto Grado · Primaria",
        "grade_tag": "6°",
        "expected_n": 30,
        "duration_min": 75,
        "accent": [216, 72, 136],
    },
    {
        "id": "cadet_7",
        "excel_name": "Cadet 7",
        "pdf": "cadet-7-cdg7i7.pdf",
        "category": "Cadete",
        "title": "Cadete 7°",
        "subtitle": "Sétimo Año · Secundaria",
        "grade_tag": "7°",
        "expected_n": 30,
        "duration_min": 75,
        "accent": [28, 166, 186],
    },
    {
        "id": "cadet_8",
        "excel_name": "Cadet 8",
        "pdf": "cadet-8-i2kqc2.pdf",
        "category": "Cadete",
        "title": "Cadete 8°",
        "subtitle": "Octavo Año · Secundaria",
        "grade_tag": "8°",
        "expected_n": 30,
        "duration_min": 75,
        "accent": [56, 132, 212],
    },
    {
        "id": "junior_9",
        "excel_name": "Junior 9",
        "pdf": "junior-9-p2s1zv.pdf",
        "category": "Junior",
        "title": "Junior 9°",
        "subtitle": "Noveno Año · Secundaria",
        "grade_tag": "9°",
        "expected_n": 30,
        "duration_min": 75,
        "accent": [218, 86, 62],
    },
    {
        "id": "junior_10y11",
        "excel_name": "Junior 10 y 11",
        "pdf": "junior-10y11-82wzux.pdf",
        "category": "Junior",
        "title": "Junior 10°–11°",
        "subtitle": "Décimo y Undécimo · Prepa",
        "grade_tag": "10–11°",
        "expected_n": 30,
        "duration_min": 75,
        "accent": [196, 148, 28],
    },
]


def col_to_idx(col: str) -> int:
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - ord("A") + 1)
    return n - 1


def load_excel_answers(path: str) -> Dict[str, Dict[int, str]]:
    answers: Dict[str, Dict[int, str]] = {}
    with zipfile.ZipFile(path) as z:
        ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        ss = []
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in root.findall("s:si", ns):
            ss.append("".join(t.text or "" for t in si.findall(".//s:t", ns)))
        sxml = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        for row in sxml.findall(".//s:row", ns):
            row_map: Dict[int, str] = {}
            for c in row.findall("s:c", ns):
                ref = c.attrib.get("r", "")
                m = re.match(r"([A-Z]+)", ref)
                if not m:
                    continue
                ci = col_to_idx(m.group(1))
                t = c.attrib.get("t")
                v = c.find("s:v", ns)
                if v is None:
                    continue
                val = ss[int(v.text)] if t == "s" else v.text
                row_map[ci] = val.strip()
            name = row_map.get(0, "")
            if name and name not in ("2026", "Respuestas"):
                qmap = {}
                for col_i, val in row_map.items():
                    if col_i >= 1 and val in ("A", "B", "C", "D", "E"):
                        qmap[col_i] = val
                answers[name] = qmap
    return answers


def clean_latex_accents(text: str) -> str:
    repl = [
        ("´a", "á"), ("´e", "é"), ("´ı", "í"), ("´i", "í"), ("´o", "ó"), ("´u", "ú"),
        ("´A", "Á"), ("´E", "É"), ("´I", "Í"), ("´O", "Ó"), ("´U", "Ú"),
        ("˜n", "ñ"), ("˜N", "Ñ"), ("¨u", "ü"), ("`e", "è"),
    ]
    for k, v in repl:
        text = text.replace(k, v)
    return re.sub(r"\s+", " ", text).strip()


def trim_whitespace(img: Image.Image, pad: int = 10) -> Image.Image:
    bg = Image.new("RGB", img.size, (255, 255, 255))
    diff = ImageChops.difference(img.convert("RGB"), bg)
    # Ignore near-white pixels
    gray = diff.convert("L").point(lambda x: 255 if x > 14 else 0)
    bbox = gray.getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    x0 = max(0, x0 - pad)
    y0 = max(0, y0 - pad)
    x1 = min(img.width, x1 + pad)
    y1 = min(img.height, y1 + pad)
    return img.crop((x0, y0, x1, y1))


def main() -> None:
    os.makedirs(OUT_ROOT, exist_ok=True)
    excel_ans = load_excel_answers(XLSX_PATH)

    bank = {
        "title": "Canguro Matemático 2026",
        "source": "KSF 2026 · Canguro Matemático Costarricense",
        "levels": [],
    }

    total_bytes = 0
    total_qs = 0
    anomalies = []

    for lvl in LEVELS:
        lvl_id = lvl["id"]
        q_dir = os.path.join(OUT_ROOT, "questions", lvl_id)
        os.makedirs(q_dir, exist_ok=True)

        doc = pymupdf.open(os.path.join(PDF_DIR, lvl["pdf"]))
        ans_map = excel_ans.get(lvl["excel_name"], {})

        cur_points = 3
        next_q = 1
        questions_meta = []

        for pno, page in enumerate(doc):
            if pno == 0:
                continue
            ptxt = page.get_text("text")
            if "Nombre completo del estudiante" in ptxt or "Fin de la prueba" in ptxt:
                continue

            d = page.get_text("dict")
            text_lines = []
            img_boxes = []
            for b in d["blocks"]:
                if b["type"] == 0:
                    for l in b["lines"]:
                        txt = "".join(s["text"] for s in l["spans"]).strip()
                        if txt:
                            text_lines.append((l["bbox"], txt))
                elif b["type"] == 1:
                    img_boxes.append(b["bbox"])

            text_lines.sort(key=lambda x: (round(x[0][1], 1), round(x[0][0], 1)))

            # Find points banners and question headers on this page
            banners: List[Tuple[float, float, int]] = []
            q_starts: List[Tuple[int, float, float, int]] = []  # (num, y0, y1, pts)

            for bbox, txt in text_lines:
                y0, y1 = bbox[1], bbox[3]
                if y0 < 50 or y0 > page.rect.height - 40:
                    continue
                pm = re.match(r"^([345])\s+puntos$", txt.strip(), re.I)
                if pm:
                    cur_points = int(pm.group(1))
                    banners.append((y0, y1, cur_points))
                    continue
                qm = re.match(r"^(\d{1,2})\.(?:\s|$)", txt)
                if qm and bbox[0] < 95:
                    num = int(qm.group(1))
                    if num == next_q:
                        q_starts.append((num, y0, y1, cur_points))
                        next_q += 1

            # Determine crop y-ranges for each question on this page
            for idx, (qnum, qy0, qy1, qpts) in enumerate(q_starts):
                # Ceiling: either page header bottom (52) or previous question / banner
                min_top = 52.0
                if idx > 0:
                    min_top = q_starts[idx - 1][2] + 4.0
                # If a points banner sits right above this question, ceiling is below banner
                for by0, by1, _ in banners:
                    if by1 <= qy0 + 2 and by1 > min_top:
                        min_top = by1 + 2.0

                # Floor: either next banner, next question, or page footer (h - 12, above 790pt page number)
                max_bot = page.rect.height - 12.0
                if idx + 1 < len(q_starts):
                    next_qy0 = q_starts[idx + 1][1]
                    max_bot = next_qy0 - 4.0
                    # Check if a banner sits between this q and next q
                    for by0, by1, _ in banners:
                        if qy0 < by0 < next_qy0:
                            max_bot = min(max_bot, by0 - 4.0)

                # Adjust top slightly upward if a side-image starts above qy0 (within [min_top, qy0])
                crop_top = max(min_top, qy0 - 6.0)
                for ib in img_boxes:
                    # Image belongs to this question if its vertical center is inside [min_top, max_bot]
                    # and it overlaps or starts near qy0
                    ic_y = 0.5 * (ib[1] + ib[3])
                    if qy0 - 18.0 <= ib[1] <= qy0 + 24.0 and ib[3] <= max_bot + 10.0 and ib[1] >= min_top:
                        crop_top = min(crop_top, max(min_top, ib[1] - 4.0))
                    # Avoid cutting into next question's elevated image
                    if idx + 1 < len(q_starts):
                        next_qy0 = q_starts[idx + 1][1]
                        if next_qy0 - 18.0 <= ib[1] < next_qy0 and ib[3] > next_qy0 + 10.0:
                            max_bot = min(max_bot, ib[1] - 4.0)

                crop_bot = max(crop_top + 30.0, max_bot)

                clip = pymupdf.Rect(34.0, crop_top, page.rect.width - 34.0, crop_bot)
                # Render at 2.0x for crisp zoom
                pix = page.get_pixmap(matrix=pymupdf.Matrix(2.0, 2.0), clip=clip, alpha=False)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                img = trim_whitespace(img, pad=10)

                # Cap width at 860px (sharp at 1x ~640px and 1.35x+ zoom)
                if img.width > 860:
                    nh = int(round(img.height * (860.0 / img.width)))
                    img = img.resize((860, max(1, nh)), Image.LANCZOS)

                # Quantize to crisp 64-color adaptive palette to keep PNG super small & sharp!
                q_img = img.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
                rel_path = f"questions/{lvl_id}/q{qnum:02d}.png"
                abs_path = os.path.join(OUT_ROOT, rel_path)
                q_img.save(abs_path, format="PNG", optimize=True)
                fsize = os.path.getsize(abs_path)
                total_bytes += fsize
                total_qs += 1

                # Extract clean summary text inside clip
                q_text_lines = [
                    txt for bbox, txt in text_lines
                    if bbox[1] >= crop_top - 2 and bbox[3] <= crop_bot + 2
                ]
                snippet = clean_latex_accents(" ".join(q_text_lines))[:140]

                ans = ans_map.get(qnum, "")
                note = ""
                if not ans and lvl_id == "preecolier_2" and qnum == 15:
                    ans = "A"
                    note = "Nota oficial KSF 2026: En el cuadernillo impreso hubo errata ('menos' en vez de 'más'). La diferencia entre el libro rojo y el azul es 3 páginas → (A)."

                if not ans:
                    anomalies.append(f"MISSING ANSWER: {lvl_id} Q{qnum}")
                if img.height < 60 or img.height > 1200:
                    anomalies.append(f"UNUSUAL HEIGHT: {lvl_id} Q{qnum} ({img.width}x{img.height})")

                questions_meta.append({
                    "num": qnum,
                    "points": qpts,
                    "answer": ans,
                    "image": rel_path,
                    "width": img.width,
                    "height": img.height,
                    "preview": snippet,
                    "note": note,
                })

        assert len(questions_meta) == lvl["expected_n"], f"{lvl_id}: got {len(questions_meta)} != {lvl['expected_n']}"
        bank["levels"].append({
            "id": lvl_id,
            "category": lvl["category"],
            "title": lvl["title"],
            "subtitle": lvl["subtitle"],
            "grade_tag": lvl["grade_tag"],
            "count": len(questions_meta),
            "duration_min": lvl["duration_min"],
            "accent": lvl["accent"],
            "questions": questions_meta,
        })
        pts_dist = {p: sum(1 for q in questions_meta if q["points"] == p) for p in (3, 4, 5)}
        print(f"OK {lvl_id:14s}: {len(questions_meta):2d} qs | pts={pts_dist}")

    with open(os.path.join(OUT_ROOT, "bank_2026.json"), "w", encoding="utf-8") as f:
        json.dump(bank, f, ensure_ascii=False, indent=2)

    print(f"\nTOTAL: {total_qs} questions | {total_bytes / (1024*1024):.2f} MB")
    print(f"Anomalies ({len(anomalies)}):")
    for a in anomalies[:20]:
        print("  -", a)

if __name__ == "__main__":
    main()
