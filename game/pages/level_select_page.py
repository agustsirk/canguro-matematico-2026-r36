# -*- coding: utf-8 -*-
"""
Selector visual de los 10 niveles oficiales de Canguro Matemático 2026 (1° a 11°).

Muestra una cuadrícula 2x5 con el progreso, medalla obtenida y mejor puntaje de cada
nivel, más una barra inferior para elegir el modo de juego:
  - Aventura Práctica (feedback inmediato + racha + pizarra)
  - Simulacro Oficial KSF (reloj 60/75 min + reglas reales +3/+4/+5 y -pts/4)
  - Reto Relámpago 5× (5 preguntas sorpresa balanceadas)
"""

from __future__ import annotations

from typing import Dict, List, Tuple
import pygame

from config import MEDAL_SPECS, PAGE_LEFT, PAGE_TOP, PAGE_W
from game.input_mgr import InputFrame
from game.pages.base import PantallaBase


class PantallaNiveles(PantallaBase):
    """Selector interactivo de los 10 exámenes KSF 2026 y sus 3 modos."""

    screen_id = "niveles"
    titulo = "Elige tu Nivel · KSF 2026 (1°–11°)"
    categoria = "NIVELES"

    MODES: List[Tuple[str, str, str]] = [
        ("practica", "Aventura Práctica", "Respuesta al instante + Racha + Pizarra"),
        ("simulacro", "Simulacro Oficial", "Reloj real + Puntuación KSF (+3/+4/+5, -¼)"),
        ("relampago", "Reto Relámpago 5×", "5 preguntas sorpresa (2×3p, 2×4p, 1×5p)"),
    ]

    def __init__(self, app) -> None:
        super().__init__(app)
        self.sel_idx: int = 3  # Ecolier 4° por defecto
        self.mode_idx: int = 0

    def on_enter(self) -> None:
        last_lv = str(self.app.progreso.perfil_activo.get("last_level", "ecolier_4"))
        self.sel_idx = self.app.banco.level_index(last_lv)
        if self.app.seguridad.modo_blindado and self.mode_idx == 0:
            self.mode_idx = 1  # Simulacro Oficial por defecto en Modo Blindado

    def footer_hints(self) -> str:
        return "D-Pad: Nivel · X/Y: Cambiar Modo · A: ¡Empezar! · B: Portada · R2: Tema"

    def handle_input(self, frame: InputFrame) -> None:
        n = len(self.app.banco.levels)
        if frame.b:
            self.app.ir_a("portada", direccion=-1)
            return

        if frame.dx != 0:
            row = self.sel_idx // 2
            col = (self.sel_idx % 2 + frame.dx) % 2
            cand = row * 2 + col
            if cand < n:
                self.sel_idx = cand
                self.app.audio.play("click")

        if frame.dy != 0:
            rows = (n + 1) // 2
            row = (self.sel_idx // 2 + frame.dy) % rows
            col = self.sel_idx % 2
            cand = min(n - 1, row * 2 + col)
            self.sel_idx = cand
            self.app.audio.play("click")

        if frame.x or frame.y:
            step = 1 if frame.y else -1
            self.mode_idx = (self.mode_idx + step) % len(self.MODES)
            self.app.audio.play("jump")
            self.app.ui.mostrar_aviso(f"Modo: {self.MODES[self.mode_idx][1]}", self.app.theme["accent2"], 1.1)

        if frame.a:
            lv = self.app.banco.levels[self.sel_idx]
            mode_id = self.MODES[self.mode_idx][0]
            self.app.iniciar_examen(lv.id, mode_id)

    @staticmethod
    def _medal_color(medal_id: str) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
        for m in MEDAL_SPECS:
            if m["id"] == medal_id:
                return tuple(m["rgb"]), tuple(m["rim"])  # type: ignore[return-value]
        return (190, 198, 212), (120, 130, 148)

    def draw(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        ui = self.app.ui
        levels = self.app.banco.levels

        # Barra de modo en la parte superior del área de página
        mode_y = PAGE_TOP + 6
        tab_w = (PAGE_W - 26) // 3
        for mi, (mid, mname, _mdesc) in enumerate(self.MODES):
            tx = PAGE_LEFT + 8 + mi * (tab_w + 5)
            rect = pygame.Rect(tx, mode_y, tab_w, 34)
            is_act = mi == self.mode_idx
            bg = theme["accent"] if is_act else theme["card_bg"]
            fg = (255, 255, 255) if is_act else theme["ink"]
            bd = (255, 218, 86) if is_act else theme["card_border"]
            ui.draw_card(surf, rect, bg, bd, 3 if is_act else 1, 9)
            disp = mname + (" [PIN]" if (mid == "practica" and self.app.seguridad.modo_blindado) else "")
            t = ui.font(12 if "[PIN]" in disp else 13, bold=True).render(("★ " if is_act else "") + disp, True, fg)
            surf.blit(t, (rect.centerx - t.get_width() // 2, rect.centery - t.get_height() // 2))

        desc_txt = ui.font(12, bold=True).render(self.MODES[self.mode_idx][2], True, theme["muted"])
        surf.blit(desc_txt, (PAGE_LEFT + PAGE_W // 2 - desc_txt.get_width() // 2, mode_y + 39))

        # Cuadrícula 2x5 de los 10 niveles oficiales
        grid_top = mode_y + 58
        cols = 2
        gap_x = 10
        gap_y = 8
        card_w = (PAGE_W - 26 - gap_x) // cols
        card_h = 98

        for i, lv in enumerate(levels):
            r = i // cols
            c = i % cols
            cx = PAGE_LEFT + 8 + c * (card_w + gap_x)
            cy = grid_top + r * (card_h + gap_y)
            rect = pygame.Rect(cx, cy, card_w, card_h)

            is_sel = i == self.sel_idx
            bg = (255, 255, 255) if is_sel else theme["card_bg"]
            bd = lv.accent if is_sel else theme["card_border"]
            ui.draw_card(surf, rect, bg, bd, 4 if is_sel else 2, 12)

            # Pastilla de grado a la izquierda
            badge = pygame.Rect(rect.x + 8, rect.y + 10, 56, 46)
            pygame.draw.rect(surf, lv.accent, badge, border_radius=10)
            gt = ui.font(18 if len(lv.grade_tag) <= 3 else 14, bold=True).render(lv.grade_tag, True, (255, 255, 255))
            surf.blit(gt, (badge.centerx - gt.get_width() // 2, badge.centery - gt.get_height() // 2))

            # Título y subtítulo
            title_s = ui.font(16, bold=True).render(lv.title, True, theme["ink"])
            sub_s = ui.font(11, bold=True).render(lv.subtitle, True, theme["muted"])
            surf.blit(title_s, (badge.right + 10, rect.y + 10))
            surf.blit(sub_s, (badge.right + 10, rect.y + 30))

            # Registro del perfil
            solved_c = self.app.progreso.level_solved_count(lv.id)
            rec = self.app.progreso.get_level_record(lv.id)
            best_medal = str(rec.get("best_medal", ""))
            best_score = float(rec.get("best_score", 0.0))

            if best_medal:
                mrgb, mrim = self._medal_color(best_medal)
                pygame.draw.circle(surf, mrim, (rect.right - 22, rect.y + 24), 14)
                pygame.draw.circle(surf, mrgb, (rect.right - 22, rect.y + 24), 11)
                ui.draw_star(surf, rect.right - 22, rect.y + 24, 6, (255, 255, 255))
            else:
                qcnt = ui.font(11, bold=True).render(f"{lv.count} P", True, lv.accent)
                surf.blit(qcnt, (rect.right - qcnt.get_width() - 10, rect.y + 14))

            # Barra de progreso de problemas resueltos
            bar_x = rect.x + 10
            bar_y = rect.bottom - 30
            bar_w = rect.width - 20
            bar_rect = pygame.Rect(bar_x, bar_y, bar_w, 10)
            pygame.draw.rect(surf, (226, 232, 242), bar_rect, border_radius=5)
            ratio = (solved_c / lv.count) if lv.count > 0 else 0.0
            if ratio > 0:
                pygame.draw.rect(
                    surf,
                    lv.accent,
                    (bar_x, bar_y, max(6, int(bar_w * ratio)), 10),
                    border_radius=5,
                )

            meta_l = ui.font(11, bold=True).render(
                f"Dominados: {solved_c}/{lv.count}  ·  {lv.duration_min} min",
                True,
                theme["muted"],
            )
            surf.blit(meta_l, (bar_x, bar_y + 13))
            if best_score > 0:
                sc_s = ui.font(11, bold=True).render(f"Récord: {best_score:.0f}", True, theme["accent"])
                surf.blit(sc_s, (rect.right - sc_s.get_width() - 10, bar_y + 13))
