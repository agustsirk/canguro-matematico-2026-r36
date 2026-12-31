# -*- coding: utf-8 -*-
"""
Notificador silencioso Wi-Fi (WhatsApp CallMeBot, Telegram con foto del Diploma,
Webhook genérico) + generador de enlace `wa.me` para Código QR y cola offline.

Diseñado para R36 Ultra (ArkOS):
  - 100% biblioteca estándar de Python (`urllib`, `threading`, `json`).
  - Nunca bloquea los 60 FPS: envía todo en hilos daemon con timeout de 7s.
  - Si no hay Wi-Fi (o el alumno lo desactiva), guarda las alertas en `pending_alerts.json`
    y las envía automáticamente en cuanto vuelva a conectarse.
"""

from __future__ import annotations

import json
import os
import threading
from typing import Any, Callable, Dict, List, Optional
import urllib.parse
import urllib.request

from game.models import ResultadoExamen
from game.security import GestorSeguridad, TelemetriaExamen


class NotificadorPapa:
    """Gestiona reportes a WhatsApp/Telegram/Webhook y enlaces QR `wa.me`."""

    TIMEOUT_SEC = 7.0

    def __init__(self, base_dir: str, seguridad: GestorSeguridad) -> None:
        self.base_dir = base_dir
        self.seguridad = seguridad
        self.queue_path = os.path.join(base_dir, "pending_alerts.json")
        self._lock = threading.Lock()
        self.last_status: str = "Listo"

    @staticmethod
    def build_whatsapp_text(
        student_name: str,
        res: ResultadoExamen,
        tel: TelemetriaExamen,
    ) -> str:
        """Construye el reporte compacto y verificable para WhatsApp / QR."""
        modo = {
            "practica": "Práctica",
            "simulacro": "Simulacro KSF",
            "relampago": "Relámpago 5x",
        }.get(res.mode, res.mode)
        mins = int(res.elapsed_sec // 60)
        secs = int(res.elapsed_sec % 60)
        lines = [
            "CANGURO 2026 - REPORTE OFICIAL",
            f"Alumno: {student_name}",
            f"Nivel: {res.level_title} ({modo}{' · BLINDADO' if tel.blindado else ''})",
            f"Puntaje: {res.score:.2f}/{res.max_score:.0f} pts - {res.medal_name}",
            f"Aciertos: {res.correct} | Mal: {res.wrong} | Blanco: {res.blank}",
            f"Tiempo: {mins:02d}:{secs:02d} (prom {tel.avg_sec_per_answered:.1f}s/p)",
            f"Intento #{tel.attempt_num} | Abandonos: {tel.prior_abandons}",
            f"Honestidad: {tel.honesty_score}% ({tel.honesty_label})",
        ]
        if tel.cang_earned > 0:
            lines.append(f"Premio: +{tel.cang_earned} $CANG")
        lines.append(f"Sello Papa: {tel.seal_code}")
        if tel.solana_url:
            lines.append(f"Solana: {tel.solana_url}")
        return "\n".join(lines)

    def build_wa_me_url(self, text: str) -> str:
        """Devuelve enlace universal `https://wa.me/<phone>?text=...` para QR o botón web."""
        phone = "".join(ch for ch in str(self.seguridad.cfg.get("whatsapp_phone", "")) if ch.isdigit())
        encoded = urllib.parse.quote(text, safe="")
        if phone:
            return f"https://wa.me/{phone}?text={encoded}"
        return f"https://wa.me/?text={encoded}"

    def _has_auto_channels(self) -> bool:
        c = self.seguridad.cfg
        has_cmb = bool(str(c.get("whatsapp_phone", "")).strip() and str(c.get("callmebot_apikey", "")).strip())
        has_tg = bool(str(c.get("telegram_bot_token", "")).strip() and str(c.get("telegram_chat_id", "")).strip())
        has_wh = bool(str(c.get("webhook_url", "")).strip())
        return has_cmb or has_tg or has_wh

    def _load_queue(self) -> List[Dict[str, Any]]:
        if not os.path.exists(self.queue_path):
            return []
        try:
            with open(self.queue_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_queue(self, items: List[Dict[str, Any]]) -> None:
        try:
            if not items:
                if os.path.exists(self.queue_path):
                    os.remove(self.queue_path)
                return
            tmp = self.queue_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(items[-30:], fh, ensure_ascii=False, indent=2)
            os.replace(tmp, self.queue_path)
        except Exception:
            pass

    def _send_callmebot(self, text: str) -> bool:
        phone = "".join(ch for ch in str(self.seguridad.cfg.get("whatsapp_phone", "")) if ch.isdigit())
        apikey = str(self.seguridad.cfg.get("callmebot_apikey", "")).strip()
        if not phone or not apikey:
            return False
        qs = urllib.parse.urlencode({"phone": phone, "text": text, "apikey": apikey})
        url = f"https://api.callmebot.com/whatsapp.php?{qs}"
        req = urllib.request.Request(url, headers={"User-Agent": "Canguro2026-R36/2.0"})
        with urllib.request.urlopen(req, timeout=self.TIMEOUT_SEC) as resp:
            return 200 <= resp.status < 300

    def _send_telegram(self, text: str, photo_path: Optional[str] = None) -> bool:
        token = str(self.seguridad.cfg.get("telegram_bot_token", "")).strip()
        chat_id = str(self.seguridad.cfg.get("telegram_chat_id", "")).strip()
        if not token or not chat_id:
            return False

        if photo_path and os.path.isfile(photo_path):
            # Envío multipart/form-data con la foto del Diploma PNG 1200x900
            boundary = "----CanguroR36Boundary2026"
            parts = []
            for k, v in (("chat_id", chat_id), ("caption", text[:1000])):
                parts.append(
                    f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8")
                )
            with open(photo_path, "rb") as fh:
                img_bytes = fh.read()
            fn = os.path.basename(photo_path)
            parts.append(
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{fn}\"\r\n"
                f"Content-Type: image/png\r\n\r\n".encode("utf-8")
                + img_bytes
                + b"\r\n"
            )
            parts.append(f"--{boundary}--\r\n".encode("utf-8"))
            body = b"".join(parts)
            url = f"https://api.telegram.org/bot{token}/sendPhoto"
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            )
        else:
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
            req = urllib.request.Request(url, data=data)

        with urllib.request.urlopen(req, timeout=self.TIMEOUT_SEC) as resp:
            return 200 <= resp.status < 300

    def _send_webhook(self, text: str, meta: Dict[str, Any]) -> bool:
        url = str(self.seguridad.cfg.get("webhook_url", "")).strip()
        if not url:
            return False
        payload = json.dumps({"content": text, "text": text, "meta": meta}, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "Canguro2026-R36/2.0"},
        )
        with urllib.request.urlopen(req, timeout=self.TIMEOUT_SEC) as resp:
            return 200 <= resp.status < 300

    def _dispatch_one(self, item: Dict[str, Any]) -> bool:
        text = str(item.get("text", ""))
        photo = item.get("photo_path")
        meta = item.get("meta", {})
        attempted = 0
        succeeded = 0
        c = self.seguridad.cfg

        if str(c.get("whatsapp_phone", "")).strip() and str(c.get("callmebot_apikey", "")).strip():
            attempted += 1
            try:
                if self._send_callmebot(text):
                    succeeded += 1
            except Exception:
                pass

        if str(c.get("telegram_bot_token", "")).strip() and str(c.get("telegram_chat_id", "")).strip():
            attempted += 1
            try:
                if self._send_telegram(text, photo_path=photo):
                    succeeded += 1
            except Exception:
                pass

        if str(c.get("webhook_url", "")).strip():
            attempted += 1
            try:
                if self._send_webhook(text, meta):
                    succeeded += 1
            except Exception:
                pass

        return attempted > 0 and succeeded > 0

    def enviar_async(
        self,
        event: str,
        text: str,
        photo_path: Optional[str] = None,
        meta: Optional[Dict[str, Any]] = None,
        on_done: Optional[Callable[[bool, str], None]] = None,
    ) -> None:
        """Encola y dispara el envío silencioso en segundo plano sin trabar la consola."""
        if not self._has_auto_channels():
            self.last_status = "QR listo (sin canal auto)"
            if on_done:
                on_done(False, self.last_status)
            return

        item = {
            "event": event,
            "text": text,
            "photo_path": photo_path or "",
            "meta": meta or {},
        }

        def _worker() -> None:
            ok = self._dispatch_one(item)
            with self._lock:
                q = self._load_queue()
                if ok:
                    self.last_status = "Enviado por Wi-Fi ✓"
                    # Aprovechamos para vaciar alertas pendientes anteriores
                    remaining = []
                    for old in q:
                        if not self._dispatch_one(old):
                            remaining.append(old)
                    self._save_queue(remaining)
                else:
                    q.append(item)
                    self._save_queue(q)
                    self.last_status = f"En cola offline ({len(q)})"
            if on_done:
                on_done(ok, self.last_status)

        threading.Thread(target=_worker, daemon=True).start()

    def vaciar_cola_async(self) -> None:
        """Intenta reenviar alertas guardadas offline al iniciar la app."""
        if not self._has_auto_channels():
            return
        with self._lock:
            q = self._load_queue()
        if not q:
            return

        def _worker() -> None:
            with self._lock:
                items = self._load_queue()
                rem = []
                for it in items:
                    if not self._dispatch_one(it):
                        rem.append(it)
                self._save_queue(rem)
                self.last_status = "Cola enviada ✓" if not rem else f"Pendientes: {len(rem)}"

        threading.Thread(target=_worker, daemon=True).start()

    def notificar_inicio(self, student_name: str, level_title: str, mode: str, attempt_num: int) -> None:
        if not bool(self.seguridad.cfg.get("notify_on_start", True)):
            return
        txt = (
            f"AVISO CANGURO 2026: {student_name} inició {level_title} "
            f"(Modo: {mode} · Intento #{attempt_num})"
        )
        self.enviar_async("START", txt, meta={"student": student_name, "level": level_title, "attempt": attempt_num})

    def notificar_abandono(self, entry: Dict[str, Any]) -> None:
        if not bool(self.seguridad.cfg.get("notify_on_abandon", True)):
            return
        txt = (
            f"ALERTA ABANDONO CANGURO 2026: {entry.get('profile_name', '?')} salió de "
            f"{entry.get('level_title', '?')} ({entry.get('mode', '?')}) sin terminar. "
            f"Avance: {entry.get('answered', 0)}/{entry.get('total', 0)} en {entry.get('elapsed_sec', 0)}s."
        )
        self.enviar_async("ABANDONED", txt, meta=entry)

    def notificar_fin(
        self,
        student_name: str,
        res: ResultadoExamen,
        tel: TelemetriaExamen,
        photo_path: Optional[str] = None,
        on_done: Optional[Callable[[bool, str], None]] = None,
    ) -> None:
        if not bool(self.seguridad.cfg.get("notify_on_finish", True)):
            return
        txt = self.build_whatsapp_text(student_name, res, tel)
        self.enviar_async(
            "FINISH",
            txt,
            photo_path=photo_path,
            meta={"attempt_id": tel.attempt_id, "seal": tel.seal_code, "honesty": tel.honesty_status},
            on_done=on_done,
        )
