# -*- coding: utf-8 -*-
"""
Pantalla principal de examen interactivo (`PantallaExamen`) de Canguro Matemático 2026.

Características creativas para R36 Ultra (720x720):
  1. Visor de lámina oficial KSF 2026 con ajuste inteligente y desplazamiento suave (↑/↓).
  2. Lupa HD 1.65× (`X`) con paneo libre en D-Pad / Stick para diagramas detallados.
  3. Pizarra Borrador Mágica (`Y`): hoja de rayado persistente por pregunta con 5 colores,
     borrador y modo Calco Transparente (`X`) para dibujar directo encima del problema.
  4. Tachar opciones por descarte (`B`) y botón de Bandera de Duda en Hoja Óptica (`SELECT`).
  5. Modo Práctica (feedback inmediato + racha + confeti), Simulacro Oficial KSF (reloj
     regresivo + puntuación oficial +3/+4/+5 y -pts/4), Relámpago 5× y Modo Revisión.
"""

from __future__ import annotations

import math
from typing import Dict, Optional, Tuple
import pygame

from config import (
    OPTION_LETTERS,
    PAGE_LEFT,
    PAGE_TOP,
    PAGE_W,
    POINTS_COLORS,
    SCRATCH_COLORS,
)
from game.input_mgr import InputFrame
from game.models import SesionExamen
from game.pages.base import PantallaBase


