# -*- coding: utf-8 -*-
"""
Coordinador principal POO (`CanguroApp`) de 'Canguro Matemático 2026' para R36 Ultra (720x720).

Compone 10 subsistemas desacoplados:
  - `BancoPreguntas`: 10 exámenes KSF 2026 (264 reactivos) + caché LRU de PNGs
  - `GestorProgreso`: persistencia multi-perfil JSON (`save_canguro2026.json`)
  - `GestorSeguridad`: Candado Papá (PIN), Modo Blindado, Telemetría, Bitácora HMAC y $CANG
  - `NotificadorPapa`: WhatsApp (QR `wa.me` + CallMeBot), Telegram (+ foto Diploma) y cola offline
  - `ClienteSolana`: SPL Memo Ed25519 en Python puro (Devnet / Mainnet-beta)
  - `ExportadorDiploma`: diplomas PNG 1200×900 + galería Wi-Fi (puerto 8087)
  - `SintetizadorAudio`, `InputManager`, `DibujadorCuaderno`, `GestorTransiciones`
"""

from __future__ import annotations

import os
import random
from typing import Callable, Dict, List, Optional
import pygame

from config import APP_TITLE, FPS, SCREEN_H, SCREEN_W, THEMES
from game.audio import SintetizadorAudio
from game.bank import BancoPreguntas
from game.diploma import ExportadorDiploma
from game.input_mgr import InputFrame, InputManager
from game.models import Pregunta, ResultadoExamen, SesionExamen
from game.notifier import NotificadorPapa
from game.pages.base import PantallaBase
from game.pages.cover_page import PantallaPortada
from game.pages.exam_page import PantallaExamen
from game.pages.level_select_page import PantallaNiveles
from game.pages.papa_page import PantallaPapa
from game.pages.results_page import PantallaResultados
from game.pages.trophies_page import PantallaTrofeos
from game.security import GestorSeguridad, PIN_LABELS
from game.solana_client import ClienteSolana
from game.storage import GestorProgreso
from game.transitions import GestorTransiciones
from game.ui_kit import DibujadorCuaderno


