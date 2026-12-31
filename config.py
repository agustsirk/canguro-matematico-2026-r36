# -*- coding: utf-8 -*-
"""
Configuración central de 'Canguro Matemático 2026' para R36 Ultra (720x720, ArkOS/Pygame).

Cuaderno interactivo de Olimpiada con los 10 exámenes oficiales KSF 2026 (1° a 11° grado,
264 reactivos con sus figuras originales), 4 modos creativos, pizarra borrador integrada,
lupa de alta definición, 5 temas visuales, 2 transiciones de hoja y diplomas imprimibles Wi-Fi.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

SCREEN_W = 720
SCREEN_H = 720
FPS = 60

APP_TITLE = "Canguro Matemático 2026 — Cuaderno de Olimpiada"
APP_SHORT = "Canguro Matemático 2026"
APP_SUBTITLE = "KSF 2026 · 10 Niveles Oficiales (1° a 11°) · 264 Retos"

# Geometría de la hoja de libreta dentro de la pantalla cuadrada 720x720
SPIRAL_W = 38
HEADER_H = 54
FOOTER_H = 40
PAGE_LEFT = SPIRAL_W + 6
PAGE_RIGHT = SCREEN_W - 8
PAGE_TOP = HEADER_H + 4
PAGE_BOTTOM = SCREEN_H - FOOTER_H - 4
PAGE_W = PAGE_RIGHT - PAGE_LEFT
PAGE_H = PAGE_BOTTOM - PAGE_TOP

# Opciones de respuesta estándar Canguro
OPTION_LETTERS: Tuple[str, ...] = ("A", "B", "C", "D", "E")

# Perfiles familiares preconfigurados (cada uno guarda su propio progreso, medallas y récords)
DEFAULT_PROFILES: List[Dict[str, str]] = [
    {
        "id": "iker",
        "name": "Iker",
        "full_name": "Iker Agustín Aragón Castillo",
        "grade": "4° A · Ecolier 4°",
        "default_level": "ecolier_4",
    },
    {
        "id": "itzel",
        "name": "Itzel",
        "full_name": "Itzel Aragón Castillo",
        "grade": "5° B · Benjamín 5°",
        "default_level": "benjamin_5",
    },
    {
        "id": "papa",
        "name": "Papá / Pro",
        "full_name": "Agustín · Reto Olimpiada",
        "grade": "Junior 10°–11°",
        "default_level": "junior_10y11",
    },
    {
        "id": "libre",
        "name": "Invitado",
        "full_name": "Participante Canguro 2026",
        "grade": "Todos los niveles (1°–11°)",
        "default_level": "preecolier_1",
    },
]

# Colores por bloque de puntaje oficial KSF
POINTS_COLORS: Dict[int, Tuple[int, int, int]] = {
    3: (38, 168, 108),   # Verde: 3 puntos
    4: (34, 118, 232),   # Azul:  4 puntos
    5: (218, 72, 104),   # Rojo/Magenta: 5 puntos
}

# Colores de medallas
MEDAL_SPECS: List[Dict[str, object]] = [
    {
        "id": "gran_canguro",
        "name": "Gran Canguro",
        "min_ratio": 0.90,
        "rgb": (255, 206, 48),
        "rim": (196, 128, 14),
        "badge": "★★★",
    },
    {
        "id": "oro",
        "name": "Medalla de Oro",
        "min_ratio": 0.78,
        "rgb": (248, 194, 52),
        "rim": (182, 122, 18),
        "badge": "★★",
    },
    {
        "id": "plata",
        "name": "Medalla de Plata",
        "min_ratio": 0.62,
        "rgb": (196, 210, 228),
        "rim": (110, 128, 152),
        "badge": "★",
    },
    {
        "id": "bronce",
        "name": "Medalla de Bronce",
        "min_ratio": 0.45,
        "rgb": (222, 142, 82),
        "rim": (146, 78, 34),
        "badge": "●",
    },
    {
        "id": "participacion",
        "name": "Explorador Canguro",
        "min_ratio": 0.0,
        "rgb": (96, 166, 236),
        "rim": (40, 96, 168),
        "badge": "✦",
    },
]

# Paleta para la Pizarra Borrador Mágica integrada en cualquier pregunta
SCRATCH_COLORS: List[Tuple[str, Tuple[int, int, int]]] = [
    ("Azul Tinta", (26, 92, 224)),
    ("Rojo Marca", (222, 54, 72)),
    ("Verde Paso", (32, 162, 92)),
    ("Naranja Nota", (236, 126, 30)),
    ("Negro Lápiz", (28, 34, 46)),
]

# 5 temas visuales inspirados en la Olimpiada Canguro y las libretas R36 Ultra
THEMES: List[Dict[str, object]] = [
    {
        "id": "olimpiada_canguro",
        "name": "Olimpiada Canguro",
        "cover_bg": (236, 124, 34),
        "cover_accent": (28, 66, 152),
        "cover_trim": (255, 224, 96),
        "desk_bg": (28, 36, 62),
        "paper_bg": (254, 252, 246),
        "grid_line": (224, 230, 240),
        "margin_line": (236, 134, 72),
        "spiral_ring": (238, 126, 38),
        "spiral_hole": (48, 38, 34),
        "ink": (24, 32, 50),
        "muted": (92, 102, 124),
        "accent": (224, 108, 22),
        "accent2": (30, 108, 224),
        "card_bg": (246, 248, 254),
        "card_border": (196, 206, 226),
        "success": (34, 166, 98),
        "danger": (220, 58, 76),
        "portal_a": (248, 146, 44),
        "portal_b": (64, 184, 252),
    },
    {
        "id": "azul_panda",
        "name": "Azul Panda (Iker)",
        "cover_bg": (34, 118, 228),
        "cover_accent": (20, 52, 126),
        "cover_trim": (94, 222, 248),
        "desk_bg": (14, 34, 72),
        "paper_bg": (247, 251, 255),
        "grid_line": (204, 224, 246),
        "margin_line": (58, 144, 242),
        "spiral_ring": (42, 134, 248),
        "spiral_hole": (24, 42, 76),
        "ink": (20, 32, 54),
        "muted": (80, 102, 134),
        "accent": (28, 106, 232),
        "accent2": (30, 174, 196),
        "card_bg": (234, 244, 255),
        "card_border": (112, 168, 232),
        "success": (38, 172, 104),
        "danger": (222, 64, 82),
        "portal_a": (42, 140, 255),
        "portal_b": (86, 234, 255),
    },
    {
        "id": "magia_itzel",
        "name": "Morado Mágico (Itzel)",
        "cover_bg": (132, 74, 214),
        "cover_accent": (222, 68, 142),
        "cover_trim": (118, 236, 210),
        "desk_bg": (42, 22, 74),
        "paper_bg": (253, 250, 255),
        "grid_line": (228, 216, 246),
        "margin_line": (214, 104, 168),
        "spiral_ring": (152, 86, 228),
        "spiral_hole": (48, 28, 76),
        "ink": (34, 26, 54),
        "muted": (104, 92, 132),
        "accent": (136, 68, 218),
        "accent2": (218, 66, 138),
        "card_bg": (245, 238, 254),
        "card_border": (184, 152, 228),
        "success": (38, 174, 118),
        "danger": (224, 62, 92),
        "portal_a": (166, 94, 255),
        "portal_b": (104, 238, 214),
    },
    {
        "id": "bosque_australiano",
        "name": "Bosque Australiano",
        "cover_bg": (44, 158, 108),
        "cover_accent": (24, 72, 54),
        "cover_trim": (250, 214, 76),
        "desk_bg": (18, 52, 38),
        "paper_bg": (251, 254, 249),
        "grid_line": (212, 234, 218),
        "margin_line": (72, 180, 114),
        "spiral_ring": (42, 152, 96),
        "spiral_hole": (30, 56, 44),
        "ink": (24, 42, 34),
        "muted": (86, 112, 98),
        "accent": (34, 148, 92),
        "accent2": (226, 138, 36),
        "card_bg": (238, 250, 242),
        "card_border": (132, 196, 154),
        "success": (36, 168, 92),
        "danger": (220, 64, 76),
        "portal_a": (66, 220, 142),
        "portal_b": (252, 206, 72),
    },
    {
        "id": "galaxia_nocturna",
        "name": "Galaxia Nocturna",
        "cover_bg": (24, 34, 68),
        "cover_accent": (58, 148, 246),
        "cover_trim": (255, 214, 84),
        "desk_bg": (10, 14, 28),
        "paper_bg": (242, 246, 254),
        "grid_line": (204, 216, 240),
        "margin_line": (82, 132, 238),
        "spiral_ring": (72, 196, 248),
        "spiral_hole": (20, 30, 58),
        "ink": (20, 28, 52),
        "muted": (84, 98, 132),
        "accent": (46, 118, 238),
        "accent2": (132, 84, 232),
        "card_bg": (232, 240, 254),
        "card_border": (122, 152, 216),
        "success": (36, 174, 114),
        "danger": (224, 68, 90),
        "portal_a": (86, 218, 255),
        "portal_b": (176, 98, 255),
    },
]

RAINBOW_STRIPES: List[Tuple[int, int, int]] = [
    (246, 138, 44),
    (250, 204, 58),
    (52, 186, 118),
    (46, 166, 238),
    (138, 86, 224),
    (230, 74, 126),
]