class PantallaExamen(PantallaBase):
    """Espacio interactivo de resolución de problemas Canguro 2026."""

    screen_id = "examen"
    titulo = "Examen Canguro 2026"
    categoria = "PRÁCTICA"

    # Geometría del visor de la pregunta dentro de la hoja 720x720
    VIEW_X = PAGE_LEFT + 8
    VIEW_Y = PAGE_TOP + 34
    VIEW_W = PAGE_W - 16
    VIEW_H = 446

    def __init__(self, app) -> None:
        super().__init__(app)
        self.sesion: Optional[SesionExamen] = None
        self.review_mode: bool = False
        self.opt_sel: int = 0

        # Scroll y Lupa HD
        self.zoom_mode: bool = False
        self.scroll_x: float = 0.0
        self.scroll_y: float = 0.0
        self._scaled_cache_key: Tuple[str, bool] = ("", False)
        self._scaled_surf: Optional[pygame.Surface] = None

        # Hoja óptica / Mapa de preguntas
        self.map_open: bool = False
        self.map_sel: int = 0

        # Pizarra Borrador Mágica (una capa transparente por índice de pregunta)
        self.scratch_open: bool = False
        self.scratch_transparent: bool = True
        self.scratch_layers: Dict[int, pygame.Surface] = {}
        self.scratch_cx: float = self.VIEW_W * 0.5
        self.scratch_cy: float = self.VIEW_H * 0.5
        self.scratch_color_idx: int = 0
        self.scratch_brush: int = 4

        # Pequeña animación de pulso al verificar
        self.feedback_timer: float = 0.0
        self.feedback_ok: Optional[bool] = None

    def iniciar_sesion(self, sesion: SesionExamen, review_mode: bool = False) -> None:
        self.sesion = sesion
        self.review_mode = review_mode
        self.opt_sel = 0
        self.zoom_mode = False
        self.map_open = False
        self.scratch_open = False
        if not review_mode:
            self.scratch_layers.clear()
        self.feedback_timer = 0.0
        self.feedback_ok = None
        self._sync_question_view()
        self._update_titles()

    def _update_titles(self) -> None:
        if self.sesion is None:
            return
        if self.review_mode:
            self.categoria = "BOLETA"
            self.titulo = f"Revisión · {self.sesion.level_title}"
        elif self.sesion.mode == "simulacro":
            self.categoria = "SIMULACRO"
            self.titulo = f"{self.sesion.level_title} · Oficial"
        elif self.sesion.mode == "relampago":
            self.categoria = "RELÁMPAGO"
            self.titulo = f"{self.sesion.level_title} · 5×"
        else:
            self.categoria = "PRÁCTICA"
            self.titulo = f"{self.sesion.level_title}"

    def _sync_question_view(self) -> None:
        self.scroll_x = 0.0
        self.scroll_y = 0.0
        self.zoom_mode = False
        self._scaled_cache_key = ("", False)
        self._scaled_surf = None
        if self.sesion is not None:
            chosen = self.sesion.answers.get(self.sesion.index)
            if chosen in OPTION_LETTERS:
                self.opt_sel = OPTION_LETTERS.index(chosen)

    def _get_scratch_layer(self, idx: int) -> pygame.Surface:
        if idx not in self.scratch_layers:
            surf = pygame.Surface((self.VIEW_W, self.VIEW_H), pygame.SRCALPHA)
            surf.fill((0, 0, 0, 0))
            self.scratch_layers[idx] = surf
        return self.scratch_layers[idx]

    def _get_rendered_question(self) -> pygame.Surface:
        assert self.sesion is not None
        q = self.sesion.current
        key = (q.image_rel, self.zoom_mode)
        if self._scaled_cache_key == key and self._scaled_surf is not None:
            return self._scaled_surf

        raw = self.app.banco.get_question_surface(q)
        rw, rh = raw.get_size()
        pad_w = self.VIEW_W - 14
        pad_h = self.VIEW_H - 14

        if self.zoom_mode:
            # Lupa HD 1.55× sobre el ancho del visor
            target_w = int(pad_w * 1.55)
            scale = target_w / max(1, rw)
            nw = max(1, int(round(rw * scale)))
            nh = max(1, int(round(rh * scale)))
        else:
            # Ajuste limpio al ancho del visor (y si cabe en alto, lo ajustamos sin recortar)
            scale_w = pad_w / max(1, rw)
            scale_h = pad_h / max(1, rh)
            # Preferimos legibilidad cómoda: si la imagen es muy alta, dejamos scroll vertical suave
            scale = min(scale_w, max(scale_h, scale_w * 0.78))
            scale = min(scale, 1.15)
            nw = max(1, int(round(rw * scale)))
            nh = max(1, int(round(rh * scale)))

        self._scaled_surf = pygame.transform.smoothscale(raw, (nw, nh))
        self._scaled_cache_key = key
        self._clamp_scroll()
        return self._scaled_surf

    def _clamp_scroll(self) -> None:
        if self._scaled_surf is None:
            return
        sw, sh = self._scaled_surf.get_size()
        max_x = max(0.0, float(sw - (self.VIEW_W - 12)))
        max_y = max(0.0, float(sh - (self.VIEW_H - 12)))
        self.scroll_x = max(0.0, min(max_x, self.scroll_x))
        self.scroll_y = max(0.0, min(max_y, self.scroll_y))

    def header_meta(self) -> Tuple[str, str]:
        if self.sesion is None:
            return super().header_meta()
        q = self.sesion.current
        if self.review_mode:
            ans = self.sesion.answers.get(self.sesion.index, "—")
            return (f"P {self.sesion.index + 1}/{len(self.sesion.questions)}", f"Tuya:{ans} · Real:{q.answer}")
        if self.sesion.mode == "simulacro":
            rem = self.sesion.remaining_sec
            mins = int(rem // 60)
            secs = int(rem % 60)
            done = len(self.sesion.answers)
            return (f"Tiempo {mins:02d}:{secs:02d}", f"Contestadas {done}/{len(self.sesion.questions)}")
        return (
            f"P {self.sesion.index + 1}/{len(self.sesion.questions)} · Racha {self.sesion.streak}",
            f"Aciertos: {sum(1 for i, qq in enumerate(self.sesion.questions) if self.sesion.checked.get(i) and self.sesion.answers.get(i) == qq.answer)}",
        )

    def footer_hints(self) -> str:
        if self.scratch_open:
            return "Stick/D-Pad: Mover · A: Dibujar · B: Borrar · X: Calco/Blanco · L1/R1: Color · SELECT: Limpiar · Y: Listo"
        if self.map_open:
            return "D-Pad: Elegir Pregunta · A: Ir · X: Bandera ★ · Y: Finalizar y Calificar · B/SELECT: Cerrar"
        if self.zoom_mode:
            return "D-Pad/Stick: Mover Lupa HD 1.55× · X o B: Salir de Lupa"
        if self.review_mode:
            return "L1/R1 o ←/→: Navegar · X: Lupa HD · Y: Pizarra · B: Volver a Boleta"
        return "←/→: A–E · A: Responder · B: Tachar/Blanco · X: Lupa · Y: Pizarra · SELECT: Mapa · L1/R1: Ant/Sig"

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.feedback_timer > 0:
            self.feedback_timer = max(0.0, self.feedback_timer - dt)

        if self.sesion is not None and not self.review_mode and not self.sesion.finished:
            prev_sec = int(self.sesion.elapsed_sec)
            self.sesion.elapsed_sec += dt
            idx = self.sesion.index
            self.sesion.question_times[idx] = self.sesion.question_times.get(idx, 0.0) + dt
            # Checkpoint cada 5s para detectar cierre abrupto / apagado de consola
            if int(self.sesion.elapsed_sec) // 5 != prev_sec // 5:
                self.app.checkpoint_sesion_activa(self.sesion)
            if self.sesion.mode == "simulacro" and self.sesion.remaining_sec <= 0.0:
                self._finalizar_examen()

    def _ir_a_pregunta(self, idx: int) -> None:
        if self.sesion is None:
            return
        idx = max(0, min(len(self.sesion.questions) - 1, idx))
        if idx != self.sesion.index:
            self.sesion.index = idx
            self.feedback_timer = 0.0
            self.feedback_ok = None
            self._sync_question_view()
            self.app.audio.play("page_flip")

    def _finalizar_examen(self) -> None:
        if self.sesion is None:
            return
        self.app.finalizar_sesion(self.sesion)

    def _handle_scratch_input(self, frame: InputFrame) -> None:
        assert self.sesion is not None
        if frame.y:
            self.scratch_open = False
            self.app.audio.play("click")
            return
        if frame.x:
            self.scratch_transparent = not self.scratch_transparent
            self.app.audio.play("click")
            self.app.ui.mostrar_aviso(
                "Pizarra: Calco sobre problema" if self.scratch_transparent else "Pizarra: Hoja blanca cuadriculada",
                self.app.theme["accent2"],
                1.1,
            )
            return
        if frame.l1 or frame.r1:
            step = 1 if frame.r1 else -1
            self.scratch_color_idx = (self.scratch_color_idx + step) % len(SCRATCH_COLORS)
            cname, cval = SCRATCH_COLORS[self.scratch_color_idx]
            self.app.audio.play("click")
            self.app.ui.mostrar_aviso(f"Lápiz: {cname}", cval, 0.9)
            return
        if frame.select_btn:
            layer = self._get_scratch_layer(self.sesion.index)
            layer.fill((0, 0, 0, 0))
            self.app.audio.play("retry")
            self.app.ui.mostrar_aviso("Pizarra borrada", self.app.theme["muted"], 0.9)
            return

        # Movimiento suave del cursor de lápiz
        speed = 5.5
        prev_x, prev_y = self.scratch_cx, self.scratch_cy
        if abs(frame.raw_dx) > 0.1 or abs(frame.raw_dy) > 0.1:
            self.scratch_cx = max(6.0, min(self.VIEW_W - 6.0, self.scratch_cx + frame.raw_dx * speed))
            self.scratch_cy = max(6.0, min(self.VIEW_H - 6.0, self.scratch_cy + frame.raw_dy * speed))

        layer = self._get_scratch_layer(self.sesion.index)
        if frame.a_held:
            col = (*SCRATCH_COLORS[self.scratch_color_idx][1], 240)
            pygame.draw.line(layer, col, (int(prev_x), int(prev_y)), (int(self.scratch_cx), int(self.scratch_cy)), self.scratch_brush * 2)
            pygame.draw.circle(layer, col, (int(self.scratch_cx), int(self.scratch_cy)), self.scratch_brush)
            if frame.a:
                self.app.audio.play("paint")
        elif frame.b_held:
            pygame.draw.circle(layer, (0, 0, 0, 0), (int(self.scratch_cx), int(self.scratch_cy)), 14)

    def _handle_map_input(self, frame: InputFrame) -> None:
        assert self.sesion is not None
        n = len(self.sesion.questions)
        cols = 6
        if frame.b or frame.select_btn:
            self.map_open = False
            self.app.audio.play("click")
            return
        if frame.dx != 0:
            self.map_sel = (self.map_sel + frame.dx) % n
            self.app.audio.play("click")
        if frame.dy != 0:
            cand = self.map_sel + frame.dy * cols
            if 0 <= cand < n:
                self.map_sel = cand
                self.app.audio.play("click")
        if frame.x:
            fl = self.sesion.toggle_flag(self.map_sel)
            self.app.audio.play("click")
            self.app.ui.mostrar_aviso(
                f"Pregunta {self.map_sel + 1}: {'Marcada ★' if fl else 'Sin marca'}",
                (236, 152, 24),
                0.9,
            )
        if frame.a:
            self.map_open = False
            self._ir_a_pregunta(self.map_sel)
        if frame.y and not self.review_mode:
            self.map_open = False
            self._finalizar_examen()

    def handle_input(self, frame: InputFrame) -> None:
        if self.sesion is None:
            return

        if self.scratch_open:
            self._handle_scratch_input(frame)
            return

        if self.map_open:
            self._handle_map_input(frame)
            return

        # Lupa HD 1.55×
        if self.zoom_mode:
            if frame.x or frame.b:
                self.zoom_mode = False
                self._scaled_cache_key = ("", False)
                self.app.audio.play("click")
                return
            pan_spd = 9.0
            if abs(frame.raw_dx) > 0.1 or abs(frame.raw_dy) > 0.1:
                self.scroll_x += frame.raw_dx * pan_spd
                self.scroll_y += frame.raw_dy * pan_spd
                self._clamp_scroll()
            return

        # Abrir Pizarra Borrador Mágica
        if frame.y:
            self.scratch_open = True
            self.app.audio.play("jump")
            return

        # Activar Lupa HD
        if frame.x:
            self.zoom_mode = True
            self._scaled_cache_key = ("", False)
            self._get_rendered_question()
            self.scroll_x = 0.0
            self.scroll_y = 0.0
            self.app.audio.play("click")
            return

        # Abrir Hoja Óptica / Mapa de Respuestas
        if frame.select_btn:
            self.map_open = True
            self.map_sel = self.sesion.index
            self.app.audio.play("click")
            return

        # Navegar entre preguntas con L1 / R1
        if frame.l1:
            if self.sesion.index > 0:
                self._ir_a_pregunta(self.sesion.index - 1)
            return
        if frame.r1:
            if self.sesion.index < len(self.sesion.questions) - 1:
                self._ir_a_pregunta(self.sesion.index + 1)
            elif not self.review_mode:
                self.map_open = True
                self.map_sel = self.sesion.index
                self.app.ui.mostrar_aviso("Última pregunta: pulsa Y para entregar", self.app.theme["accent"], 1.3)
            return

        # Scroll vertical suave si la imagen es más alta que el visor
        if abs(frame.raw_dy) > 0.15:
            self.scroll_y += frame.raw_dy * 7.5
            self._clamp_scroll()

        if self.review_mode:
            if frame.dx != 0:
                self._ir_a_pregunta(self.sesion.index + frame.dx)
            elif frame.b:
                self.app.ir_a("resultados", direccion=-1)
            return

        # Seleccionar opción A–E con ←/→
        if frame.dx != 0:
            self.opt_sel = (self.opt_sel + frame.dx) % len(OPTION_LETTERS)
            self.app.audio.play("click")

        # Tachar por descarte (o dejar en blanco en simulacro) con B
        if frame.b:
            letter = OPTION_LETTERS[self.opt_sel]
            if self.sesion.mode == "simulacro" and self.sesion.answers.get(self.sesion.index) == letter:
                self.sesion.clear_answer(self.sesion.index)
                self.app.audio.play("click")
                self.app.ui.mostrar_aviso("Pregunta dejada en blanco (0 pts)", self.app.theme["muted"], 1.0)
            else:
                elim = self.sesion.toggle_eliminate(letter)
                self.app.audio.play("click")
                self.app.ui.mostrar_aviso(
                    f"Opción ({letter}) {'tachada ✕' if elim else 'restaurada'}",
                    self.app.theme["muted"],
                    0.8,
                )
            return

        # Confirmar opción con A
        if frame.a:
            idx = self.sesion.index
            letter = OPTION_LETTERS[self.opt_sel]

            # Si ya fue verificada en Práctica/Relámpago, A avanza a la siguiente pregunta (o termina!)
            if self.sesion.mode in ("practica", "relampago") and self.sesion.checked.get(idx, False):
                if idx < len(self.sesion.questions) - 1:
                    self._ir_a_pregunta(idx + 1)
                else:
                    self._finalizar_examen()
                return

            res_ok = self.sesion.submit_answer(letter)
            q = self.sesion.current
            if res_ok is True:
                self.feedback_ok = True
                self.feedback_timer = 1.6
                self.app.progreso.registrar_acierto_individual(q.uid, self.sesion.streak)
                if self.sesion.streak >= 3:
                    self.app.audio.play("combo")
                    self.app.ui.lanzar_confeti(32)
                    self.app.ui.mostrar_aviso(
                        f"¡CORRECTO (+{q.points} pts)! ★ RACHA ×{self.sesion.streak} ★",
                        (34, 166, 98),
                        1.4,
                    )
                else:
                    self.app.audio.play("ok")
                    self.app.ui.lanzar_confeti(18)
                    self.app.ui.mostrar_aviso(f"¡CORRECTO! +{q.points} puntos ★", (34, 166, 98), 1.2)
            elif res_ok is False:
                self.feedback_ok = False
                self.feedback_timer = 1.6
                self.app.audio.play("retry")
                msg = f"Era ({q.answer}) · ¡Pulsa A para seguir!"
                if q.note:
                    msg = f"Clave ({q.answer}) · Nota oficial disponible"
                self.app.ui.mostrar_aviso(msg, (220, 58, 76), 1.7)
            else:
                # Modo Simulacro Oficial: guarda y ofrece avanzar o seguir revisando
                self.app.audio.play("ok")
                self.app.ui.mostrar_aviso(
                    f"Guardada ({letter}) · R1 siguiente · SELECT mapa",
                    self.app.theme["accent2"],
                    0.9,
                )
                if idx < len(self.sesion.questions) - 1:
                    self._ir_a_pregunta(idx + 1)

    def _draw_progress_strip(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        assert self.sesion is not None
        ui = self.app.ui
        q = self.sesion.current
        y = PAGE_TOP + 3

        # Pill de número + bloque de puntos
        p_col = POINTS_COLORS.get(q.points, (34, 118, 232))
        pill = pygame.Rect(self.VIEW_X, y, 148, 26)
        pygame.draw.rect(surf, p_col, pill, border_radius=8)
        ptxt = ui.font(13, bold=True).render(f"Pregunta {q.num} · {q.points} pts", True, (255, 255, 255))
        surf.blit(ptxt, (pill.centerx - ptxt.get_width() // 2, pill.centery - ptxt.get_height() // 2))

        # Mini puntos de avance de todas las preguntas
        n = len(self.sesion.questions)
        dots_x = pill.right + 10
        avail_w = self.VIEW_W - 148 - 108
        step = min(14, max(8, avail_w // max(1, n)))
        for i in range(n):
            dx = dots_x + i * step + step // 2
            dy = y + 13
            is_cur = i == self.sesion.index
            ans = self.sesion.answers.get(i)
            qq = self.sesion.questions[i]
            if self.review_mode or self.sesion.checked.get(i, False):
                if not ans:
                    col = (182, 190, 204)
                elif ans == qq.answer:
                    col = (34, 166, 98)
                else:
                    col = (220, 58, 76)
            elif ans:
                col = theme["accent2"]
            else:
                col = (206, 214, 228)

            rad = 5 if is_cur else 3
            pygame.draw.circle(surf, col, (dx, dy), rad)
            if is_cur:
                pygame.draw.circle(surf, theme["ink"], (dx, dy), rad + 1, 1)
            if self.sesion.flagged.get(i, False):
                pygame.draw.circle(surf, (246, 174, 24), (dx, dy - 7), 2)

        # Insignia derecha (Lupa / Pizarra / Bandera)
        tag_rect = pygame.Rect(self.VIEW_X + self.VIEW_W - 94, y, 94, 26)
        if self.zoom_mode:
            pygame.draw.rect(surf, (236, 124, 34), tag_rect, border_radius=8)
            tt = ui.font(12, bold=True).render("LUPA 1.55×", True, (255, 255, 255))
        elif self.sesion.flagged.get(self.sesion.index, False):
            pygame.draw.rect(surf, (246, 178, 36), tag_rect, border_radius=8)
            tt = ui.font(12, bold=True).render("★ DUDA", True, (42, 28, 12))
        else:
            pygame.draw.rect(surf, theme["card_bg"], tag_rect, border_radius=8)
            pygame.draw.rect(surf, theme["card_border"], tag_rect, 1, border_radius=8)
            tt = ui.font(11, bold=True).render("X:Lupa Y:Nota", True, theme["muted"])
        surf.blit(tt, (tag_rect.centerx - tt.get_width() // 2, tag_rect.centery - tt.get_height() // 2))

    def _draw_question_viewport(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        assert self.sesion is not None
        ui = self.app.ui
        vp = pygame.Rect(self.VIEW_X, self.VIEW_Y, self.VIEW_W, self.VIEW_H)
        border_col = (236, 124, 34) if self.zoom_mode else theme["card_border"]
        ui.draw_card(surf, vp, (255, 255, 255), border_col, 3 if self.zoom_mode else 2, 12)

        qsurf = self._get_rendered_question()
        sw, sh = qsurf.get_size()
        inner = vp.inflate(-10, -10)

        prev_clip = surf.get_clip()
        surf.set_clip(inner)

        if sw <= inner.width:
            draw_x = inner.x + (inner.width - sw) // 2
        else:
            draw_x = inner.x - int(self.scroll_x)

        if sh <= inner.height:
            draw_y = inner.y + (inner.height - sh) // 2
        else:
            draw_y = inner.y - int(self.scroll_y)

        surf.blit(qsurf, (draw_x, draw_y))

        # Si hay rayado en la pizarra para esta pregunta y no estamos en zoom, mostrarlo sutilmente si está activo calco
        if self.scratch_open:
            if not self.scratch_transparent:
                # Hoja blanca cuadriculada para operaciones limpias
                surf.fill((254, 253, 248), inner)
                for gx in range(inner.x, inner.right, 22):
                    pygame.draw.line(surf, (220, 232, 246), (gx, inner.y), (gx, inner.bottom), 1)
                for gy in range(inner.y, inner.bottom, 22):
                    pygame.draw.line(surf, (220, 232, 246), (inner.x, gy), (inner.right, gy), 1)
            else:
                tint = pygame.Surface((inner.width, inner.height), pygame.SRCALPHA)
                tint.fill((255, 255, 245, 52))
                surf.blit(tint, inner.topleft)

            layer = self._get_scratch_layer(self.sesion.index)
            surf.blit(layer, (self.VIEW_X, self.VIEW_Y))

            # Cursor del lápiz
            cx = int(self.VIEW_X + self.scratch_cx)
            cy = int(self.VIEW_Y + self.scratch_cy)
            ccol = SCRATCH_COLORS[self.scratch_color_idx][1]
            pygame.draw.circle(surf, (255, 255, 255), (cx, cy), 9, 2)
            pygame.draw.circle(surf, ccol, (cx, cy), 6, 2)
            pygame.draw.circle(surf, ccol, (cx, cy), 2)
        elif self.sesion.index in self.scratch_layers and not self.zoom_mode:
            # Mostrar notas previas como recordatorio visual sutil
            surf.blit(self.scratch_layers[self.sesion.index], (self.VIEW_X, self.VIEW_Y))

        surf.set_clip(prev_clip)

        # Indicador de scroll vertical si la imagen excede la altura del visor
        if sh > inner.height and not self.scratch_open:
            max_y = max(1.0, float(sh - inner.height))
            frac = self.scroll_y / max_y
            bar_h = max(32, int(inner.height * (inner.height / sh)))
            by = inner.y + int((inner.height - bar_h) * frac)
            pygame.draw.rect(surf, (196, 206, 224), (inner.right - 6, inner.y + 4, 5, inner.height - 8), border_radius=3)
            pygame.draw.rect(surf, theme["accent"], (inner.right - 6, by, 5, bar_h), border_radius=3)

        # Barra flotante de herramientas si la Pizarra está abierta
        if self.scratch_open:
            tb = pygame.Rect(vp.x + 8, vp.y + 6, vp.width - 16, 30)
            ui.draw_card(surf, tb, (28, 38, 66), (255, 218, 86), 2, 8)
            cname, cval = SCRATCH_COLORS[self.scratch_color_idx]
            pygame.draw.circle(surf, cval, (tb.x + 18, tb.centery), 8)
            pygame.draw.circle(surf, (255, 255, 255), (tb.x + 18, tb.centery), 8, 1)
            mode_s = "Calco Transparente" if self.scratch_transparent else "Hoja Cuadriculada"
            lbl = ui.font(12, bold=True).render(
                f"PIZARRA BORRADOR · {cname} · {mode_s} · Y: Volver a contestar",
                True,
                (255, 255, 255),
            )
            surf.blit(lbl, (tb.x + 34, tb.centery - lbl.get_height() // 2))

    def _draw_answer_dock(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        assert self.sesion is not None
        ui = self.app.ui
        q = self.sesion.current
        idx = self.sesion.index
        chosen = self.sesion.answers.get(idx)
        is_checked = self.review_mode or self.sesion.checked.get(idx, False)

        dock_y = self.VIEW_Y + self.VIEW_H + 8
        pill_gap = 10
        pill_w = (self.VIEW_W - pill_gap * 4) // 5
        pill_h = 56

        for i, letter in enumerate(OPTION_LETTERS):
            px = self.VIEW_X + i * (pill_w + pill_gap)
            rect = pygame.Rect(px, dock_y, pill_w, pill_h)
            is_focus = (i == self.opt_sel) and not self.review_mode and not self.scratch_open and not self.zoom_mode
            is_elim = self.sesion.is_eliminated(letter, idx)

            bg = (255, 255, 255)
            fg = theme["ink"]
            bd = theme["card_border"]
            bw = 2

            if is_checked:
                if letter == q.answer:
                    bg = (34, 166, 98)
                    fg = (255, 255, 255)
                    bd = (18, 114, 66)
                    bw = 3
                elif letter == chosen and chosen != q.answer:
                    bg = (220, 58, 76)
                    fg = (255, 255, 255)
                    bd = (146, 26, 40)
                    bw = 3
                else:
                    bg = theme["card_bg"]
                    fg = theme["muted"]
            else:
                if letter == chosen:
                    bg = theme["accent2"]
                    fg = (255, 255, 255)
                    bd = (255, 218, 86) if is_focus else theme["accent2"]
                    bw = 4 if is_focus else 3
                elif is_focus:
                    bg = theme["accent"]
                    fg = (255, 255, 255)
                    bd = (255, 222, 86)
                    bw = 4
                elif is_elim:
                    bg = (234, 236, 242)
                    fg = (152, 158, 172)

            y_off = -3 if is_focus else 0
            r_draw = rect.move(0, y_off)
            ui.draw_card(surf, r_draw, bg, bd, bw, 12)

            label = f"({letter})"
            if is_checked and letter == q.answer:
                label = f"({letter}) ✓"
            elif is_checked and letter == chosen and chosen != q.answer:
                label = f"({letter}) ✕"
            elif not is_checked and letter == chosen:
                label = f"({letter}) ●"

            ts = ui.font(21 if len(label) <= 3 else 18, bold=True).render(label, True, fg)
            surf.blit(ts, (r_draw.centerx - ts.get_width() // 2, r_draw.centery - ts.get_height() // 2))

            if is_elim and not is_checked:
                pygame.draw.line(surf, (216, 62, 78), (r_draw.x + 14, r_draw.y + 12), (r_draw.right - 14, r_draw.bottom - 12), 3)

        # Franja informativa debajo de los 5 botones (nota oficial o acción rápida)
        info_y = dock_y + pill_h + 6
        info_rect = pygame.Rect(self.VIEW_X, info_y, self.VIEW_W, 50)
        if is_checked:
            if chosen == q.answer:
                bg_i = (234, 252, 240)
                bd_i = (38, 168, 102)
                msg = f"¡Excelente! Respuesta correcta ({q.answer}) · +{q.points} pts"
                sub = q.note if q.note else ("Pulsa A o R1 para el siguiente reto · B: Volver" if not self.review_mode else "Modo Revisión · ←/→ siguiente · B: volver a Boleta")
            elif not chosen:
                bg_i = (242, 246, 254)
                bd_i = theme["card_border"]
                msg = f"En blanco · La clave oficial es ({q.answer})"
                sub = q.note if q.note else "←/→ para revisar otra pregunta · B: volver a Boleta"
            else:
                bg_i = (254, 238, 240)
                bd_i = (220, 58, 76)
                msg = f"Elegiste ({chosen}), pero la respuesta oficial es ({q.answer})"
                sub = q.note if q.note else ("¡Buen intento! Pulsa A o R1 para continuar" if not self.review_mode else "Usa Y (Pizarra) para analizar el problema · B: Boleta")
        else:
            bg_i = theme["card_bg"]
            bd_i = theme["card_border"]
            if self.sesion.mode == "simulacro":
                msg = f"Simulacro Oficial · Correcta +{q.points} | Blanco 0 | Error -{q.points * 0.25:.2f}"
                sub = "A: Elegir · B: Tachar / Dejar en blanco · SELECT: Hoja Óptica y Entregar"
            else:
                msg = f"Pregunta {idx + 1} de {len(self.sesion.questions)} · Valor: {q.points} puntos"
                sub = "Usa X para Lupa HD · Y para Pizarra Borrador · B para tachar opciones descartadas"

        ui.draw_card(surf, info_rect, bg_i, bd_i, 2, 10)
        t1 = ui.font(14, bold=True).render(msg, True, theme["ink"])
        t2 = ui.font(11, bold=True).render(sub[:86], True, theme["muted"])
        surf.blit(t1, (info_rect.centerx - t1.get_width() // 2, info_rect.y + 6))
        surf.blit(t2, (info_rect.centerx - t2.get_width() // 2, info_rect.y + 28))

    def _draw_optical_map(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        assert self.sesion is not None
        ui = self.app.ui
        dim = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        dim.fill((12, 20, 42, 178))
        surf.blit(dim, (0, 0))

        box = pygame.Rect(74, 72, 572, 566)
        ui.draw_card(surf, box, (254, 255, 255), theme["accent"], 4, 18)

        title = ui.font(20, bold=True).render("HOJA ÓPTICA · MAPA DEL EXAMEN", True, theme["accent"])
        surf.blit(title, (box.centerx - title.get_width() // 2, box.y + 16))

        done = len(self.sesion.answers)
        tot = len(self.sesion.questions)
        flags = sum(1 for v in self.sesion.flagged.values() if v)
        sub = ui.font(13, bold=True).render(
            f"Respondidas: {done}/{tot}   ·   En blanco: {tot - done}   ·   Con duda ★: {flags}",
            True,
            theme["ink"],
        )
        surf.blit(sub, (box.centerx - sub.get_width() // 2, box.y + 46))

        # Cuadrícula de hasta 30 reactivos (6 columnas x 5 filas)
        cols = 6
        cw, ch = 82, 66
        gx0 = box.x + (box.width - (cols * cw + (cols - 1) * 8)) // 2
        gy0 = box.y + 80

        for i, q in enumerate(self.sesion.questions):
            r = i // cols
            c = i % cols
            rect = pygame.Rect(gx0 + c * (cw + 8), gy0 + r * (ch + 8), cw, ch)
            is_sel = i == self.map_sel
            ans = self.sesion.answers.get(i)
            flagged = self.sesion.flagged.get(i, False)

            if self.review_mode or self.sesion.checked.get(i, False):
                if not ans:
                    bg = (238, 242, 248)
                elif ans == q.answer:
                    bg = (224, 248, 232)
                else:
                    bg = (252, 228, 232)
            elif ans:
                bg = (228, 242, 255)
            else:
                bg = (248, 250, 254)

            bd = (236, 124, 34) if is_sel else POINTS_COLORS.get(q.points, theme["card_border"])
            ui.draw_card(surf, rect, bg, bd, 4 if is_sel else 2, 10)

            n_s = ui.font(13, bold=True).render(f"#{q.num:02d}", True, theme["ink"])
            p_s = ui.font(10, bold=True).render(f"{q.points}p", True, POINTS_COLORS.get(q.points, theme["muted"]))
            surf.blit(n_s, (rect.x + 7, rect.y + 6))
            surf.blit(p_s, (rect.right - p_s.get_width() - 6, rect.y + 7))

            a_lbl = f"({ans})" if ans else "—"
            a_col = theme["accent2"] if ans else theme["muted"]
            a_s = ui.font(18, bold=True).render(a_lbl, True, a_col)
            surf.blit(a_s, (rect.centerx - a_s.get_width() // 2, rect.y + 30))

            if flagged:
                st = ui.font(13, bold=True).render("★", True, (236, 152, 16))
                surf.blit(st, (rect.right - 16, rect.bottom - 18))

        # Botón visual de finalizar examen
        if not self.review_mode:
            btn = pygame.Rect(box.x + 36, box.bottom - 68, box.width - 72, 44)
            ui.draw_card(surf, btn, (34, 166, 98), (18, 118, 66), 3, 12)
            bt = ui.font(15, bold=True).render("Pulsa [Y] para FINALIZAR Y CALIFICAR EXAMEN", True, (255, 255, 255))
            surf.blit(bt, (btn.centerx - bt.get_width() // 2, btn.centery - bt.get_height() // 2))

    def draw(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        if self.sesion is None:
            return
        self._draw_progress_strip(surf, theme)
        self._draw_question_viewport(surf, theme)
        self._draw_answer_dock(surf, theme)
        if self.map_open:
            self._draw_optical_map(surf, theme)