class CanguroApp:
    """Aplicación principal de Canguro Matemático 2026 (720x720, 60 FPS)."""

    PAUSE_ITEMS = (
        ("continuar", "Seguir donde estaba"),
        ("niveles", "Elegir Nivel (1° a 11°)"),
        ("trofeos", "Sala de Trofeos y Medallas"),
        ("papa", "Panel de Papá (PIN · Antifraude · Solana)"),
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
        self.seguridad = GestorSeguridad(base_dir)
        self.notificador = NotificadorPapa(base_dir, self.seguridad)
        self.solana = ClienteSolana(base_dir, self.seguridad)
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
            "papa": PantallaPapa(self),
        }
        self.pantalla_id: str = "portada"

        self.pausa_abierta: bool = False
        self.pausa_sel: int = 0

        # Overlay de PIN de Papá
        self.pin_abierto: bool = False
        self.pin_titulo: str = "PIN DE PAPÁ"
        self.pin_entrada: List[str] = []
        self.pin_error_msg: str = ""
        self._pin_callback: Optional[Callable[[], None]] = None

        self._buf_origen = pygame.Surface((SCREEN_W, SCREEN_H))
        self._buf_destino = pygame.Surface((SCREEN_W, SCREEN_H))

        # Detectar si la sesión anterior fue cerrada bruscamente a mitad de examen
        prev_ab = self.seguridad.detectar_abandono_pendiente()
        if prev_ab is not None and not headless:
            self.notificador.notificar_abandono(prev_ab)
        if not headless:
            self.notificador.vaciar_cola_async()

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

    def pedir_pin_papa(self, titulo: str, on_unlock: Callable[[], None]) -> None:
        """Abre el candado de secuencia de botones de Papá."""
        self.pin_abierto = True
        self.pin_titulo = titulo
        self.pin_entrada = []
        self.pin_error_msg = ""
        self._pin_callback = on_unlock
        self.audio.play("click")

    def _registrar_abandono_si_en_curso(self) -> None:
        exam_pg = self.pantallas.get("examen")
        if not isinstance(exam_pg, PantallaExamen):
            return
        ses = exam_pg.sesion
        if (
            self.pantalla_id == "examen"
            and ses is not None
            and not exam_pg.review_mode
            and not ses.finished
            and ses.attempt_id
        ):
            prof = self.progreso.perfil_activo
            entry = self.seguridad.registrar_abandono_voluntario(
                attempt_id=ses.attempt_id,
                profile_id=str(prof["id"]),
                profile_name=str(prof["name"]),
                level_id=ses.level_id,
                level_title=ses.level_title,
                mode=ses.mode,
                answered=len(ses.answers),
                total=len(ses.questions),
                elapsed_sec=ses.elapsed_sec,
            )
            ses.finished = True
            if not self.headless:
                self.notificador.notificar_abandono(entry)

    def ir_a(self, target_id: str, direccion: int = 1) -> None:
        if target_id not in self.pantallas or target_id == self.pantalla_id:
            return
        if self.pantalla_id == "examen" and target_id != "resultados":
            self._registrar_abandono_si_en_curso()
        self.render_pantalla(self.pantalla_id, self._buf_origen)
        self.pantalla_actual.on_leave()
        self.pantalla_id = target_id
        self.pantalla_actual.on_enter()
        self.render_pantalla(self.pantalla_id, self._buf_destino)
        snd = self.transiciones.iniciar(self._buf_origen, self._buf_destino, direccion=direccion)
        self.audio.play(snd)

    @staticmethod
    def _shuffle_by_blocks(questions: List[Pregunta]) -> List[Pregunta]:
        """Baraja preguntas dentro de cada bloque (3, 4 y 5 puntos) preservando la progresión."""
        out: List[Pregunta] = []
        rng = random.Random()
        for pts in (3, 4, 5):
            grp = [q for q in questions if q.points == pts]
            rng.shuffle(grp)
            out.extend(grp)
        return out

    def iniciar_examen(self, level_id: str, mode: str = "practica", force_unlocked: bool = False) -> None:
        # En Modo Blindado, la Aventura Práctica (que revela claves al instante) requiere PIN de Papá
        if self.seguridad.modo_blindado and mode == "practica" and not force_unlocked:
            self.pedir_pin_papa(
                "Modo Blindado: PIN Papá para Práctica",
                lambda: self.iniciar_examen(level_id, mode, force_unlocked=True),
            )
            return

        lv = self.banco.get_level(level_id)
        prof = self.progreso.perfil_activo
        prof["last_level"] = lv.id
        self.progreso.guardar()

        if mode == "relampago":
            qs = self.banco.build_lightning_pack(lv.id, count=5)
            dur = 15
        else:
            qs = list(lv.questions)
            if self.seguridad.modo_blindado and self.seguridad.barajar_preguntas:
                qs = self._shuffle_by_blocks(qs)
            dur = lv.duration_min

        att_id, att_num, prior_ab = self.seguridad.registrar_inicio(
            profile_id=str(prof["id"]),
            profile_name=str(prof["name"]),
            level_id=lv.id,
            level_title=lv.title,
            mode=mode,
            total=len(qs),
        )
        if not self.headless:
            self.notificador.notificar_inicio(str(prof["name"]), lv.title, mode, att_num)

        ses = SesionExamen(
            level_id=lv.id,
            level_title=lv.title,
            mode=mode,
            questions=qs,
            duration_min=dur,
            attempt_id=att_id,
            attempt_num=att_num,
            prior_abandons=prior_ab,
        )
        exam_page = self.pantallas["examen"]
        assert isinstance(exam_page, PantallaExamen)
        exam_page.iniciar_sesion(ses, review_mode=False)
        if self.pantalla_id == "examen":
            self.audio.play("jump")
        else:
            self.ir_a("examen", direccion=1)

    def checkpoint_sesion_activa(self, ses: SesionExamen) -> None:
        if not ses.attempt_id or ses.finished:
            return
        prof = self.progreso.perfil_activo
        self.seguridad.actualizar_intento_activo(
            {
                "attempt_id": ses.attempt_id,
                "profile_id": str(prof["id"]),
                "profile_name": str(prof["name"]),
                "level_id": ses.level_id,
                "level_title": ses.level_title,
                "mode": ses.mode,
                "answered": len(ses.answers),
                "total": len(ses.questions),
                "elapsed_sec": round(ses.elapsed_sec, 1),
            }
        )

    def finalizar_sesion(self, ses: SesionExamen) -> None:
        ses.finished = True
        res = ses.compute_result()
        prof = self.progreso.perfil_activo
        tel = self.seguridad.evaluar_y_registrar_fin(
            attempt_id=ses.attempt_id or "LOCAL",
            attempt_num=ses.attempt_num,
            prior_abandons=ses.prior_abandons,
            profile_id=str(prof["id"]),
            profile_name=str(prof["name"]),
            res=res,
            question_times=ses.question_times,
        )
        res.telemetria = tel
        new_ach = self.progreso.registrar_resultado(res)
        self.mostrar_resultados(res, new_ach)

        # Generar Diploma PNG en segundo plano ligero si Telegram está activo, y disparar WhatsApp/Telegram + Solana
        if not self.headless:
            photo_path = None
            if self.seguridad.cfg.get("telegram_bot_token") and self.seguridad.cfg.get("telegram_chat_id"):
                try:
                    dip = self.diplomas.exportar(str(prof["full_name"]), res, iniciar_wifi=False)
                    photo_path = dip.png_path
                except Exception:
                    photo_path = None

            if self.seguridad.cfg.get("solana_enabled"):
                def _after_sol(ok: bool, sig: str, url: str) -> None:
                    self.notificador.notificar_fin(str(prof["full_name"]), res, tel, photo_path=photo_path)

                self.solana.publicar_resultado_async(str(prof["name"]), res, tel, on_done=_after_sol)
            else:
                self.notificador.notificar_fin(str(prof["full_name"]), res, tel, photo_path=photo_path)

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

    def _handle_pin_input(self, frame: InputFrame) -> None:
        if frame.b:
            if self.pin_entrada:
                self.pin_entrada.pop()
                self.pin_error_msg = ""
                self.audio.play("click")
            else:
                self.pin_abierto = False
                self._pin_callback = None
                self.audio.play("click")
            return
        if frame.select_btn:
            self.pin_entrada.clear()
            self.pin_error_msg = ""
            self.audio.play("click")
            return

        token = ""
        if frame.dy < 0:
            token = "UP"
        elif frame.dy > 0:
            token = "DOWN"
        elif frame.dx < 0:
            token = "LEFT"
        elif frame.dx > 0:
            token = "RIGHT"
        elif frame.l1:
            token = "L1"
        elif frame.r1:
            token = "R1"
        elif frame.a:
            token = "A"
        elif frame.x:
            token = "X"
        elif frame.y:
            token = "Y"

        if not token:
            return

        target_len = len(self.seguridad.cfg.get("papa_pin", []))
        self.pin_entrada.append(token)
        self.pin_error_msg = ""
        self.audio.play("click")

        if len(self.pin_entrada) >= target_len:
            if self.seguridad.verificar_pin(self.pin_entrada):
                cb = self._pin_callback
                self.pin_abierto = False
                self._pin_callback = None
                self.pin_entrada.clear()
                self.audio.play("ok")
                if cb:
                    cb()
            else:
                self.pin_entrada.clear()
                self.pin_error_msg = "PIN incorrecto · Intenta de nuevo"
                self.audio.play("retry")

    def _draw_pin_overlay(self, surf: pygame.Surface) -> None:
        dim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        dim.fill((12, 20, 42, 192))
        surf.blit(dim, (0, 0))

        box = pygame.Rect(98, 174, 524, 344)
        self.ui.draw_card(surf, box, (254, 255, 255), self.theme["accent"], 4, 18)

        t1 = self.ui.font(20, bold=True).render(self.pin_titulo, True, self.theme["accent"])
        t2 = self.ui.font(13, bold=True).render(
            "Ingresa la secuencia secreta con los botones de la R36 Ultra",
            True,
            self.theme["muted"],
        )
        surf.blit(t1, (box.centerx - t1.get_width() // 2, box.y + 22))
        surf.blit(t2, (box.centerx - t2.get_width() // 2, box.y + 54))

        target_len = max(4, len(self.seguridad.cfg.get("papa_pin", [])))
        slot_w = 56
        gap = 12
        total_w = target_len * slot_w + (target_len - 1) * gap
        sx0 = box.centerx - total_w // 2
        sy = box.y + 114
        for i in range(target_len):
            sr = pygame.Rect(sx0 + i * (slot_w + gap), sy, slot_w, 60)
            filled = i < len(self.pin_entrada)
            bg = self.theme["accent2"] if filled else (242, 246, 254)
            bd = (255, 218, 86) if i == len(self.pin_entrada) else self.theme["card_border"]
            self.ui.draw_card(surf, sr, bg, bd, 3 if i == len(self.pin_entrada) else 2, 10)
            lbl = PIN_LABELS.get(self.pin_entrada[i], "•") if filled else "·"
            ls = self.ui.font(22 if len(lbl) <= 1 else 16, bold=True).render(
                lbl,
                True,
                (255, 255, 255) if filled else self.theme["muted"],
            )
            surf.blit(ls, (sr.centerx - ls.get_width() // 2, sr.centery - ls.get_height() // 2))

        if self.pin_error_msg:
            err = self.ui.font(14, bold=True).render(self.pin_error_msg, True, (220, 58, 76))
            surf.blit(err, (box.centerx - err.get_width() // 2, sy + 82))

        h1 = self.ui.font(12, bold=True).render(
            "Botones válidos: ↑ ↓ ← → L1 R1 A X Y",
            True,
            self.theme["ink"],
        )
        h2 = self.ui.font(12, bold=True).render(
            "B: Borrar / Cancelar   ·   SELECT: Limpiar",
            True,
            self.theme["muted"],
        )
        surf.blit(h1, (box.centerx - h1.get_width() // 2, box.bottom - 62))
        surf.blit(h2, (box.centerx - h2.get_width() // 2, box.bottom - 36))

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
            elif key == "papa":
                self.pausa_abierta = False
                self.pedir_pin_papa("PANEL SECRETO DE PAPÁ", lambda: self.ir_a("papa", direccion=1))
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
                self._registrar_abandono_si_en_curso()
                self.pantalla_actual.on_leave()
                self.progreso.guardar()
                self.running = False

    def _draw_pause_overlay(self, surf: pygame.Surface) -> None:
        dim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        dim.fill((12, 20, 42, 178))
        surf.blit(dim, (0, 0))

        box = pygame.Rect(88, 44, 544, 628)
        self.ui.draw_card(surf, box, (254, 255, 255), self.theme["accent"], 4, 18)
        t = self.ui.font(20, bold=True).render("MENÚ · CANGURO MATEMÁTICO 2026", True, self.theme["accent"])
        surf.blit(t, (box.centerx - t.get_width() // 2, box.y + 14))

        prof = self.progreso.perfil_activo
        for i, (key, base_txt) in enumerate(self.PAUSE_ITEMS):
            r = pygame.Rect(box.x + 22, box.y + 52 + i * 53, box.width - 44, 44)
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
            bg = self.theme["accent"] if is_sel else ((248, 242, 255) if key == "papa" else (244, 248, 255))
            fg = (255, 255, 255) if is_sel else self.theme["ink"]
            self.ui.draw_card(surf, r, bg, (255, 220, 86) if is_sel else self.theme["card_border"], 2, 10)
            s = self.ui.font(14, bold=True).render(("▶ " if is_sel else "   ") + txt, True, fg)
            surf.blit(s, (r.x + 14, r.centery - s.get_height() // 2))

        foot = self.ui.font(12, bold=True).render(
            "SELECT + START: Salida rápida segura a EmulationStation",
            True,
            self.theme["muted"],
        )
        surf.blit(foot, (box.centerx - foot.get_width() // 2, box.bottom - 22))

    def step(self, dt: float, frame: Optional[InputFrame] = None) -> None:
        if frame is None:
            frame = self.input_mgr.poll()

        if frame.quit_requested or frame.exit_combo:
            self._registrar_abandono_si_en_curso()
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

        if self.pin_abierto:
            self._handle_pin_input(frame)
        elif self.pausa_abierta:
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
        if self.pin_abierto:
            self._draw_pin_overlay(self.screen)

    def run(self) -> None:
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.step(dt)
            if not self.headless:
                pygame.display.flip()
        self._registrar_abandono_si_en_curso()
        self.pantalla_actual.on_leave()
        self.progreso.guardar()
        self.diplomas.detener_servidor()
        pygame.quit()
