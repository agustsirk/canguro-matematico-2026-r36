# -*- coding: utf-8 -*-
"""
Boleta Oficial de Resultados, Sello Antifraude, Código QR de WhatsApp / Solana
y Exportador de Diploma Wi-Fi (`PantallaResultados`).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple
import pygame

from config import PAGE_LEFT, PAGE_TOP, PAGE_W, POINTS_COLORS
from game.input_mgr import InputFrame
from game.models import ResultadoExamen, SesionExamen
from game.pages.base import PantallaBase
from game.qrcode_gen import render_qr_surface
from game.storage import ACHIEVEMENTS_CATALOG


class PantallaResultados(PantallaBase):
    """Muestra medalla, puntaje oficial, honestidad, QR WhatsApp/Solana y Diploma Wi-Fi."""

    screen_id = "resultados"
    titulo = "Boleta Oficial · Canguro 2026"
    categoria = "BOLETA"

    ACTIONS: Tuple[Tuple[str, str], ...] = (
        ("qr_wa", "Código QR para Enviar a WhatsApp de Papá"),
        ("diploma", "Guardar Diploma PNG + Wi-Fi (Imprimir / WhatsApp)"),
        ("revisar", "Revisar Preguntas y Respuestas Oficiales"),
        ("reintentar", "Volver a Intentar este Nivel"),
        ("niveles", "Elegir Otro Nivel (1° a 11°)"),
    )

    def __init__(self, app) -> None:
        super().__init__(app)
        self.resultado: Optional[ResultadoExamen] = None
        self.nuevos_logros: List[str] = []
        self.sel: int = 0
        self.wifi_info: str = ""
        self.qr_open: bool = False
        self.qr_mode: str = "whatsapp"  # "whatsapp" | "solana"
        self._qr_surf: Optional[pygame.Surface] = None
        self._qr_url: str = ""

    def cargar_resultado(self, res: ResultadoExamen, nuevos_logros: List[str]) -> None:
        self.resultado = res
        self.nuevos_logros = list(nuevos_logros)
        self.sel = 0
        self.wifi_info = ""
        self.qr_open = False
        self.qr_mode = "whatsapp"
        self._qr_surf = None
        self._qr_url = ""

    def _build_qr(self, mode: str) -> None:
        if self.resultado is None:
            return
        prof = self.app.progreso.perfil_activo
        tel = self.resultado.telemetria
        if mode == "solana" and tel is not None and tel.solana_url:
            self.qr_mode = "solana"
            self._qr_url = tel.solana_url
        else:
            self.qr_mode = "whatsapp"
            if tel is not None:
                txt = self.app.notificador.build_whatsapp_text(str(prof["full_name"]), self.resultado, tel)
            else:
                txt = f"Canguro 2026 · {prof['name']} · {self.resultado.level_title}: {self.resultado.score:.2f}/{self.resultado.max_score:.0f} pts"
            self._qr_url = self.app.notificador.build_wa_me_url(txt)
        self._qr_surf = render_qr_surface(self._qr_url, target_px=316)

    def footer_hints(self) -> str:
        if self.qr_open:
            return "Escanea con tu celular · X: Alternar QR WhatsApp / Solana · B o A: Cerrar"
        return "↑/↓: Elegir Acción · A: Confirmar · B: Niveles · R2: Tema"

    def handle_input(self, frame: InputFrame) -> None:
        if self.qr_open:
            if frame.b or frame.a:
                self.qr_open = False
                self.app.audio.play("click")
            elif frame.x and self.resultado is not None:
                tel = self.resultado.telemetria
                if self.qr_mode == "whatsapp" and tel is not None and tel.solana_url:
                    self._build_qr("solana")
                    self.app.audio.play("jump")
                else:
                    self._build_qr("whatsapp")
                    self.app.audio.play("click")
            return

        if frame.b:
            self.app.ir_a("niveles", direccion=-1)
            return
        if frame.dy != 0:
            self.sel = (self.sel + frame.dy) % len(self.ACTIONS)
            self.app.audio.play("click")
        if frame.a and self.resultado is not None:
            key = self.ACTIONS[self.sel][0]
            if key == "qr_wa":
                self.app.ui.sello_timer = 0.0
                self.app.ui.particulas.clear()
                self._build_qr("whatsapp")
                self.qr_open = True
                self.app.audio.play("jump")
            elif key == "revisar":
                def _go_review() -> None:
                    assert self.resultado is not None
                    ses = SesionExamen(
                        level_id=self.resultado.level_id,
                        level_title=self.resultado.level_title,
                        mode=self.resultado.mode,
                        questions=self.resultado.questions,
                    )
                    ses.answers = dict(self.resultado.answers)
                    ses.finished = True
                    self.app.abrir_revision(ses)

                if self.app.seguridad.modo_blindado:
                    self.app.pedir_pin_papa("PIN de Papá para revisar claves", _go_review)
                else:
                    _go_review()
            elif key == "diploma":
                prof = self.app.progreso.perfil_activo
                tel = self.resultado.telemetria
                wa_url = ""
                sol_url = ""
                if tel is not None:
                    txt = self.app.notificador.build_whatsapp_text(str(prof["full_name"]), self.resultado, tel)
                    wa_url = self.app.notificador.build_wa_me_url(txt)
                    sol_url = tel.solana_url
                out = self.app.diplomas.exportar(
                    str(prof["full_name"]),
                    self.resultado,
                    iniciar_wifi=True,
                    wa_url=wa_url,
                    solana_url=sol_url,
                )
                self.wifi_info = f"Abre en tu celular: {out.wifi_url}"
                self.app.audio.play("stamp")
                self.app.ui.lanzar_confeti(28)
                self.app.ui.mostrar_aviso("¡Diploma + botón WhatsApp listos en Wi-Fi!", (34, 166, 98), 1.8)
            elif key == "reintentar":
                self.app.iniciar_examen(self.resultado.level_id, self.resultado.mode)
            elif key == "niveles":
                self.app.ir_a("niveles", direccion=-1)

    def _draw_qr_overlay(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        ui = self.app.ui
        dim = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        dim.fill((12, 20, 42, 192))
        surf.blit(dim, (0, 0))

        box = pygame.Rect(88, 56, 544, 594)
        is_sol = self.qr_mode == "solana"
        accent = (136, 68, 218) if is_sol else (28, 162, 86)
        ui.draw_card(surf, box, (254, 255, 255), accent, 4, 18)

        title = "QR SOLANA EXPLORER (ON-CHAIN)" if is_sol else "ESCANEA PARA ENVIAR A WHATSAPP"
        t1 = ui.font(19, bold=True).render(title, True, accent)
        surf.blit(t1, (box.centerx - t1.get_width() // 2, box.y + 18))

        tel = self.resultado.telemetria if self.resultado else None
        sub = (
            f"Sello Papá: {tel.seal_code}  ·  {tel.honesty_label}"
            if tel is not None
            else "Reporte oficial Canguro Matemático 2026"
        )
        t2 = ui.font(13, bold=True).render(sub, True, theme["ink"])
        surf.blit(t2, (box.centerx - t2.get_width() // 2, box.y + 48))

        if self._qr_surf is not None:
            qrect = self._qr_surf.get_rect(center=(box.centerx, box.y + 244))
            ui.draw_card(surf, qrect.inflate(18, 18), (255, 255, 255), accent, 3, 14)
            surf.blit(self._qr_surf, qrect)

        lines = [
            "1. Abre la cámara de tu celular y apunta al QR.",
            "2. Toca el enlace para abrir WhatsApp con el reporte ya redactado.",
            "3. El Sello Papá (K26) confirma que no fue alterado.",
        ]
        if is_sol:
            lines = [
                "1. Escanea para abrir la transacción real en Solana Explorer.",
                "2. Contiene el Memo inmutable con puntaje, tiempo y sello K26.",
                f"Tx: {tel.solana_tx[:34]}..." if tel and tel.solana_tx else "",
            ]
        for i, ln in enumerate(lines):
            ls = ui.font(13, bold=(i == 2)).render(ln, True, theme["muted"] if i < 2 else accent)
            surf.blit(ls, (box.centerx - ls.get_width() // 2, box.y + 436 + i * 24))

        sol_hint = (
            "Pulsa [X] para alternar QR WhatsApp ↔ Solana"
            if (tel and tel.solana_url)
            else "Activa Solana en Panel de Papá para QR on-chain · [B] Cerrar"
        )
        hs = ui.font(12, bold=True).render(sol_hint, True, theme["accent2"])
        surf.blit(hs, (box.centerx - hs.get_width() // 2, box.bottom - 34))

    def draw(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        if self.resultado is None:
            return
        ui = self.app.ui
        res = self.resultado
        tel = res.telemetria

        # Tarjeta principal de medalla, puntaje y sello antifraude
        top = pygame.Rect(PAGE_LEFT + 8, PAGE_TOP + 4, PAGE_W - 16, 178)
        ui.draw_card(surf, top, (255, 255, 255), res.medal_rim, 3, 14)

        ui.draw_medalla(surf, top.x + 70, top.y + 66, 42, res.medal_rgb, res.medal_rim)

        modo_lbl = {
            "practica": "Aventura Práctica",
            "simulacro": "Simulacro Oficial KSF",
            "relampago": "Reto Relámpago 5×",
        }.get(res.mode, res.mode)

        t_med = ui.font(21, bold=True).render(res.medal_name.upper(), True, res.medal_rim)
        t_lvl = ui.font(13, bold=True).render(
            f"{res.level_title} · {modo_lbl}" + (" · BLINDADO" if (tel and tel.blindado) else ""),
            True,
            theme["muted"],
        )
        t_sc = ui.font(28, bold=True).render(f"{res.score:.2f} / {res.max_score:.0f} pts", True, theme["accent"])
        mins = int(res.elapsed_sec // 60)
        secs = int(res.elapsed_sec % 60)
        t_det = ui.font(12, bold=True).render(
            f"✓ {res.correct}  ·  ✕ {res.wrong}  ·  ○ {res.blank} blanco  ·  ★ Racha {res.best_streak}  ·  {mins:02d}:{secs:02d}",
            True,
            theme["ink"],
        )

        tx = top.x + 138
        surf.blit(t_med, (tx, top.y + 10))
        surf.blit(t_lvl, (tx, top.y + 36))
        surf.blit(t_sc, (tx, top.y + 58))
        surf.blit(t_det, (tx, top.y + 96))

        if tel is not None:
            hon_col = (24, 148, 82) if tel.honesty_status == "HONEST" else (214, 48, 66)
            t_hon = ui.font(12, bold=True).render(
                f"{tel.honesty_label} · Sello {tel.seal_code} · +{tel.cang_earned} $CANG",
                True,
                hon_col,
            )
            surf.blit(t_hon, (tx, top.y + 118))
            extra = f"Intento #{tel.attempt_num} · Prom {tel.avg_sec_per_answered:.1f}s/p"
            if tel.solana_tx:
                extra += f" · Solana ✓ ({tel.solana_tx[:8]}...)"
            elif self.app.seguridad.cfg.get("solana_enabled"):
                extra += " · Solana: enviando..."
            surf.blit(ui.font(11, bold=True).render(extra, True, theme["accent2"]), (tx, top.y + 140))
        elif self.nuevos_logros:
            names = [a["title"] for a in ACHIEVEMENTS_CATALOG if a["id"] in self.nuevos_logros]
            ach_s = ui.font(12, bold=True).render("★ Nuevo logro: " + ", ".join(names[:2]), True, (34, 166, 98))
            surf.blit(ach_s, (tx, top.y + 128))

        # Gráfica compacta por bloque (3 / 4 / 5 puntos)
        chart = pygame.Rect(PAGE_LEFT + 8, top.bottom + 8, PAGE_W - 16, 118)
        ui.draw_card(surf, chart, theme["card_bg"], theme["card_border"], 2, 12)
        ch_t = ui.font(13, bold=True).render("DESEMPEÑO POR BLOQUE DE DIFICULTAD", True, theme["accent2"])
        surf.blit(ch_t, (chart.x + 14, chart.y + 8))

        for bi, pval in enumerate((3, 4, 5)):
            ok_c, tot_c = res.block_stats.get(pval, (0, 0))
            by = chart.y + 32 + bi * 27
            col = POINTS_COLORS[pval]
            lbl = ui.font(13, bold=True).render(f"Bloque {pval} pts:", True, col)
            surf.blit(lbl, (chart.x + 16, by))

            bar = pygame.Rect(chart.x + 132, by + 2, 418, 18)
            pygame.draw.rect(surf, (226, 232, 242), bar, border_radius=6)
            if tot_c > 0 and ok_c > 0:
                fw = max(8, int(bar.width * (ok_c / tot_c)))
                pygame.draw.rect(surf, col, (bar.x, bar.y, fw, bar.height), border_radius=6)
            pygame.draw.rect(surf, col, bar, 2, border_radius=6)

            pct = int(round(100 * ok_c / tot_c)) if tot_c > 0 else 0
            cnt = ui.font(12, bold=True).render(f"{ok_c}/{tot_c} ({pct}%)", True, theme["ink"])
            surf.blit(cnt, (bar.right + 10, by + 1))

        # Aviso de URL Wi-Fi si se exportó diploma
        act_y = chart.bottom + 8
        if self.wifi_info:
            wbox = pygame.Rect(PAGE_LEFT + 8, act_y, PAGE_W - 16, 30)
            ui.draw_card(surf, wbox, (234, 252, 240), (34, 166, 98), 2, 9)
            wt = ui.font(12, bold=True).render(self.wifi_info, True, (18, 102, 56))
            surf.blit(wt, (wbox.centerx - wt.get_width() // 2, wbox.centery - wt.get_height() // 2))
            act_y = wbox.bottom + 6

        # 5 botones de acción (incluye QR WhatsApp + Diploma Wi-Fi)
        btn_h = 38 if self.wifi_info else 42
        btn_step = 44 if self.wifi_info else 48
        for i, (key, label) in enumerate(self.ACTIONS):
            r = pygame.Rect(PAGE_LEFT + 28, act_y + i * btn_step, PAGE_W - 56, btn_h)
            is_sel = i == self.sel
            disp = label
            if key == "revisar" and self.app.seguridad.modo_blindado:
                disp += " [PIN Papá]"
            bg = (28, 158, 86) if (is_sel and key == "qr_wa") else (theme["accent"] if is_sel else (255, 255, 255))
            fg = (255, 255, 255) if is_sel else theme["ink"]
            bd = (255, 222, 86) if is_sel else ((34, 166, 98) if key == "qr_wa" else theme["card_border"])
            ui.draw_card(surf, r, bg, bd, 3 if is_sel else 2, 10)
            ts = ui.font(14, bold=True).render(("▶ " if is_sel else "   ") + disp, True, fg)
            surf.blit(ts, (r.x + 14, r.centery - ts.get_height() // 2))

        if self.qr_open:
            self._draw_qr_overlay(surf, theme)
