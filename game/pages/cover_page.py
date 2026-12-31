# -*- coding: utf-8 -*-
"""
Portada animada de 'Canguro Matemático 2026 — Cuaderno de Olimpiada' (720x720).

Incluye pasta dura escolar, espiral, Canguro Olímpico Vectorial saltando dentro de
un portal matemático, selector rápido de perfil familiar (Iker, Itzel, Papá, Invitado)
y accesos directos a todos los modos de examen.
"""

from __future__ import annotations

import math
from typing import Dict, Tuple
import pygame

from config import (
    APP_SUBTITLE,
    RAINBOW_STRIPES,
    SCREEN_H,
    SCREEN_W,
    SPIRAL_W,
)
from game.input_mgr import InputFrame
from game.pages.base import PantallaBase


class PantallaPortada(PantallaBase):
    """Portada principal creativa del cuaderno de Olimpiada."""

    screen_id = "portada"
    titulo = "Portada"
    categoria = "PORTADA"
    es_portada = True
    con_cuadricula = False

    MENU_OPCIONES: Tuple[Tuple[str, str], ...] = (
        ("niveles", "Elegir Nivel (1° a 11° · 10 Exámenes Oficiales)"),
        ("practica", "Aventura Práctica Rápida ("),
        ("simulacro", "Simulacro Oficial KSF (Reloj + Puntaje Real)"),
        ("relampago", "Reto Relámpago 5× (5 Preguntas Sorpresa)"),
        ("trofeos", "Sala de Trofeos, Medallas y Logros"),
    )

    def __init__(self, app) -> None:
        super().__init__(app)
        self.sel: int = 0

    def footer_hints(self) -> str:
        return "↑/↓: Menú · ←/→: Cambiar Perfil · A: Entrar · L2: Hoja/Portal · R2: Tema"

    def handle_input(self, frame: InputFrame) -> None:
        if frame.dx != 0:
            prof = self.app.progreso.cambiar_perfil(frame.dx)
            self.app.audio.play("jump")
            self.app.ui.mostrar_aviso(f"Perfil activo: {prof['name']} ({prof['grade']})", self.app.theme["accent2"], 1.3)
            return

        if frame.dy != 0:
            self.sel = (self.sel + frame.dy) % len(self.MENU_OPCIONES)
            self.app.audio.play("click")

        if frame.a:
            key = self.MENU_OPCIONES[self.sel][0]
            prof = self.app.progreso.perfil_activo
            lv_id = str(prof.get("last_level", "ecolier_4"))
            if key == "niveles":
                self.app.ir_a("niveles", direccion=1)
            elif key == "practica":
                self.app.iniciar_examen(lv_id, "practica")
            elif key == "simulacro":
                self.app.iniciar_examen(lv_id, "simulacro")
            elif key == "relampago":
                self.app.iniciar_examen(lv_id, "relampago")
            elif key == "trofeos":
                self.app.ir_a("trofeos", direccion=1)

    def draw(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        ui = self.app.ui
        surf.fill(theme["desk_bg"])

        # Pasta dura del cuaderno
        cover = pygame.Rect(SPIRAL_W - 6, 8, SCREEN_W - SPIRAL_W - 4, SCREEN_H - 16)
        pygame.draw.rect(surf, (10, 16, 32), cover.move(5, 6), border_radius=18)
        pygame.draw.rect(surf, theme["cover_bg"], cover, border_radius=18)
        pygame.draw.rect(surf, (255, 255, 255), cover, 3, border_radius=18)

        # Franjas arcoíris onduladas en el borde derecho
        for idx, col in enumerate(RAINBOW_STRIPES):
            x_base = cover.right - 12 - idx * 7
            pts = []
            for y in range(cover.top + 16, cover.bottom - 16, 18):
                wave = int(math.sin(y * 0.03 + self.tiempo * 1.6 + idx * 0.45) * 4)
                pts.append((x_base + wave, y))
            if len(pts) > 1:
                pygame.draw.lines(surf, col, False, pts, 4)

        # Espiral izquierda
        for ry in range(28, SCREEN_H - 18, 28):
            pygame.draw.circle(surf, theme["spiral_hole"], (SPIRAL_W + 5, ry), 4)
            pygame.draw.arc(
                surf,
                theme["spiral_ring"],
                pygame.Rect(3, ry - 8, SPIRAL_W + 4, 16),
                math.radians(-40),
                math.radians(220),
                4,
            )

        # Etiqueta oficial superior
        label = pygame.Rect(cover.x + 20, 20, 574, 96)
        ui.draw_card(surf, label, (254, 253, 248), theme["cover_trim"], 3, 16)
        ui.draw_mini_canguro(surf, label.x + 30, label.centery + 2, scale=0.82)
        ui.draw_mini_canguro(surf, label.right - 30, label.centery + 2, scale=0.82)

        t_top = ui.font(12, bold=True).render("COMPETENCIA INTERNACIONAL · CUADERNO DE OLIMPIADA", True, theme["accent2"])
        t_main = ui.font(24, bold=True).render("CANGURO MATEMÁTICO 2026", True, theme["accent"])
        t_sub = ui.font(13, bold=True).render(APP_SUBTITLE, True, theme["ink"])
        surf.blit(t_top, (label.centerx - t_top.get_width() // 2, label.y + 10))
        surf.blit(t_main, (label.centerx - t_main.get_width() // 2, label.y + 30))
        surf.blit(t_sub, (label.centerx - t_sub.get_width() // 2, label.y + 66))

        # Escena central: Portal Matemático + Canguro Olímpico + Símbolos flotantes
        cx = cover.x + 306
        cy = 224
        for ri, rad in enumerate((90, 76, 62)):
            c = theme["portal_a"] if ri % 2 == 0 else theme["portal_b"]
            pygame.draw.circle(surf, c, (cx, cy), rad, 4)
        pygame.draw.circle(surf, (22, 34, 68), (cx, cy), 58)

        # Estrellas y símbolos matemáticos orbitando
        symbols = ("π", "+", "×", "÷", "△", "★")
        for k, sym in enumerate(symbols):
            ang = self.tiempo * 0.95 + k * (2.0 * math.pi / len(symbols))
            sx = int(cx + math.cos(ang) * 98)
            sy = int(cy + math.sin(ang) * 86)
            pygame.draw.circle(surf, (255, 252, 242), (sx, sy), 14)
            pygame.draw.circle(surf, theme["cover_trim"], (sx, sy), 14, 2)
            st = ui.font(15, bold=True).render(sym, True, theme["cover_accent"])
            surf.blit(st, (sx - st.get_width() // 2, sy - st.get_height() // 2))

        ui.draw_canguro_olimpico(surf, cx, cy + 4, scale=0.86, phase=self.tiempo)

        # Medallas decorativas a los costados
        ui.draw_medalla(surf, cover.x + 88, 206, 26, (252, 202, 48), (186, 122, 16))
        ui.draw_medalla(surf, cover.x + 524, 206, 26, (198, 212, 232), (108, 126, 152))

        # Tarjeta de Perfil Activo + Progreso + $CANG
        prof = self.app.progreso.perfil_activo
        solved = len(prof.get("solved_uids", []))
        stars = int(prof.get("stars", 0))
        cang = self.app.seguridad.saldo_cang(str(prof["id"]))
        lv_obj = self.app.banco.get_level(str(prof.get("last_level", "ecolier_4")))
        blind_tag = " · BLINDADO" if self.app.seguridad.modo_blindado else ""

        pbar = pygame.Rect(cover.x + 36, 332, 540, 56)
        ui.draw_card(surf, pbar, (254, 254, 255), theme["cover_trim"], 2, 12)
        p_txt = ui.font(16, bold=True).render(
            f"◀  Perfil: {prof['name']} ({prof['grade']}){blind_tag}  ▶",
            True,
            theme["cover_accent"],
        )
        m_txt = ui.font(13, bold=True).render(
            f"Resueltos: {solved}/264   ·   ★ {stars}   ·   {cang} $CANG   ·   Nivel: {lv_obj.title}",
            True,
            theme["ink"],
        )
        surf.blit(p_txt, (pbar.centerx - p_txt.get_width() // 2, pbar.y + 7))
        surf.blit(m_txt, (pbar.centerx - m_txt.get_width() // 2, pbar.y + 32))

        # Menú de 5 acciones
        menu_y = 400
        for idx, (key, base_lbl) in enumerate(self.MENU_OPCIONES):
            rect = pygame.Rect(cover.x + 48, menu_y + idx * 52, 516, 44)
            lbl = base_lbl
            if key == "practica":
                lbl = f"Aventura Práctica ({lv_obj.title} · {lv_obj.count} retos)"
                if self.app.seguridad.modo_blindado:
                    lbl += " [PIN]"
            is_sel = idx == self.sel
            bg = theme["cover_accent"] if is_sel else (254, 254, 255)
            fg = (255, 255, 255) if is_sel else theme["ink"]
            border = (255, 224, 92) if is_sel else theme["card_border"]
            ui.draw_card(surf, rect, bg, border, 3 if is_sel else 2, 12)

            prefix = "▶ " if is_sel else "   "
            ts = ui.font(16, bold=True).render(prefix + lbl, True, fg)
            surf.blit(ts, (rect.x + 14, rect.centery - ts.get_height() // 2))

        ui.draw_footer(surf, theme, self.footer_hints())
