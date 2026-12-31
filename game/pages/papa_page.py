# -*- coding: utf-8 -*-
"""
Panel Secreto de Papá (`PantallaPapa`) protegido por PIN de botones en R36 Ultra.

Incluye 3 pestañas navegables con L1/R1 o ←/→:
  1. SEGURIDAD Y CANALES: Modo Examen Blindado, Barajar preguntas, Solana On-Chain
     (devnet/mainnet + dirección de wallet), estado de integridad HMAC y pruebas en vivo.
  2. BITÁCORA ANTIFRAUDE: Historial encadenado de intentos, abandonos, velocidad/preg,
     alertas de adivinanza, sellos K26 y confirmaciones de Solana.
  3. BANCO $CANG Y PREMIOS: Saldo de Canguro-Coins de cada perfil y canje de premios reales.
"""

from __future__ import annotations

from typing import Dict, List, Tuple
import pygame

from config import PAGE_LEFT, PAGE_TOP, PAGE_W
from game.input_mgr import InputFrame
from game.pages.base import PantallaBase
from game.security import REWARD_CATALOG


class PantallaPapa(PantallaBase):
    """Centro de control parental, auditoría antifraude y premios $CANG."""

    screen_id = "papa"
    titulo = "Panel de Papá · Antifraude y Solana"
    categoria = "TROFEOS"

    TABS: Tuple[str, ...] = ("Seguridad", "Bitácora", "Banco $CANG")

    SEC_ITEMS: Tuple[Tuple[str, str], ...] = (
        ("blindado", "Modo Examen Blindado (bloquea claves): "),
        ("barajar", "Barajar orden de preguntas (3/4/5 pts): "),
        ("solana", "Registro Inmutable Solana Memo: "),
        ("cluster", "Red Solana: "),
        ("test_notify", "Probar Aviso WhatsApp / Telegram ahora"),
        ("test_solana", "Probar Memo en Solana ahora"),
    )

    def __init__(self, app) -> None:
        super().__init__(app)
        self.tab_idx: int = 0
        self.sel: int = 0
        self.log_scroll: int = 0

    def on_enter(self) -> None:
        self.app.seguridad.cargar_auditoria()
        self.sel = 0
        self.log_scroll = 0

    def footer_hints(self) -> str:
        if self.tab_idx == 2:
            return "L1/R1: Pestaña · ↑/↓: Premio · X: Cambiar Perfil · A: Canjear · B: Salir"
        if self.tab_idx == 1:
            return "L1/R1: Pestaña · ↑/↓: Desplazar Bitácora · B: Salir del Panel"
        return "L1/R1: Pestaña · ↑/↓: Opción · A: Cambiar / Probar · B: Salir"

    def handle_input(self, frame: InputFrame) -> None:
        if frame.b:
            self.app.ir_a("portada", direccion=-1)
            return

        if frame.l1 or frame.r1 or (frame.dx != 0 and self.tab_idx != 2):
            step = 1 if (frame.r1 or frame.dx > 0) else -1
            self.tab_idx = (self.tab_idx + step) % len(self.TABS)
            self.sel = 0
            self.log_scroll = 0
            self.app.audio.play("click")
            return

        if self.tab_idx == 0:
            self._handle_sec_tab(frame)
        elif self.tab_idx == 1:
            entries = list(reversed(self.app.seguridad.audit_entries))
            if frame.dy != 0 and entries:
                self.log_scroll = max(0, min(max(0, len(entries) - 8), self.log_scroll + frame.dy))
                self.app.audio.play("click")
        else:
            self._handle_rewards_tab(frame)

    def _handle_sec_tab(self, frame: InputFrame) -> None:
        seg = self.app.seguridad
        if frame.dy != 0:
            self.sel = (self.sel + frame.dy) % len(self.SEC_ITEMS)
            self.app.audio.play("click")
        if frame.a:
            key = self.SEC_ITEMS[self.sel][0]
            if key == "blindado":
                seg.cfg["modo_blindado"] = not seg.modo_blindado
                seg.guardar_config()
                self.app.audio.play("ok")
                self.app.ui.mostrar_aviso(
                    "Modo Blindado ACTIVADO" if seg.modo_blindado else "Modo Blindado desactivado",
                    (34, 166, 98) if seg.modo_blindado else (224, 108, 22),
                    1.3,
                )
            elif key == "barajar":
                seg.cfg["barajar_preguntas"] = not seg.barajar_preguntas
                seg.guardar_config()
                self.app.audio.play("click")
            elif key == "solana":
                seg.cfg["solana_enabled"] = not bool(seg.cfg.get("solana_enabled", False))
                seg.guardar_config()
                self.app.audio.play("ok")
            elif key == "cluster":
                cur = str(seg.cfg.get("solana_cluster", "devnet"))
                seg.cfg["solana_cluster"] = "mainnet-beta" if cur == "devnet" else "devnet"
                seg.guardar_config()
                self.app.audio.play("click")
            elif key == "test_notify":
                self.app.audio.play("jump")
                self.app.ui.mostrar_aviso("Enviando prueba por Wi-Fi...", self.app.theme["accent2"], 1.3)
                self.app.notificador.enviar_async(
                    "TEST",
                    "PRUEBA CANGURO 2026: Tu R36 Ultra está conectada correctamente para avisos de Papá.",
                    on_done=lambda ok, msg: self.app.ui.mostrar_aviso(
                        "Prueba enviada ✓" if ok else f"Aviso: {msg}",
                        (34, 166, 98) if ok else (224, 108, 22),
                        1.6,
                    ),
                )
            elif key == "test_solana":
                self.app.audio.play("jump")
                self.app.ui.mostrar_aviso("Firmando Memo Ed25519 en Solana...", (136, 68, 218), 1.5)

                def _run_test():
                    ok, sig, _url = self.app.solana.publicar_memo_sync("CANGURO26|PING|R36ULTRA_OK")
                    self.app.ui.mostrar_aviso(
                        f"Solana OK: {sig[:10]}..." if ok else f"Solana: {sig[:34]}",
                        (34, 166, 98) if ok else (220, 58, 76),
                        2.0,
                    )

                import threading
                threading.Thread(target=_run_test, daemon=True).start()

    def _handle_rewards_tab(self, frame: InputFrame) -> None:
        if frame.x or frame.dx != 0:
            step = -1 if frame.dx < 0 else 1
            prof = self.app.progreso.cambiar_perfil(step)
            self.app.audio.play("jump")
            self.app.ui.mostrar_aviso(f"Saldo de {prof['name']}", self.app.theme["accent2"], 1.0)
            return
        if frame.dy != 0:
            self.sel = (self.sel + frame.dy) % len(REWARD_CATALOG)
            self.app.audio.play("click")
        if frame.a:
            prof = self.app.progreso.perfil_activo
            rw = REWARD_CATALOG[self.sel]
            ok, msg = self.app.seguridad.canjear_premio(str(prof["id"]), str(prof["name"]), str(rw["id"]))
            self.app.audio.play("stamp" if ok else "retry")
            if ok:
                self.app.ui.lanzar_confeti(26)
            self.app.ui.mostrar_aviso(msg, (34, 166, 98) if ok else (220, 58, 76), 1.5)

    def draw(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        ui = self.app.ui

        # Barra de 3 pestañas
        ty = PAGE_TOP + 6
        tw = (PAGE_W - 26) // 3
        for i, name in enumerate(self.TABS):
            r = pygame.Rect(PAGE_LEFT + 8 + i * (tw + 5), ty, tw, 34)
            act = i == self.tab_idx
            ui.draw_card(
                surf,
                r,
                theme["accent"] if act else theme["card_bg"],
                (255, 218, 86) if act else theme["card_border"],
                3 if act else 1,
                9,
            )
            t = ui.font(14, bold=True).render(("★ " if act else "") + name, True, (255, 255, 255) if act else theme["ink"])
            surf.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))

        if self.tab_idx == 0:
            self._draw_sec_tab(surf, theme, ty + 44)
        elif self.tab_idx == 1:
            self._draw_log_tab(surf, theme, ty + 44)
        else:
            self._draw_rewards_tab(surf, theme, ty + 44)

    def _draw_sec_tab(self, surf: pygame.Surface, theme: Dict[str, object], y0: int) -> None:
        ui = self.app.ui
        seg = self.app.seguridad
        c = seg.cfg

        # Tarjeta de estado de integridad y canales
        status = pygame.Rect(PAGE_LEFT + 8, y0, PAGE_W - 16, 134)
        intact = seg.audit_intact
        ui.draw_card(
            surf,
            status,
            (238, 252, 242) if intact else (254, 234, 236),
            (34, 166, 98) if intact else (220, 58, 76),
            2,
            12,
        )
        t_int = ui.font(15, bold=True).render(
            "Bitácora HMAC-SHA256: INTACTA ✓" if intact else "¡ALERTA! Bitácora modificada externamente",
            True,
            (18, 118, 66) if intact else (186, 26, 44),
        )
        wa = str(c.get("whatsapp_phone", "")) or "Sin número (ejecuta configurar_papa.sh)"
        cmb = "ACTIVO" if c.get("callmebot_apikey") else "Solo QR"
        tg = "ACTIVO" if (c.get("telegram_bot_token") and c.get("telegram_chat_id")) else "Inactivo"
        w_addr = self.app.solana.pubkey_b58

        lines = [
            f"PIN Papá: {seg.pin_display()}   ·   WhatsApp: {wa[:20]} ({cmb})",
            f"Telegram: {tg}   ·   Último envío: {self.app.notificador.last_status}",
            f"Wallet Solana ({self.app.solana.cluster}): {w_addr[:26]}...",
            f"Estado Solana: {self.app.solana.last_status}   ·   Config: papa_config.json",
        ]
        surf.blit(t_int, (status.x + 14, status.y + 10))
        for li, line in enumerate(lines):
            ls = ui.font(12, bold=(li == 0)).render(line, True, theme["ink"])
            surf.blit(ls, (status.x + 14, status.y + 36 + li * 22))

        # Opciones interactivas
        iy = status.bottom + 14
        for idx, (key, base) in enumerate(self.SEC_ITEMS):
            r = pygame.Rect(PAGE_LEFT + 14, iy + idx * 54, PAGE_W - 28, 46)
            txt = base
            if key == "blindado":
                txt += "ACTIVO (Bloquea trampas)" if seg.modo_blindado else "DESACTIVADO"
            elif key == "barajar":
                txt += "SÍ (Antimemorización)" if seg.barajar_preguntas else "NO (Orden PDF)"
            elif key == "solana":
                txt += "ACTIVO (SPL Memo)" if c.get("solana_enabled") else "DESACTIVADO"
            elif key == "cluster":
                txt += str(c.get("solana_cluster", "devnet")).upper()

            is_sel = idx == self.sel
            bg = theme["accent"] if is_sel else (255, 255, 255)
            fg = (255, 255, 255) if is_sel else theme["ink"]
            bd = (255, 220, 86) if is_sel else theme["card_border"]
            ui.draw_card(surf, r, bg, bd, 3 if is_sel else 2, 10)
            ts = ui.font(15, bold=True).render(("▶ " if is_sel else "   ") + txt, True, fg)
            surf.blit(ts, (r.x + 12, r.centery - ts.get_height() // 2))

    def _draw_log_tab(self, surf: pygame.Surface, theme: Dict[str, object], y0: int) -> None:
        ui = self.app.ui
        entries = list(reversed(self.app.seguridad.audit_entries))

        hdr = ui.font(13, bold=True).render(
            f"EVENTOS REGISTRADOS ({len(entries)}) · Más recientes arriba · ↑/↓ desplazar",
            True,
            theme["accent2"],
        )
        surf.blit(hdr, (PAGE_LEFT + 12, y0))

        if not entries:
            box = pygame.Rect(PAGE_LEFT + 18, y0 + 40, PAGE_W - 36, 90)
            ui.draw_card(surf, box, theme["card_bg"], theme["card_border"], 2, 12)
            t = ui.font(15, bold=True).render("Aún no hay exámenes registrados en la bitácora.", True, theme["muted"])
            surf.blit(t, (box.centerx - t.get_width() // 2, box.centery - t.get_height() // 2))
            return

        visible = entries[self.log_scroll : self.log_scroll + 8]
        for i, e in enumerate(visible):
            r = pygame.Rect(PAGE_LEFT + 8, y0 + 24 + i * 62, PAGE_W - 16, 56)
            ev = str(e.get("event", ""))
            status = str(e.get("honesty_status", ""))
            if ev == "ABANDONED" or status == "FAST_GUESS":
                bg, bd = (254, 236, 238), (220, 58, 76)
            elif ev == "FINISH":
                bg, bd = (238, 252, 242), (34, 166, 98)
            elif ev == "SOLANA_MEMO":
                bg, bd = (244, 238, 254), (136, 68, 218)
            else:
                bg, bd = theme["card_bg"], theme["card_border"]
            ui.draw_card(surf, r, bg, bd, 2, 9)

            ts = str(e.get("ts", ""))[5:16]
            who = str(e.get("profile_name", ""))
            if ev == "FINISH":
                l1 = f"[{ts}] FIN · {who} · {e.get('level_title', '')} · {e.get('score', 0):.1f}/{e.get('max_score', 0):.0f} pts"
                l2 = f"Prom {e.get('avg_sec', 0)}s/p · Ráp:{e.get('fast_answers', 0)} · {status} · +{e.get('cang_earned', 0)} $CANG · {e.get('seal_code', '')}"
            elif ev == "ABANDONED":
                l1 = f"[{ts}] ¡ABANDONO! · {who} · {e.get('level_title', '')} ({e.get('mode', '')})"
                l2 = f"Contestó {e.get('answered', 0)}/{e.get('total', 0)} en {e.get('elapsed_sec', 0)}s · Motivo: {e.get('reason', '')}"
            elif ev == "SOLANA_MEMO":
                l1 = f"[{ts}] SOLANA ON-CHAIN ({e.get('cluster', '')})"
                l2 = f"Tx: {str(e.get('tx_sig', ''))[:44]}..."
            elif ev == "REDEEM":
                l1 = f"[{ts}] CANJE $CANG · {who} · {e.get('reward', '')}"
                l2 = f"Descontado: -{e.get('cost', 0)} $CANG"
            else:
                l1 = f"[{ts}] INICIO · {who} · {e.get('level_title', '')} ({e.get('mode', '')})"
                l2 = f"Intento #{e.get('attempt_num', 1)} · Blindado: {'SÍ' if e.get('blindado') else 'NO'}"

            surf.blit(ui.font(13, bold=True).render(l1[:74], True, theme["ink"]), (r.x + 10, r.y + 8))
            surf.blit(ui.font(11, bold=True).render(l2[:84], True, theme["muted"]), (r.x + 10, r.y + 30))

    def _draw_rewards_tab(self, surf: pygame.Surface, theme: Dict[str, object], y0: int) -> None:
        ui = self.app.ui
        prof = self.app.progreso.perfil_activo
        bal = self.app.seguridad.saldo_cang(str(prof["id"]))

        top = pygame.Rect(PAGE_LEFT + 8, y0, PAGE_W - 16, 92)
        ui.draw_card(surf, top, (255, 252, 238), (224, 152, 22), 3, 14)
        ui.draw_mini_canguro(surf, top.x + 38, top.centery + 2, scale=1.05)
        t1 = ui.font(18, bold=True).render(f"◀  Banco $CANG de {prof['name']}  ▶", True, theme["accent"])
        t2 = ui.font(28, bold=True).render(f"{bal} $CANG disponibles", True, (186, 114, 12))
        t3 = ui.font(11, bold=True).render("Solo se ganan en exámenes verificados HONESTOS (×1.5 en Modo Blindado)", True, theme["muted"])
        surf.blit(t1, (top.x + 78, top.y + 8))
        surf.blit(t2, (top.x + 78, top.y + 32))
        surf.blit(t3, (top.x + 78, top.y + 68))

        ry = top.bottom + 18
        for idx, rw in enumerate(REWARD_CATALOG):
            r = pygame.Rect(PAGE_LEFT + 18, ry + idx * 66, PAGE_W - 36, 56)
            is_sel = idx == self.sel
            cost = int(rw["cost"])
            can_buy = bal >= cost
            bg = theme["accent"] if is_sel else (255, 255, 255)
            fg = (255, 255, 255) if is_sel else theme["ink"]
            bd = (255, 220, 86) if is_sel else ((34, 166, 98) if can_buy else theme["card_border"])
            ui.draw_card(surf, r, bg, bd, 3 if is_sel else 2, 12)

            name_s = ui.font(16, bold=True).render(("▶ " if is_sel else "   ") + str(rw["name"]), True, fg)
            cost_col = (255, 232, 116) if is_sel else ((34, 166, 98) if can_buy else theme["muted"])
            cost_s = ui.font(16, bold=True).render(f"{cost} $CANG", True, cost_col)
            surf.blit(name_s, (r.x + 14, r.centery - name_s.get_height() // 2))
            surf.blit(cost_s, (r.right - cost_s.get_width() - 16, r.centery - cost_s.get_height() // 2))
