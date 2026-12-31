# -*- coding: utf-8 -*-
"""
Sistema Antifraude, Candado Papá (PIN de botones), Telemetría de Honestidad,
Bitácora Encadenada (SHA-256 + HMAC) y Banco de Canguro-Coins ($CANG).

Protecciones incluidas:
  - Modo Examen Blindado: bloquea Aventura Práctica y Revisión de claves sin PIN de Papá,
    y baraja el orden de preguntas dentro de cada bloque (3/4/5 pts) para evitar memorización.
  - Telemetría por reactivo: mide segundos exactos en cada pregunta y detecta respuestas
    demasiado rápidas (< 5 s = posible adivinanza al azar).
  - Registro inmutable de intentos y abandonos (`audit_log.jsonl`): registra `START` ANTES
    de comenzar; si el niño cierra la app o apaga la consola a medias, el siguiente inicio
    registra automáticamente `ABANDONED`.
  - Sello criptográfico corto (`K26-XXXX-XXXX`) verificable en WhatsApp y Diplomas.
  - Banco de recompensas `$CANG` (solo libera monedas en exámenes honestos; Papá puede canjear).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import hmac
import json
import os
import secrets
from typing import Any, Dict, List, Optional, Tuple


# Secuencia por defecto del PIN de Papá con botones físicos R36 Ultra
DEFAULT_PAPA_PIN: List[str] = ["UP", "UP", "DOWN", "DOWN", "L1", "R1"]

PIN_LABELS: Dict[str, str] = {
    "UP": "↑",
    "DOWN": "↓",
    "LEFT": "←",
    "RIGHT": "→",
    "L1": "L1",
    "R1": "R1",
    "A": "A",
    "B": "B",
    "X": "X",
    "Y": "Y",
}

REWARD_CATALOG: List[Dict[str, Any]] = [
    {"id": "helado", "name": "Helado / Postre", "cost": 15},
    {"id": "juego_30", "name": "30 min extra de consola", "cost": 20},
    {"id": "pelicula", "name": "Elegir película familiar", "cost": 25},
    {"id": "premio_pro", "name": "Premio Especial de Papá", "cost": 50},
]


@dataclass
class TelemetriaExamen:
    """Resumen de honestidad, velocidad y código antifraude de un intento."""

    attempt_id: str
    attempt_num: int
    prior_abandons: int
    avg_sec_per_answered: float
    fast_answers: int
    total_answered: int
    honesty_score: int          # 0..100
    honesty_status: str         # "HONEST" | "FAST_GUESS" | "PARTIAL"
    honesty_label: str
    seal_code: str              # ej. K26-8F4A-91C2
    cang_earned: int            # Canguro-Coins ganadas
    blindado: bool
    solana_tx: str = ""
    solana_url: str = ""


class GestorSeguridad:
    """Administra configuración de Papá, PIN, cadena de auditoría HMAC y Canguro-Coins."""

    FAST_THRESHOLD_SEC = 5.0

    def __init__(self, base_dir: str) -> None:
        self.base_dir = base_dir
        self.cfg_path = os.path.join(base_dir, "papa_config.json")
        self.audit_path = os.path.join(base_dir, "audit_log.jsonl")
        self.active_run_path = os.path.join(base_dir, ".active_attempt.json")
        self.cfg: Dict[str, Any] = self._default_config()
        self.audit_entries: List[Dict[str, Any]] = []
        self.audit_intact: bool = True
        self.cargar_config()
        self.cargar_auditoria()

    def _default_config(self) -> Dict[str, Any]:
        return {
            "papa_pin": list(DEFAULT_PAPA_PIN),
            "secret_salt": secrets.token_hex(16),
            "modo_blindado": False,
            "barajar_preguntas": True,
            "whatsapp_phone": "",           # ej. 5215512345678 (para QR wa.me y CallMeBot)
            "callmebot_apikey": "",         # opcional: envío automático silencioso a WhatsApp
            "telegram_bot_token": "",       # opcional: bot oficial Telegram (texto + foto diploma)
            "telegram_chat_id": "",
            "webhook_url": "",              # opcional: webhook personalizado (n8n/Discord/etc.)
            "notify_on_start": True,
            "notify_on_abandon": True,
            "notify_on_finish": True,
            "solana_enabled": False,
            "solana_cluster": "devnet",     # "devnet" (gratis) o "mainnet-beta"
            "solana_rpc_url": "",           # vacío = RPC oficial del cluster
            "cang_balances": {"iker": 0, "itzel": 0, "papa": 0, "libre": 0},
            "redemptions": [],
        }

    def cargar_config(self) -> None:
        if not os.path.exists(self.cfg_path):
            self.guardar_config()
            return
        try:
            with open(self.cfg_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            merged = self._default_config()
            if isinstance(data, dict):
                merged.update(data)
            if not isinstance(merged.get("papa_pin"), list) or len(merged["papa_pin"]) < 3:
                merged["papa_pin"] = list(DEFAULT_PAPA_PIN)
            if not merged.get("secret_salt"):
                merged["secret_salt"] = secrets.token_hex(16)
            if not isinstance(merged.get("cang_balances"), dict):
                merged["cang_balances"] = {"iker": 0, "itzel": 0, "papa": 0, "libre": 0}
            self.cfg = merged
        except Exception:
            self.cfg = self._default_config()

    def guardar_config(self) -> None:
        tmp = self.cfg_path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(self.cfg, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, self.cfg_path)
        except Exception:
            pass

    @property
    def modo_blindado(self) -> bool:
        return bool(self.cfg.get("modo_blindado", False))

    @property
    def barajar_preguntas(self) -> bool:
        return bool(self.cfg.get("barajar_preguntas", True))

    def pin_display(self) -> str:
        return " ".join(PIN_LABELS.get(k, k) for k in self.cfg.get("papa_pin", DEFAULT_PAPA_PIN))

    def verificar_pin(self, secuencia: List[str]) -> bool:
        target = list(self.cfg.get("papa_pin", DEFAULT_PAPA_PIN))
        return secuencia == target

    def _hmac_hex(self, payload: str) -> str:
        key = str(self.cfg.get("secret_salt", "canguro2026")).encode("utf-8")
        return hmac.new(key, payload.encode("utf-8"), hashlib.sha256).hexdigest()

    def generar_sello_corto(self, payload: str) -> str:
        """Genera un sello antifraude legible tipo `K26-8F4A-91C2`."""
        digest = self._hmac_hex(payload).upper()
        return f"K26-{digest[:4]}-{digest[4:8]}"

    def cargar_auditoria(self) -> None:
        self.audit_entries = []
        self.audit_intact = True
        if not os.path.exists(self.audit_path):
            return
        prev_hash = "GENESIS"
        try:
            with open(self.audit_path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    entry = json.loads(line)
                    saved_hmac = entry.get("hmac", "")
                    body = {k: v for k, v in entry.items() if k != "hmac"}
                    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False)
                    expected = self._hmac_hex(canonical)
                    if body.get("prev_hash") != prev_hash or not hmac.compare_digest(saved_hmac, expected):
                        self.audit_intact = False
                    prev_hash = saved_hmac or prev_hash
                    self.audit_entries.append(entry)
        except Exception:
            self.audit_intact = False

    def _append_audit(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        prev_hash = self.audit_entries[-1]["hmac"] if self.audit_entries else "GENESIS"
        body: Dict[str, Any] = {
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "event": event_type,
            "prev_hash": prev_hash,
            **data,
        }
        canonical = json.dumps(body, sort_keys=True, ensure_ascii=False)
        sig = self._hmac_hex(canonical)
        entry = {**body, "hmac": sig}
        self.audit_entries.append(entry)
        try:
            with open(self.audit_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception:
            pass
        return entry

    def contar_intentos(self, profile_id: str, level_id: str) -> Tuple[int, int]:
        """Devuelve (total_inicios, total_abandonos) para un perfil y nivel."""
        starts = 0
        abandons = 0
        for e in self.audit_entries:
            if e.get("profile_id") == profile_id and e.get("level_id") == level_id:
                if e.get("event") == "START":
                    starts += 1
                elif e.get("event") == "ABANDONED":
                    abandons += 1
        return starts, abandons

    def detectar_abandono_pendiente(self) -> Optional[Dict[str, Any]]:
        """Si la sesión anterior se cerró bruscamente sin terminar, la registra como ABANDONED."""
        if not os.path.exists(self.active_run_path):
            return None
        try:
            with open(self.active_run_path, "r", encoding="utf-8") as fh:
                run = json.load(fh)
            os.remove(self.active_run_path)
            return self._append_audit(
                "ABANDONED",
                {
                    "attempt_id": run.get("attempt_id", "?"),
                    "profile_id": run.get("profile_id", "?"),
                    "profile_name": run.get("profile_name", "?"),
                    "level_id": run.get("level_id", "?"),
                    "level_title": run.get("level_title", "?"),
                    "mode": run.get("mode", "?"),
                    "answered": int(run.get("answered", 0)),
                    "total": int(run.get("total", 0)),
                    "elapsed_sec": round(float(run.get("elapsed_sec", 0.0)), 1),
                    "reason": "cierre_abrupto",
                },
            )
        except Exception:
            return None

    def registrar_inicio(
        self,
        profile_id: str,
        profile_name: str,
        level_id: str,
        level_title: str,
        mode: str,
        total: int,
    ) -> Tuple[str, int, int]:
        """Registra el inicio del intento en disco antes de mostrar la primera pregunta."""
        starts, abandons = self.contar_intentos(profile_id, level_id)
        attempt_num = starts + 1
        attempt_id = f"{profile_id[:3].upper()}-{datetime.now().strftime('%m%d%H%M%S')}-{attempt_num}"
        self._append_audit(
            "START",
            {
                "attempt_id": attempt_id,
                "profile_id": profile_id,
                "profile_name": profile_name,
                "level_id": level_id,
                "level_title": level_title,
                "mode": mode,
                "attempt_num": attempt_num,
                "total": total,
                "blindado": self.modo_blindado,
            },
        )
        self.actualizar_intento_activo(
            {
                "attempt_id": attempt_id,
                "profile_id": profile_id,
                "profile_name": profile_name,
                "level_id": level_id,
                "level_title": level_title,
                "mode": mode,
                "answered": 0,
                "total": total,
                "elapsed_sec": 0.0,
            }
        )
        return attempt_id, attempt_num, abandons

    def actualizar_intento_activo(self, blob: Dict[str, Any]) -> None:
        try:
            tmp = self.active_run_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(blob, fh, ensure_ascii=False)
            os.replace(tmp, self.active_run_path)
        except Exception:
            pass

    def registrar_abandono_voluntario(
        self,
        attempt_id: str,
        profile_id: str,
        profile_name: str,
        level_id: str,
        level_title: str,
        mode: str,
        answered: int,
        total: int,
        elapsed_sec: float,
    ) -> Dict[str, Any]:
        if os.path.exists(self.active_run_path):
            try:
                os.remove(self.active_run_path)
            except Exception:
                pass
        return self._append_audit(
            "ABANDONED",
            {
                "attempt_id": attempt_id,
                "profile_id": profile_id,
                "profile_name": profile_name,
                "level_id": level_id,
                "level_title": level_title,
                "mode": mode,
                "answered": answered,
                "total": total,
                "elapsed_sec": round(elapsed_sec, 1),
                "reason": "salida_antes_de_terminar",
            },
        )

    def evaluar_y_registrar_fin(
        self,
        attempt_id: str,
        attempt_num: int,
        prior_abandons: int,
        profile_id: str,
        profile_name: str,
        res,
        question_times: Dict[int, float],
    ) -> TelemetriaExamen:
        """Evalúa velocidad/honestidad, otorga $CANG si es honesto y firma en la bitácora."""
        if os.path.exists(self.active_run_path):
            try:
                os.remove(self.active_run_path)
            except Exception:
                pass

        answered_idxs = list(res.answers.keys())
        total_ans = len(answered_idxs)
        times = [float(question_times.get(i, 0.0)) for i in answered_idxs]
        fast_count = sum(1 for t in times if t < self.FAST_THRESHOLD_SEC)
        avg_sec = (sum(times) / total_ans) if total_ans > 0 else 0.0

        # Puntaje de honestidad (0..100)
        honesty = 100
        if total_ans == 0:
            honesty = 50
            status = "PARTIAL"
            label = "Sin respuestas"
        else:
            fast_ratio = fast_count / total_ans
            if fast_count >= 3 and fast_ratio >= 0.40:
                honesty = max(15, int(100 - fast_ratio * 85))
                status = "FAST_GUESS"
                label = f"Alerta velocidad ({fast_count} en <5s)"
            elif fast_count >= 2 and avg_sec < 6.5:
                honesty = 62
                status = "FAST_GUESS"
                label = f"Muy rápido (prom {avg_sec:.1f}s)"
            else:
                honesty = max(80, 100 - fast_count * 4)
                status = "HONEST"
                label = "Verificado Honesto ✓"

        seal_payload = (
            f"{attempt_id}|{profile_id}|{res.level_id}|{res.mode}|"
            f"{res.score:.2f}/{res.max_score:.0f}|{res.correct}/{res.total}|"
            f"{int(res.elapsed_sec)}s|{fast_count}|{status}"
        )
        seal_code = self.generar_sello_corto(seal_payload)

        # Cálculo de Canguro-Coins ($CANG): solo si fue HONESTO y contestó al menos 40%
        cang = 0
        if status == "HONEST" and total_ans >= max(2, int(res.total * 0.4)):
            base_map = {
                "gran_canguro": 30,
                "oro": 20,
                "plata": 10,
                "bronce": 5,
                "participacion": 2,
            }
            cang = base_map.get(res.medal_id, 2)
            if self.modo_blindado:
                cang = int(round(cang * 1.5))
            if res.mode == "relampago":
                cang = max(1, cang // 3)
            self.agregar_cang(profile_id, cang)

        self._append_audit(
            "FINISH",
            {
                "attempt_id": attempt_id,
                "attempt_num": attempt_num,
                "prior_abandons": prior_abandons,
                "profile_id": profile_id,
                "profile_name": profile_name,
                "level_id": res.level_id,
                "level_title": res.level_title,
                "mode": res.mode,
                "score": res.score,
                "max_score": res.max_score,
                "correct": res.correct,
                "wrong": res.wrong,
                "blank": res.blank,
                "medal": res.medal_name,
                "elapsed_sec": round(res.elapsed_sec, 1),
                "avg_sec": round(avg_sec, 1),
                "fast_answers": fast_count,
                "honesty_score": honesty,
                "honesty_status": status,
                "seal_code": seal_code,
                "cang_earned": cang,
                "blindado": self.modo_blindado,
                "solana_tx": "",
            },
        )

        return TelemetriaExamen(
            attempt_id=attempt_id,
            attempt_num=attempt_num,
            prior_abandons=prior_abandons,
            avg_sec_per_answered=round(avg_sec, 1),
            fast_answers=fast_count,
            total_answered=total_ans,
            honesty_score=honesty,
            honesty_status=status,
            honesty_label=label,
            seal_code=seal_code,
            cang_earned=cang,
            blindado=self.modo_blindado,
        )

    def actualizar_solana_en_auditoria(self, attempt_id: str, tx_sig: str) -> None:
        """Agrega un registro de confirmación Solana enlazado al intento."""
        self._append_audit(
            "SOLANA_MEMO",
            {
                "attempt_id": attempt_id,
                "tx_sig": tx_sig,
                "cluster": str(self.cfg.get("solana_cluster", "devnet")),
            },
        )

    def saldo_cang(self, profile_id: str) -> int:
        bals = self.cfg.setdefault("cang_balances", {})
        return int(bals.get(profile_id, 0))

    def agregar_cang(self, profile_id: str, amount: int) -> int:
        bals = self.cfg.setdefault("cang_balances", {})
        bals[profile_id] = max(0, int(bals.get(profile_id, 0)) + int(amount))
        self.guardar_config()
        return bals[profile_id]

    def canjear_premio(self, profile_id: str, profile_name: str, reward_id: str) -> Tuple[bool, str]:
        item = next((r for r in REWARD_CATALOG if r["id"] == reward_id), None)
        if item is None:
            return False, "Premio no encontrado"
        cost = int(item["cost"])
        bal = self.saldo_cang(profile_id)
        if bal < cost:
            return False, f"Faltan {cost - bal} $CANG"
        self.agregar_cang(profile_id, -cost)
        self.cfg.setdefault("redemptions", []).append(
            {
                "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "profile_id": profile_id,
                "profile_name": profile_name,
                "reward": item["name"],
                "cost": cost,
            }
        )
        self.guardar_config()
        self._append_audit(
            "REDEEM",
            {
                "profile_id": profile_id,
                "profile_name": profile_name,
                "reward": item["name"],
                "cost": cost,
            },
        )
        return True, f"¡Canjeado: {item['name']} (-{cost} $CANG)!"
