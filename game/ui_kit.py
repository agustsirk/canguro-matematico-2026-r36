# -*- coding: utf-8 -*-
"""
Kit visual creativo de 'Canguro Matemático 2026' (720x720, estilo Cuaderno de Olimpiada).

Incluye:
  - Hoja cuadriculada escolar con espiral y encabezado de Olimpiada
  - Canguro Olímpico Vectorial animado (salto suave, banda deportiva y medalla)
  - Mini Canguro de esquina, Medallas vectoriales, Estrellas y Símbolos Matemáticos
  - Confeti animado y Sello de Olimpiada ('¡GRAN SALTO!' / '¡MEDALLA CANGURO!')
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple
import pygame

from config import (
    FOOTER_H,
    HEADER_H,
    PAGE_LEFT,
    PAGE_RIGHT,
    PAGE_TOP,
    PAGE_W,
    RAINBOW_STRIPES,
    SCREEN_H,
    SCREEN_W,
    SPIRAL_W,
)


class ParticulaConfeti:
    """Chispa/confeti de celebración cuando el estudiante logra un acierto o medalla."""

    def __init__(self, x: float, y: float, rng: random.Random) -> None:
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(80.0, 270.0)
        self.x = x
        self.y = y
        self.vx = math.cos(ang) * spd
        self.vy = math.sin(ang) * spd - 95.0
        self.color = rng.choice(RAINBOW_STRIPES)
        self.life = rng.uniform(0.65, 1.35)
        self.size = rng.randint(4, 8)

    def update(self, dt: float) -> bool:
        self.life -= dt
        self.vy += 320.0 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        return self.life > 0.0

    def draw(self, surf: pygame.Surface) -> None:
        if self.life <= 0:
            return
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.size)


class DibujadorCuaderno:
    """Servicios gráficos compartidos por todas las pantallas de Canguro Matemático 2026."""

    def __init__(self) -> None:
        self._fonts: Dict[Tuple[int, bool], pygame.font.Font] = {}
        self.particulas: List[ParticulaConfeti] = []
        self._rng = random.Random(2026)
        self.sello_timer: float = 0.0
        self.sello_linea1: str = "¡EXCELENTE SALTO!"
        self.sello_linea2: str = "CANGURO 2026 ★"
        self.toast_timer: float = 0.0
        self.toast_texto: str = ""
        self.toast_color: Tuple[int, int, int] = (34, 166, 98)

    def font(self, size: int, bold: bool = False) -> pygame.font.Font:
        key = (size, bold)
        if key not in self._fonts:
            for family in ("DejaVu Sans", "Liberation Sans", "Ubuntu", "Arial", None):
                try:
                    f = pygame.font.SysFont(family, size, bold=bold)
                    if f is not None:
                        self._fonts[key] = f
                        break
                except Exception:
                    continue
            if key not in self._fonts:
                self._fonts[key] = pygame.font.Font(None, size)
        return self._fonts[key]

    def lanzar_confeti(self, count: int = 28, cx: float = SCREEN_W * 0.52, cy: float = SCREEN_H * 0.45) -> None:
        for _ in range(count):
            self.particulas.append(ParticulaConfeti(cx, cy, self._rng))

    def lanzar_sello(self, linea1: str = "¡MEDALLA CANGURO!", linea2: str = "OLIMPIADA 2026 ★") -> None:
        self.sello_linea1 = linea1
        self.sello_linea2 = linea2
        self.sello_timer = 2.2
        self.lanzar_confeti(44)

    def mostrar_aviso(self, texto: str, color: Tuple[int, int, int] = (34, 166, 98), dur: float = 1.5) -> None:
        self.toast_texto = texto
        self.toast_color = color
        self.toast_timer = dur

    def update(self, dt: float) -> None:
        if self.sello_timer > 0:
            self.sello_timer = max(0.0, self.sello_timer - dt)
        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)
        if self.particulas:
            self.particulas = [p for p in self.particulas if p.update(dt)]

    def draw_card(
        self,
        surf: pygame.Surface,
        rect: pygame.Rect,
        bg: Tuple[int, int, int],
        border: Tuple[int, int, int],
        border_w: int = 2,
        radius: int = 12,
    ) -> None:
        pygame.draw.rect(surf, bg, rect, border_radius=radius)
        if border_w > 0:
            pygame.draw.rect(surf, border, rect, border_w, border_radius=radius)

    def draw_star(self, surf: pygame.Surface, cx: int, cy: int, r: int, color: Tuple[int, int, int]) -> None:
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            rad = r if i % 2 == 0 else max(2, int(r * 0.44))
            pts.append((cx + int(math.cos(ang) * rad), cy + int(math.sin(ang) * rad)))
        pygame.draw.polygon(surf, color, pts)

    def draw_mini_canguro(self, surf: pygame.Surface, cx: int, cy: int, scale: float = 1.0) -> None:
        """Dibuja un ícono amigable de cabecita de Canguro Olímpico."""
        s = scale
        fur = (232, 134, 48)
        fur_light = (250, 206, 152)
        dark = (48, 32, 24)
        band = (28, 102, 232)

        # Orejas largas de canguro
        ear_l = pygame.Rect(int(cx - 12 * s), int(cy - 24 * s), int(9 * s), int(20 * s))
        ear_r = pygame.Rect(int(cx + 3 * s), int(cy - 24 * s), int(9 * s), int(20 * s))
        pygame.draw.ellipse(surf, fur, ear_l)
        pygame.draw.ellipse(surf, fur, ear_r)
        pygame.draw.ellipse(surf, fur_light, ear_l.inflate(int(-4 * s), int(-6 * s)))
        pygame.draw.ellipse(surf, fur_light, ear_r.inflate(int(-4 * s), int(-6 * s)))

        # Cabeza ovalada
        head = pygame.Rect(int(cx - 15 * s), int(cy - 12 * s), int(30 * s), int(24 * s))
        pygame.draw.ellipse(surf, fur, head)
        pygame.draw.ellipse(surf, dark, head, max(1, int(1.5 * s)))

        # Banda olímpica azul en la frente
        pygame.draw.rect(
            surf,
            band,
            pygame.Rect(int(cx - 13 * s), int(cy - 9 * s), int(26 * s), max(3, int(5 * s))),
            border_radius=max(1, int(2 * s)),
        )

        # Hocico claro y nariz
        snout = pygame.Rect(int(cx - 8 * s), int(cy - 1 * s), int(16 * s), int(11 * s))
        pygame.draw.ellipse(surf, fur_light, snout)
        pygame.draw.circle(surf, dark, (int(cx), int(cy + 2 * s)), max(2, int(2.6 * s)))

        # Ojos brillantes
        pygame.draw.circle(surf, dark, (int(cx - 6 * s), int(cy - 2 * s)), max(2, int(2.3 * s)))
        pygame.draw.circle(surf, dark, (int(cx + 6 * s), int(cy - 2 * s)), max(2, int(2.3 * s)))
        pygame.draw.circle(surf, (255, 255, 255), (int(cx - 5 * s), int(cy - 3 * s)), max(1, int(1 * s)))
        pygame.draw.circle(surf, (255, 255, 255), (int(cx + 7 * s), int(cy - 3 * s)), max(1, int(1 * s)))

    def draw_canguro_olimpico(
        self,
        surf: pygame.Surface,
        cx: int,
        cy: int,
        scale: float = 1.0,
        phase: float = 0.0,
    ) -> None:
        """Ilustración vectorial animada del Canguro Olímpico saltando en la portada."""
        hop = int(math.sin(phase * 3.2) * 7 * scale)
        y = cy + hop
        s = scale
        fur = (232, 134, 48)
        fur_dark = (188, 92, 24)
        belly = (252, 224, 178)
        outline = (44, 28, 22)

        # Sombra elástica en el piso
        sh_w = int((56 - hop * 0.6) * s)
        pygame.draw.ellipse(surf, (24, 34, 60), (cx - sh_w // 2, int(cy + 46 * s), sh_w, int(12 * s)))

        # Cola curva fuerte
        tail_pts = [
            (int(cx - 18 * s), int(y + 18 * s)),
            (int(cx - 46 * s), int(y + 24 * s)),
            (int(cx - 56 * s), int(y + 10 * s)),
            (int(cx - 48 * s), int(y + 34 * s)),
            (int(cx - 14 * s), int(y + 32 * s)),
        ]
        pygame.draw.polygon(surf, fur_dark, tail_pts)
        pygame.draw.polygon(surf, outline, tail_pts, 2)

        # Patas traseras listas para saltar
        leg_l = pygame.Rect(int(cx - 20 * s), int(y + 22 * s), int(18 * s), int(24 * s))
        leg_r = pygame.Rect(int(cx + 4 * s), int(y + 22 * s), int(18 * s), int(24 * s))
        pygame.draw.ellipse(surf, fur_dark, leg_l)
        pygame.draw.ellipse(surf, fur_dark, leg_r)
        # Pies largos
        pygame.draw.rect(surf, fur, (int(cx - 18 * s), int(y + 38 * s), int(24 * s), int(9 * s)), border_radius=4)
        pygame.draw.rect(surf, fur, (int(cx + 4 * s), int(y + 38 * s), int(24 * s), int(9 * s)), border_radius=4)

        # Cuerpo y marsupio (bolsa)
        body = pygame.Rect(int(cx - 22 * s), int(y - 6 * s), int(44 * s), int(44 * s))
        pygame.draw.ellipse(surf, fur, body)
        pygame.draw.ellipse(surf, outline, body, 2)
        pouch = pygame.Rect(int(cx - 13 * s), int(y + 6 * s), int(26 * s), int(26 * s))
        pygame.draw.ellipse(surf, belly, pouch)
        pygame.draw.arc(surf, fur_dark, pouch, math.radians(15), math.radians(165), 2)

        # Cinta y medalla dorada colgando en el pecho
        pygame.draw.line(surf, (34, 114, 236), (int(cx - 8 * s), int(y - 4 * s)), (cx, int(y + 10 * s)), max(2, int(3 * s)))
        pygame.draw.line(surf, (34, 114, 236), (int(cx + 8 * s), int(y - 4 * s)), (cx, int(y + 10 * s)), max(2, int(3 * s)))
        pygame.draw.circle(surf, (252, 206, 52), (cx, int(y + 13 * s)), max(4, int(8 * s)))
        pygame.draw.circle(surf, (186, 122, 16), (cx, int(y + 13 * s)), max(4, int(8 * s)), 2)

        # Brazos alegres sosteniendo lápiz / saludando
        arm_wave = int(math.sin(phase * 4.5) * 4 * s)
        pygame.draw.line(surf, fur_dark, (int(cx - 16 * s), int(y + 4 * s)), (int(cx - 32 * s), int(y - 4 * s + arm_wave)), max(3, int(6 * s)))
        pygame.draw.line(surf, fur_dark, (int(cx + 16 * s), int(y + 4 * s)), (int(cx + 34 * s), int(y - 8 * s - arm_wave)), max(3, int(6 * s)))

        # Cabeza olímpica
        self.draw_mini_canguro(surf, cx, int(y - 24 * s), scale=1.42 * s)

    def draw_medalla(
        self,
        surf: pygame.Surface,
        cx: int,
        cy: int,
        r: int,
        rgb: Tuple[int, int, int],
        rim: Tuple[int, int, int],
    ) -> None:
        """Dibuja una medalla olímpica con listones y estrella central."""
        pygame.draw.polygon(
            surf,
            (218, 56, 74),
            [(cx - r // 2, cy + r // 2), (cx - int(r * 0.85), cy + int(r * 1.65)), (cx - r // 6, cy + int(r * 1.35))],
        )
        pygame.draw.polygon(
            surf,
            (32, 108, 232),
            [(cx + r // 2, cy + r // 2), (cx + int(r * 0.85), cy + int(r * 1.65)), (cx + r // 6, cy + int(r * 1.35))],
        )
        pygame.draw.circle(surf, rim, (cx, cy), r)
        pygame.draw.circle(surf, rgb, (cx, cy), max(4, r - 5))
        pygame.draw.circle(surf, (255, 255, 255), (cx, cy), max(3, r - 9), 2)
        self.draw_star(surf, cx, cy, max(4, int(r * 0.48)), (255, 255, 255))

    def draw_notebook_shell(
        self,
        surf: pygame.Surface,
        theme: Dict[str, object],
        titulo: str,
        categoria: str,
        meta_top: str,
        meta_bot: str,
        con_cuadricula: bool = True,
    ) -> None:
        """Dibuja el cuaderno de espiral 720x720 con papel cuadriculado y encabezado."""
        surf.fill(theme["desk_bg"])

        sheet = pygame.Rect(SPIRAL_W - 6, 5, SCREEN_W - SPIRAL_W + 2, SCREEN_H - 10)
        pygame.draw.rect(surf, (12, 18, 34), sheet.move(3, 4), border_radius=12)
        pygame.draw.rect(surf, theme["paper_bg"], sheet, border_radius=12)

        if con_cuadricula:
            gc = theme["grid_line"]
            for gx in range(PAGE_LEFT, PAGE_RIGHT, 24):
                pygame.draw.line(surf, gc, (gx, 12), (gx, SCREEN_H - 12), 1)
            for gy in range(HEADER_H, SCREEN_H - 12, 24):
                pygame.draw.line(surf, gc, (PAGE_LEFT, gy), (PAGE_RIGHT, gy), 1)

        pygame.draw.line(surf, theme["margin_line"], (PAGE_LEFT + 10, 10), (PAGE_LEFT + 10, SCREEN_H - 10), 2)

        # Espiral del cuaderno
        ring_col = theme["spiral_ring"]
        hole_col = theme["spiral_hole"]
        for ry in range(26, SCREEN_H - 16, 28):
            pygame.draw.circle(surf, hole_col, (SPIRAL_W + 5, ry), 4)
            pygame.draw.arc(
                surf,
                ring_col,
                pygame.Rect(3, ry - 8, SPIRAL_W + 4, 16),
                math.radians(-40),
                math.radians(220),
                4,
            )

        # Encabezado
        hdr = pygame.Rect(PAGE_LEFT + 4, 8, PAGE_W - 8, HEADER_H - 8)
        self.draw_card(surf, hdr, theme["card_bg"], theme["card_border"], 2, 10)

        cat_colors = {
            "NIVELES": (236, 124, 34),
            "PRÁCTICA": (34, 166, 98),
            "SIMULACRO": (220, 58, 76),
            "RELÁMPAGO": (148, 76, 224),
            "BOLETA": (30, 108, 224),
            "TROFEOS": (214, 152, 24),
            "PIZARRA": (28, 164, 178),
        }
        cat_bg = cat_colors.get(categoria, theme["accent"])
        cs = self.font(11, bold=True).render(categoria, True, (255, 255, 255))
        crect = pygame.Rect(hdr.x + 8, hdr.y + 11, cs.get_width() + 14, 24)
        pygame.draw.rect(surf, cat_bg, crect, border_radius=7)
        surf.blit(cs, (crect.x + 7, crect.y + 5))

        # Título autoajustado
        tsize = 17
        ts = self.font(tsize, bold=True).render(titulo, True, theme["ink"])
        max_w = hdr.width - crect.width - 210
        while ts.get_width() > max_w and tsize > 12:
            tsize -= 1
            ts = self.font(tsize, bold=True).render(titulo, True, theme["ink"])
        surf.blit(ts, (crect.right + 10, hdr.centery - ts.get_height() // 2))

        # Mini canguro en esquina derecha
        self.draw_mini_canguro(surf, hdr.right - 22, hdr.centery + 2, scale=0.64)

        rx = hdr.right - 44
        m1 = self.font(12, bold=True).render(meta_top, True, theme["ink"])
        m2 = self.font(11, bold=True).render(meta_bot, True, theme["accent"])
        surf.blit(m1, (rx - m1.get_width(), hdr.y + 6))
        surf.blit(m2, (rx - m2.get_width(), hdr.y + 24))

    def draw_footer(self, surf: pygame.Surface, theme: Dict[str, object], hints: str) -> None:
        bar = pygame.Rect(PAGE_LEFT + 4, SCREEN_H - FOOTER_H - 4, PAGE_W - 8, FOOTER_H - 2)
        self.draw_card(surf, bar, theme["card_bg"], theme["card_border"], 2, 9)
        fsize = 13
        txt = self.font(fsize, bold=True).render(hints, True, theme["ink"])
        while txt.get_width() > bar.width - 16 and fsize > 10:
            fsize -= 1
            txt = self.font(fsize, bold=True).render(hints, True, theme["ink"])
        surf.blit(txt, (bar.centerx - txt.get_width() // 2, bar.centery - txt.get_height() // 2))

    def draw_overlays(self, surf: pygame.Surface) -> None:
        for p in self.particulas:
            p.draw(surf)

        if self.toast_timer > 0 and self.toast_texto:
            f = self.font(16, bold=True)
            ts = f.render(self.toast_texto, True, (255, 255, 255))
            box = pygame.Rect(0, 0, min(PAGE_W - 14, ts.get_width() + 28), 34)
            box.center = (SCREEN_W // 2 + 14, PAGE_TOP + 22)
            pygame.draw.rect(surf, self.toast_color, box, border_radius=11)
            pygame.draw.rect(surf, (255, 255, 255), box, 2, border_radius=11)
            surf.blit(ts, (box.centerx - ts.get_width() // 2, box.centery - ts.get_height() // 2))

        if self.sello_timer > 0:
            pop = min(1.0, (2.2 - self.sello_timer) / 0.16)
            scale = 1.42 - 0.42 * pop
            stamp = pygame.Surface((376, 130), pygame.SRCALPHA)
            crimson = (214, 42, 66, 236)
            fill = (255, 244, 236, 238)
            pygame.draw.rect(stamp, fill, (8, 8, 360, 114), border_radius=18)
            pygame.draw.rect(stamp, crimson, (8, 8, 360, 114), 5, border_radius=18)
            pygame.draw.rect(stamp, crimson, (15, 15, 346, 100), 2, border_radius=13)
            self.draw_mini_canguro(stamp, 56, 66, scale=1.05)

            max_tw = 248
            s1 = 17
            t1 = self.font(s1, bold=True).render(self.sello_linea1, True, (206, 36, 62))
            while t1.get_width() > max_tw and s1 > 12:
                s1 -= 1
                t1 = self.font(s1, bold=True).render(self.sello_linea1, True, (206, 36, 62))

            s2 = 20
            t2 = self.font(s2, bold=True).render(self.sello_linea2, True, (206, 36, 62))
            while t2.get_width() > max_tw and s2 > 13:
                s2 -= 1
                t2 = self.font(s2, bold=True).render(self.sello_linea2, True, (206, 36, 62))

            cx_txt = 98 + max_tw // 2
            stamp.blit(t1, (cx_txt - t1.get_width() // 2, 32))
            stamp.blit(t2, (cx_txt - t2.get_width() // 2, 64))
            rot = pygame.transform.rotozoom(stamp, 6.0, scale)
            rect = rot.get_rect(center=(SCREEN_W // 2 + 18, SCREEN_H // 2 - 14))
            surf.blit(rot, rect)
