# -*- coding: utf-8 -*-
"""
Coordinador principal POO (`CanguroApp`) de 'Canguro Matemático 2026' para R36 Ultra (720x720).

Compone 7 subsistemas desacoplados:
  - `BancoPreguntas`: 10 exámenes KSF 2026 (264 reactivos) + caché LRU de PNGs
  - `GestorProgreso`: persistencia multi-perfil JSON (`save_canguro2026.json`)
  - `ExportadorDiploma`: diplomas PNG 1200×900 + servidor Wi-Fi local (puerto 8087)
  - `SintetizadorAudio`: efectos sonoros 100% procedurales
  - `InputManager`: hardware R36 Ultra + teclado
  - `DibujadorCuaderno`: kit visual de cuaderno escolar + Canguro Olímpico Vectorial
  - `GestorTransiciones`: Strategy Pattern (Vuelta de Hoja ↔ Portal Matemático)
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional
import pygame

from config import APP_TITLE, FPS, SCREEN_H, SCREEN_W, THEMES
from game.audio import SintetizadorAudio
from game.bank import BancoPreguntas
from game.diploma import ExportadorDiploma
from game.input_mgr import InputFrame, InputManager
from game.models import ResultadoExamen, SesionExamen
from game.pages.base import PantallaBase
from game.pages.cover_page import PantallaPortada
from game.pages.exam_page import PantallaExamen
from game.pages.level_select_page import PantallaNiveles
from game.pages.results_page import PantallaResultados
from game.pages.trophies_page import PantallaTrofeos
from game.storage import GestorProgreso
from game.transitions import GestorTransiciones
from game.ui_kit import DibujadorCuaderno


class CanguroApp:
    """Aplicación principal de Canguro Matemático 2026 (720x720, 60 FPS)."""

    PAUSE_ITEMS = (
        ("continuar", "Seguir donde estaba"),
        ("niveles", "Elegir Nivel (1° a 11°)"),
        ("trofeos", "Sala de Trofeos y Medallas"),
        ("perfil", "Cambiar Perfil: "),
        ("transicion", "Cambio de Hoja: "),
        ("tema", "Tema Visual: "),
        ("sonido", "Sonido: "),
        ("portada", "Volver a la Portada"),
        ("salir", "Guardar y Salir"),
    )

    def __init__(self, base_dir: str, headless: bool = False) -> None:
        self.base_dir = base_dir
        self.headless = headless

        if not pygame.get_init():
            pygame.init()
        if not pygame.font.get_init():
            pygame.font.init()

        if headless:
            self.screen = pygame.Surface((SCREEN_W, SCREEN_H))
        else:
            pygame.display.set_caption(APP_TITLE)
            self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
            pygame.mouse.set_visible(False)

        self.clock = pygame.time.Clock()
        self.running = True

        # Composición de subsistemas
        self.banco = BancoPreguntas(base_dir)
        self.progreso = GestorProgreso(os.path.join(base_dir, "save_canguro2026.json"))
        self.diplomas = ExportadorDiploma(base_dir)
        self.audio = SintetizadorAudio(enabled=self.progreso.sonido_activo)
        self.input_mgr = InputManager()
        self.ui = DibujadorCuaderno()
        self.transiciones = GestorTransiciones(modo_inicial=self.progreso.modo_transicion)

        # Registro de pantallas polimórficas
        self.pantallas: Dict[str, PantallaBase] = {
            "portada": PantallaPortada(self),
            "niveles": PantallaNiveles(self),
            "examen": PantallaExamen(self),
            "resultados": PantallaResultados(self),
            "trofeos": PantallaTrofeos(self),
        }
        self.pantalla_id: str = "portada"

        self.pausa_abierta: bool = False
        self.pausa_sel: int = 0
        self._buf_origen = pygame.Surface((SCREEN_W, SCREEN_H))
        self._buf_destino = pygame.Surface((SCREEN_W, SCREEN_H))

    @property
    def theme(self) -> Dict[str, object]:
        return THEMES[self.progreso.tema_idx % len(THEMES)]

    @property
    def pantalla_actual(self) -> PantallaBase:
        return self.pantallas[self.pantalla_id]

    def alternar_transicion(self) -> None:
        nuevo = self.transiciones.alternar()
        self.progreso.modo_transicion = nuevo
        self.progreso.guardar()
        self.audio.play("portal" if nuevo == "portal" else "page_flip")
        etq = "Portal Matemático ★" if nuevo == "portal" else "Vuelta de Hoja ▸"
        self.ui.mostrar_aviso(f"Transición: {etq}", self.theme["accent2"], 1.3)

    def siguiente_tema(self) -> None:
        self.progreso.tema_idx = (self.progreso.tema_idx + 1) % len(THEMES)
        self.progreso.guardar()
        self.audio.play("click")
        self.ui.mostrar_aviso(f"Tema: {self.theme['name']}", self.theme["accent"], 1.3)

    def ir_a(self, target_id: str, direccion: int = 1) -> None:
        if target_id not in self.pantallas or target_id == self.pantalla_id:
            return
        self.render_pantalla(self.pantalla_id, self._buf_origen)
        self.pantalla_actual.on_leave()
        self.pantalla_id = target_id
        self.pantalla_actual.on_enter()
        self.render_pantalla(self.pantalla_id, self._buf_destino)
        snd = self.transiciones.iniciar(self._buf_origen, self._buf_destino, direccion=direccion)
        self.audio.play(snd)

    def iniciar_examen(self, level_id: str, mode: str = "practica") -> None:
        lv = self.banco.get_level(level_id)
        self.progreso.perfil_activo["last_level"] = lv.id
        self.progreso.guardar()

        if mode == "relampago":
            qs = self.banco.build_lightning_pack(lv.id, count=5)
            dur = 15
        else:
            qs = list(lv.questions)
            dur = lv.duration_min

        ses = SesionExamen(
            level_id=lv.id,
            level_title=lv.title,
            mode=mode,
            questions=qs,
            duration_min=dur,
        )
        exam_page = self.pantallas["examen"]
        assert isinstance(exam_page, PantallaExamen)
        exam_page.iniciar_sesion(ses, review_mode=False)
        if self.pantalla_id == "examen":
            self.audio.play("jump")
        else:
            self.ir_a("examen", direccion=1)

    def abrir_revision(self, sesion: SesionExamen) -> None:
        exam_page = self.pantallas["examen"]
        assert isinstance(exam_page, PantallaExamen)
        exam_page.iniciar_sesion(sesion, review_mode=True)
        self.ir_a("examen", direccion=1)

    def mostrar_resultados(self, res: ResultadoExamen, nuevos_logros: List[str]) -> None:
        res_page = self.pantallas["resultados"]
        assert isinstance(res_page, PantallaResultados)
        res_page.cargar_resultado(res, nuevos_logros)
        self.ir_a("resultados", direccion=1)
        self.audio.play("medal")
        self.ui.lanzar_sello(res.medal_name.upper(), f"{res.score:.1f} / {res.max_score:.0f} PTS ★")

    def render_pantalla(self, sid: str, target: pygame.Surface) -> None:
        pag = self.pantallas[sid]
        theme = self.theme
        if pag.es_portada:
            pag.draw(target, theme)
        else:
            m1, m2 = pag.header_meta()
            self.ui.draw_notebook_shell(
                target,
                theme=theme,
                titulo=pag.titulo,
                categoria=pag.categoria,
                meta_top=m1,
                meta_bot=m2,
                con_cuadricula=pag.con_cuadricula,
            )
            pag.draw(target, theme)
            self.ui.draw_footer(target, theme, pag.footer_hints())

    def _handle_pause_input(self, frame: InputFrame) -> None:
        if frame.b or frame.start_btn:
            self.pausa_abierta = False
            self.audio.play("click")
            return
        if frame.dy != 0:
            self.pausa_sel = (self.pausa_sel + frame.dy) % len(self.PAUSE_ITEMS)
            self.audio.play("click")
        if frame.a:
            key = self.PAUSE_ITEMS[self.pausa_sel][0]
            if key == "continuar":
                self.pausa_abierta = False
            elif key == "niveles":
                self.pausa_abierta = False
                self.ir_a("niveles", direccion=-1)
            elif key == "trofeos":
                self.pausa_abierta = False
                self.ir_a("trofeos", direccion=1)
            elif key == "perfil":
                prof = self.progreso.cambiar_perfil(1)
                self.audio.play("jump")
                self.ui.mostrar_aviso(f"Perfil: {prof['name']}", self.theme["accent2"], 1.2)
            elif key == "transicion":
                self.alternar_transicion()
            elif key == "tema":
                self.siguiente_tema()
            elif key == "sonido":
                est = self.audio.toggle()
                self.progreso.sonido_activo = est
                self.progreso.guardar()
            elif key == "portada":
                self.pausa_abierta = False
                self.ir_a("portada", direccion=-1)
            elif key == "salir":
                self.pantalla_actual.on_leave()
                self.progreso.guardar()
                self.running = False

    def _draw_pause_overlay(self, surf: pygame.Surface) -> None:
        dim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        dim.fill((12, 20, 42, 178))
        surf.blit(dim, (0, 0))

        box = pygame.Rect(92, 62, 536, 588)
        self.ui.draw_card(surf, box, (254, 255, 255), self.theme["accent"], 4, 18)
        t = self.ui.font(21, bold=True).render("MENÚ · CANGURO MATEMÁTICO 2026", True, self.theme["accent"])
        surf.blit(t, (box.centerx - t.get_width() // 2, box.y + 18))

        prof = self.progreso.perfil_activo
        for i, (key, base_txt) in enumerate(self.PAUSE_ITEMS):
            r = pygame.Rect(box.x + 22, box.y + 60 + i * 54, box.width - 44, 46)
            txt = base_txt
            if key == "perfil":
                txt += f"{prof['name']} ({prof['grade']})"
            elif key == "transicion":
                txt += "Portal Matemático ★" if self.transiciones.modo == "portal" else "Vuelta de Hoja ▸"
            elif key == "tema":
                txt += str(self.theme["name"])
            elif key == "sonido":
                txt += "ENCENDIDO" if self.audio.enabled else "SILENCIO"

            is_sel = i == self.pausa_sel
            bg = self.theme["accent"] if is_sel else (244, 248, 255)
            fg = (255, 255, 255) if is_sel else self.theme["ink"]
            self.ui.draw_card(surf, r, bg, (255, 220, 86) if is_sel else self.theme["card_border"], 2, 10)
            s = self.ui.font(15, bold=True).render(("▶ " if is_sel else "   ") + txt, True, fg)
            surf.blit(s, (r.x + 14, r.centery - s.get_height() // 2))

        foot = self.ui.font(12, bold=True).render(
            "SELECT + START: Salida rápida segura a EmulationStation",
            True,
            self.theme["muted"],
        )
        surf.blit(foot, (box.centerx - foot.get_width() // 2, box.bottom - 24))

    def step(self, dt: float, frame: Optional[InputFrame] = None) -> None:
        if frame is None:
            frame = self.input_mgr.poll()

        if frame.quit_requested or frame.exit_combo:
            self.pantalla_actual.on_leave()
            self.progreso.guardar()
            self.running = False
            return

        self.ui.update(dt)

        if self.transiciones.activa:
            self.transiciones.update(dt)
            self.transiciones.draw(self.screen, self.theme)
            self.ui.draw_overlays(self.screen)
            return

        if self.pausa_abierta:
            self._handle_pause_input(frame)
        else:
            if frame.start_btn:
                self.pausa_abierta = True
                self.pausa_sel = 0
                self.audio.play("click")
            elif frame.l2:
                self.alternar_transicion()
            elif frame.r2:
                self.siguiente_tema()
            else:
                self.pantalla_actual.handle_input(frame)

        self.pantalla_actual.update(dt)
        self.render_pantalla(self.pantalla_id, self.screen)
        self.ui.draw_overlays(self.screen)
        if self.pausa_abierta:
            self._draw_pause_overlay(self.screen)

    def run(self) -> None:
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.step(dt)
            if not self.headless:
                pygame.display.flip()
        self.pantalla_actual.on_leave()
        self.progreso.guardar()
        self.diplomas.detener_servidor()
        pygame.quit()
