# -*- coding: utf-8 -*-
"""
Boleta Oficial de Resultados, Medalla Ganada y Exportador de Diploma Wi-Fi (`PantallaResultados`).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple
import pygame

from config import PAGE_LEFT, PAGE_TOP, PAGE_W, POINTS_COLORS
from game.input_mgr import InputFrame
from game.models import ResultadoExamen, SesionExamen
from game.pages.base import PantallaBase
from game.storage import ACHIEVEMENTS_CATALOG


class PantallaResultados(PantallaBase):
    """Muestra la medalla ganada, puntaje oficial KSF, gráfica por bloques y diploma Wi-Fi."""

    screen_id = "resultados"
    titulo = "Boleta Oficial · Canguro 2026"
    categoria = "BOLETA"

    ACTIONS: Tuple[Tuple[str, str], ...] = (
        ("revisar", "Revisar Preguntas y Respuestas Oficiales"),
        ("diploma", "Guardar Diploma PNG + Imprimir por Wi-Fi"),
        ("reintentar", "Volver a Intentar este Nivel"),
        ("niveles", "Elegir Otro Nivel (1° a 11°)"),
    )

    def __init__(self, app) -> None:
        super().__init__(app)
        self.resultado: Optional[ResultadoExamen] = None
        self.nuevos_logros: List[str] = []
        self.sel: int = 0
        self.wifi_info: str = ""

    def cargar_resultado(self, res: ResultadoExamen, nuevos_logros: List[str]) -> None:
        self.resultado = res
        self.nuevos_logros = list(nuevos_logros)
        self.sel = 0
        self.wifi_info = ""

    def footer_hints(self) -> str:
        return "↑/↓: Elegir Acción · A: Confirmar · B: Niveles · R2: Tema"

    def handle_input(self, frame: InputFrame) -> None:
        if frame.b:
            self.app.ir_a("niveles", direccion=-1)
            return
        if frame.dy != 0:
            self.sel = (self.sel + frame.dy) % len(self.ACTIONS)
            self.app.audio.play("click")
        if frame.a and self.resultado is not None:
            key = self.ACTIONS[self.sel][0]
            if key == "revisar":
                ses = SesionExamen(
                    level_id=self.resultado.level_id,
                    level_title=self.resultado.level_title,
                    mode=self.resultado.mode,
                    questions=self.resultado.questions,
                )
                ses.answers = dict(self.resultado.answers)
                ses.finished = True
                self.app.abrir_revision(ses)
            elif key == "diploma":
                prof = self.app.progreso.perfil_activo
                out = self.app.diplomas.exportar(str(prof["full_name"]), self.resultado, iniciar_wifi=True)
                self.wifi_info = f"Guardado! Abre en tu celular: {out.wifi_url}"
                self.app.audio.play("stamp")
                self.app.ui.lanzar_confeti(30)
                self.app.ui.mostrar_aviso("¡Diploma 1200×900 listo en Wi-Fi!", (34, 166, 98), 1.8)
            elif key == "reintentar":
                self.app.iniciar_examen(self.resultado.level_id, self.resultado.mode)
            elif key == "niveles":
                self.app.ir_a("niveles", direccion=-1)

    def draw(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        if self.resultado is None:
            return
        ui = self.app.ui
        res = self.resultado

        # Tarjeta principal de medalla y puntaje
        top = pygame.Rect(PAGE_LEFT + 8, PAGE_TOP + 6, PAGE_W - 16, 174)
        ui.draw_card(surf, top, (255, 255, 255), res.medal_rim, 3, 14)

        ui.draw_medalla(surf, top.x + 74, top.y + 68, 44, res.medal_rgb, res.medal_rim)

        modo_lbl = {
            "practica": "Aventura Práctica",
            "simulacro": "Simulacro Oficial KSF",
            "relampago": "Reto Relámpago 5×",
        }.get(res.mode, res.mode)

        t_med = ui.font(22, bold=True).render(res.medal_name.upper(), True, res.medal_rim)
        t_lvl = ui.font(14, bold=True).render(f"{res.level_title}  ·  {modo_lbl}", True, theme["muted"])
        t_sc = ui.font(30, bold=True).render(f"{res.score:.2f} / {res.max_score:.0f} pts", True, theme["accent"])
        mins = int(res.elapsed_sec // 60)
        secs = int(res.elapsed_sec % 60)
        t_det = ui.font(13, bold=True).render(
            f"✓ {res.correct}  ·  ✕ {res.wrong}  ·  ○ {res.blank} blanco  ·  ★ Racha {res.best_streak}  ·  {mins:02d}:{secs:02d}",
            True,
            theme["ink"],
        )

        tx = top.x + 144
        surf.blit(t_med, (tx, top.y + 14))
        surf.blit(t_lvl, (tx, top.y + 42))
        surf.blit(t_sc, (tx, top.y + 68))
        surf.blit(t_det, (tx, top.y + 114))

        if self.nuevos_logros:
            names = [a["title"] for a in ACHIEVEMENTS_CATALOG if a["id"] in self.nuevos_logros]
            ach_s = ui.font(12, bold=True).render("★ Nuevo logro: " + ", ".join(names[:2]), True, (34, 166, 98))
            surf.blit(ach_s, (tx, top.y + 142))

        # Gráfica de desempeño por bloque (3 / 4 / 5 puntos)
        chart = pygame.Rect(PAGE_LEFT + 8, top.bottom + 10, PAGE_W - 16, 136)
        ui.draw_card(surf, chart, theme["card_bg"], theme["card_border"], 2, 12)
        ch_t = ui.font(14, bold=True).render("DESEMPEÑO POR BLOQUE DE DIFICULTAD", True, theme["accent2"])
        surf.blit(ch_t, (chart.x + 14, chart.y + 10))

        for bi, pval in enumerate((3, 4, 5)):
            ok_c, tot_c = res.block_stats.get(pval, (0, 0))
            by = chart.y + 38 + bi * 31
            col = POINTS_COLORS[pval]
            lbl = ui.font(14, bold=True).render(f"Bloque {pval} pts:", True, col)
            surf.blit(lbl, (chart.x + 16, by))

            bar = pygame.Rect(chart.x + 136, by + 2, 412, 20)
            pygame.draw.rect(surf, (226, 232, 242), bar, border_radius=7)
            if tot_c > 0 and ok_c > 0:
                fw = max(8, int(bar.width * (ok_c / tot_c)))
                pygame.draw.rect(surf, col, (bar.x, bar.y, fw, bar.height), border_radius=7)
            pygame.draw.rect(surf, col, bar, 2, border_radius=7)

            pct = int(round(100 * ok_c / tot_c)) if tot_c > 0 else 0
            cnt = ui.font(13, bold=True).render(f"{ok_c}/{tot_c} ({pct}%)", True, theme["ink"])
            surf.blit(cnt, (bar.right + 10, by + 1))

        # Aviso de URL Wi-Fi si ya se exportó el diploma
        act_y = chart.bottom + 12
        if self.wifi_info:
            wbox = pygame.Rect(PAGE_LEFT + 8, act_y, PAGE_W - 16, 36)
            ui.draw_card(surf, wbox, (234, 252, 240), (34, 166, 98), 2, 10)
            wt = ui.font(13, bold=True).render(self.wifi_info, True, (18, 102, 56))
            surf.blit(wt, (wbox.centerx - wt.get_width() // 2, wbox.centery - wt.get_height() // 2))
            act_y = wbox.bottom + 10

        # Botones de acción
        for i, (_key, label) in enumerate(self.ACTIONS):
            r = pygame.Rect(PAGE_LEFT + 36, act_y + i * 50, PAGE_W - 72, 42)
            is_sel = i == self.sel
            bg = theme["accent"] if is_sel else (255, 255, 255)
            fg = (255, 255, 255) if is_sel else theme["ink"]
            bd = (255, 222, 86) if is_sel else theme["card_border"]
            ui.draw_card(surf, r, bg, bd, 3 if is_sel else 2, 11)
            ts = ui.font(15, bold=True).render(("▶ " if is_sel else "   ") + label, True, fg)
            surf.blit(ts, (r.x + 14, r.centery - ts.get_height() // 2))
