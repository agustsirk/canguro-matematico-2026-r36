# -*- coding: utf-8 -*-
"""
Sala de Trofeos, Medallas por Nivel y Logros Olímpicos de Canguro Matemático 2026.
"""

from __future__ import annotations

from typing import Dict
import pygame

from config import MEDAL_SPECS, PAGE_LEFT, PAGE_TOP, PAGE_W
from game.input_mgr import InputFrame
from game.pages.base import PantallaBase
from game.storage import ACHIEVEMENTS_CATALOG


class PantallaTrofeos(PantallaBase):
    """Vitrina visual de medallas en los 10 niveles y logros desbloqueados."""

    screen_id = "trofeos"
    titulo = "Sala de Trofeos y Medallas 2026"
    categoria = "TROFEOS"

    def __init__(self, app) -> None:
        super().__init__(app)

    def footer_hints(self) -> str:
        return "←/→: Cambiar Perfil · A: Ir a Niveles · B: Portada · R2: Tema"

    def handle_input(self, frame: InputFrame) -> None:
        if frame.dx != 0:
            prof = self.app.progreso.cambiar_perfil(frame.dx)
            self.app.audio.play("jump")
            self.app.ui.mostrar_aviso(f"Vitrina de {prof['name']}", self.app.theme["accent"], 1.1)
        elif frame.a:
            self.app.ir_a("niveles", direccion=1)
        elif frame.b:
            self.app.ir_a("portada", direccion=-1)

    @staticmethod
    def _medal_info(medal_id: str):
        for m in MEDAL_SPECS:
            if m["id"] == medal_id:
                return tuple(m["rgb"]), tuple(m["rim"]), str(m["badge"])
        return (214, 220, 232), (146, 156, 174), "·"

    def draw(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        ui = self.app.ui
        prof = self.app.progreso.perfil_activo
        solved_n = len(prof.get("solved_uids", []))
        stars = int(prof.get("stars", 0))
        exams = int(prof.get("exams_completed", 0))
        best_st = int(prof.get("best_streak", 0))
        ach_set = set(prof.get("achievements", []))

        # Encabezado de perfil
        top_card = pygame.Rect(PAGE_LEFT + 8, PAGE_TOP + 6, PAGE_W - 16, 76)
        ui.draw_card(surf, top_card, (255, 255, 255), theme["accent"], 2, 12)
        ui.draw_mini_canguro(surf, top_card.x + 36, top_card.centery + 2, scale=1.05)

        t1 = ui.font(19, bold=True).render(f"◀  {prof['full_name']}  ▶", True, theme["accent"])
        t2 = ui.font(13, bold=True).render(
            f"Retos dominados: {solved_n}/264   ·   Exámenes: {exams}   ·   Mejor Racha: {best_st}   ·   ★ {stars}",
            True,
            theme["ink"],
        )
        surf.blit(t1, (top_card.x + 76, top_card.y + 12))
        surf.blit(t2, (top_card.x + 76, top_card.y + 44))

        # Vitrina de 10 niveles (2 filas x 5 columnas)
        sec1 = ui.font(14, bold=True).render("MEDALLERO OFICIAL DE LOS 10 NIVELES (1° A 11°)", True, theme["accent2"])
        surf.blit(sec1, (PAGE_LEFT + 12, top_card.bottom + 10))

        cab_y = top_card.bottom + 32
        cw = (PAGE_W - 16 - 4 * 6) // 5
        ch = 92
        for i, lv in enumerate(self.app.banco.levels):
            r = i // 5
            c = i % 5
            rx = PAGE_LEFT + 8 + c * (cw + 6)
            ry = cab_y + r * (ch + 6)
            rect = pygame.Rect(rx, ry, cw, ch)
            rec = self.app.progreso.get_level_record(lv.id)
            med = str(rec.get("best_medal", ""))
            solved_lv = self.app.progreso.level_solved_count(lv.id)
            mrgb, mrim, badge = self._medal_info(med)

            ui.draw_card(surf, rect, (255, 255, 255) if med else theme["card_bg"], mrim if med else theme["card_border"], 2, 10)
            gt = ui.font(12, bold=True).render(lv.grade_tag, True, lv.accent)
            surf.blit(gt, (rect.centerx - gt.get_width() // 2, rect.y + 5))

            pygame.draw.circle(surf, mrim, (rect.centerx, rect.y + 42), 18)
            pygame.draw.circle(surf, mrgb, (rect.centerx, rect.y + 42), 14)
            if med:
                ui.draw_star(surf, rect.centerx, rect.y + 42, 8, (255, 255, 255))
            else:
                bt = ui.font(14, bold=True).render("?", True, (255, 255, 255))
                surf.blit(bt, (rect.centerx - bt.get_width() // 2, rect.y + 42 - bt.get_height() // 2))

            st = ui.font(11, bold=True).render(f"{solved_lv}/{lv.count}", True, theme["muted"])
            surf.blit(st, (rect.centerx - st.get_width() // 2, rect.bottom - 20))

        # Logros desbloqueables (2 columnas x 4 filas)
        sec2_y = cab_y + 2 * (ch + 6) + 8
        sec2 = ui.font(14, bold=True).render(
            f"LOGROS OLÍMPICOS ({len(ach_set)}/{len(ACHIEVEMENTS_CATALOG)})",
            True,
            theme["accent2"],
        )
        surf.blit(sec2, (PAGE_LEFT + 12, sec2_y))

        ay0 = sec2_y + 22
        aw = (PAGE_W - 24) // 2
        ah = 54
        for idx, ach in enumerate(ACHIEVEMENTS_CATALOG):
            r = idx // 2
            c = idx % 2
            rect = pygame.Rect(PAGE_LEFT + 8 + c * (aw + 8), ay0 + r * (ah + 6), aw, ah)
            got = ach["id"] in ach_set
            bg = (242, 254, 246) if got else theme["card_bg"]
            bd = (38, 168, 102) if got else theme["card_border"]
            ui.draw_card(surf, rect, bg, bd, 2, 10)

            ic_x, ic_y = rect.x + 22, rect.centery
            pygame.draw.circle(surf, (38, 168, 102) if got else (196, 204, 218), (ic_x, ic_y), 14)
            if got:
                ui.draw_star(surf, ic_x, ic_y, 7, (255, 255, 255))
            else:
                q = ui.font(13, bold=True).render("·", True, (255, 255, 255))
                surf.blit(q, (ic_x - q.get_width() // 2, ic_y - q.get_height() // 2))

            at = ui.font(13, bold=True).render(ach["title"], True, theme["ink"] if got else theme["muted"])
            ad = ui.font(10).render(ach["desc"], True, theme["muted"])
            surf.blit(at, (rect.x + 44, rect.y + 8))
            surf.blit(ad, (rect.x + 44, rect.y + 28))
