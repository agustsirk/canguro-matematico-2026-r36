# -*- coding: utf-8 -*-
"""
Persistencia multi-perfil en JSON (`save_canguro2026.json`).

Guarda el progreso individual de cada miembro de la familia (Iker, Itzel, Papá/Pro,
Invitado): preguntas resueltas correctamente (hasta 264), mejor puntaje por nivel,
medallas ganadas, mejor racha, logros desbloqueados y preferencias globales.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Set

from config import DEFAULT_PROFILES
from game.models import ResultadoExamen


MEDAL_RANK = {
    "": 0,
    "participacion": 1,
    "bronce": 2,
    "plata": 3,
    "oro": 4,
    "gran_canguro": 5,
}

ACHIEVEMENTS_CATALOG: List[Dict[str, str]] = [
    {"id": "primer_salto", "title": "Primer Salto", "desc": "Completa tu primer examen o reto"},
    {"id": "racha_5", "title": "Racha Canguro ×5", "desc": "Logra 5 aciertos seguidos"},
    {"id": "racha_10", "title": "Imparable ×10", "desc": "Logra 10 aciertos seguidos"},
    {"id": "bronce_club", "title": "Podio de Bronce", "desc": "Gana una medalla de Bronce o superior"},
    {"id": "oro_club", "title": "Medalla de Oro", "desc": "Gana Oro o Gran Canguro en un nivel"},
    {"id": "explorador_3", "title": "Explorador 3 Niveles", "desc": "Practica en 3 niveles distintos"},
    {"id": "maestro_50", "title": "Coleccionista 50", "desc": "Resuelve 50 problemas diferentes"},
    {"id": "leyenda_100", "title": "Leyenda Canguro", "desc": "Resuelve 100 problemas diferentes"},
]


class GestorProgreso:
    """Administra guardado atómico JSON y métricas por perfil."""

    def __init__(self, save_path: str) -> None:
        self.save_path = save_path
        self.active_profile_id: str = DEFAULT_PROFILES[0]["id"]
        self.tema_idx: int = 0
        self.modo_transicion: str = "hoja"
        self.sonido_activo: bool = True
        self.profiles_data: Dict[str, Dict[str, Any]] = {}
        self._ensure_defaults()
        self.cargar()

    def _default_profile_blob(self, pid: str) -> Dict[str, Any]:
        meta = next((p for p in DEFAULT_PROFILES if p["id"] == pid), DEFAULT_PROFILES[0])
        return {
            "id": meta["id"],
            "name": meta["name"],
            "full_name": meta["full_name"],
            "grade": meta["grade"],
            "last_level": meta["default_level"],
            "solved_uids": [],
            "level_records": {},  # level_id -> {best_score, max_score, best_medal, exams_done, best_correct}
            "best_streak": 0,
            "exams_completed": 0,
            "stars": 0,
            "achievements": [],
        }

    def _ensure_defaults(self) -> None:
        for p in DEFAULT_PROFILES:
            pid = p["id"]
            if pid not in self.profiles_data:
                self.profiles_data[pid] = self._default_profile_blob(pid)

    @property
    def perfil_activo(self) -> Dict[str, Any]:
        if self.active_profile_id not in self.profiles_data:
            self.active_profile_id = DEFAULT_PROFILES[0]["id"]
            self._ensure_defaults()
        return self.profiles_data[self.active_profile_id]

    def cambiar_perfil(self, delta: int = 1) -> Dict[str, Any]:
        ids = [p["id"] for p in DEFAULT_PROFILES]
        cur = ids.index(self.active_profile_id) if self.active_profile_id in ids else 0
        self.active_profile_id = ids[(cur + delta) % len(ids)]
        self.guardar()
        return self.perfil_activo

    def cargar(self) -> None:
        if not os.path.exists(self.save_path):
            return
        try:
            with open(self.save_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self.active_profile_id = str(data.get("active_profile_id", DEFAULT_PROFILES[0]["id"]))
            self.tema_idx = int(data.get("tema_idx", 0))
            self.modo_transicion = str(data.get("modo_transicion", "hoja"))
            self.sonido_activo = bool(data.get("sonido_activo", True))
            raw_p = data.get("profiles", {})
            if isinstance(raw_p, dict):
                for pid, blob in raw_p.items():
                    base = self._default_profile_blob(pid)
                    if isinstance(blob, dict):
                        base.update(blob)
                    self.profiles_data[pid] = base
            self._ensure_defaults()
        except Exception:
            self._ensure_defaults()

    def guardar(self) -> None:
        payload = {
            "version": 1,
            "active_profile_id": self.active_profile_id,
            "tema_idx": self.tema_idx,
            "modo_transicion": self.modo_transicion,
            "sonido_activo": self.sonido_activo,
            "profiles": self.profiles_data,
        }
        tmp = self.save_path + ".tmp"
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.save_path)), exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, self.save_path)
        except Exception:
            pass

    def solved_set(self) -> Set[str]:
        return set(self.perfil_activo.get("solved_uids", []))

    def level_solved_count(self, level_id: str) -> int:
        prefix = f"{level_id}:"
        return sum(1 for uid in self.solved_set() if uid.startswith(prefix))

    def get_level_record(self, level_id: str) -> Dict[str, Any]:
        recs = self.perfil_activo.setdefault("level_records", {})
        return dict(recs.get(level_id, {}))

    def registrar_acierto_individual(self, uid: str, streak: int) -> None:
        prof = self.perfil_activo
        solved = set(prof.get("solved_uids", []))
        if uid not in solved:
            solved.add(uid)
            prof["solved_uids"] = sorted(solved)
            prof["stars"] = int(prof.get("stars", 0)) + 1
        if streak > int(prof.get("best_streak", 0)):
            prof["best_streak"] = streak
        self._recalcular_logros()
        self.guardar()

    def registrar_resultado(self, res: ResultadoExamen) -> List[str]:
        """Guarda el resultado de un examen completo y devuelve nuevos logros desbloqueados."""
        prof = self.perfil_activo
        prof["last_level"] = res.level_id
        prof["exams_completed"] = int(prof.get("exams_completed", 0)) + 1
        prof["best_streak"] = max(int(prof.get("best_streak", 0)), res.best_streak)

        solved = set(prof.get("solved_uids", []))
        new_solved = 0
        for idx, q in enumerate(res.questions):
            if res.answers.get(idx) == q.answer:
                if q.uid not in solved:
                    solved.add(q.uid)
                    new_solved += 1
        prof["solved_uids"] = sorted(solved)

        bonus_stars = new_solved + (3 if MEDAL_RANK.get(res.medal_id, 0) >= 4 else (2 if MEDAL_RANK.get(res.medal_id, 0) >= 2 else 1))
        prof["stars"] = int(prof.get("stars", 0)) + bonus_stars

        recs = prof.setdefault("level_records", {})
        rec = recs.get(res.level_id, {})
        prev_best = float(rec.get("best_score", 0.0))
        prev_medal = str(rec.get("best_medal", ""))
        prev_correct = int(rec.get("best_correct", 0))

        # Para puntaje oficial, preferimos guardar el mayor porcentaje / puntaje
        if res.mode == "simulacro" or res.score >= prev_best:
            rec["best_score"] = max(prev_best, res.score)
            rec["max_score"] = max(float(rec.get("max_score", 0.0)), res.max_score)
        if MEDAL_RANK.get(res.medal_id, 0) >= MEDAL_RANK.get(prev_medal, 0):
            rec["best_medal"] = res.medal_id
            rec["best_medal_name"] = res.medal_name
        rec["best_correct"] = max(prev_correct, res.correct)
        rec["exams_done"] = int(rec.get("exams_done", 0)) + 1
        recs[res.level_id] = rec

        new_ach = self._recalcular_logros()
        self.guardar()
        return new_ach

    def _recalcular_logros(self) -> List[str]:
        prof = self.perfil_activo
        existing = set(prof.get("achievements", []))
        unlocked: List[str] = []

        def grant(aid: str) -> None:
            if aid not in existing:
                existing.add(aid)
                unlocked.append(aid)

        if int(prof.get("exams_completed", 0)) >= 1:
            grant("primer_salto")
        if int(prof.get("best_streak", 0)) >= 5:
            grant("racha_5")
        if int(prof.get("best_streak", 0)) >= 10:
            grant("racha_10")

        recs = prof.get("level_records", {})
        levels_touched = {uid.split(":")[0] for uid in prof.get("solved_uids", []) if ":" in uid}
        levels_touched.update(recs.keys())
        if len(levels_touched) >= 3:
            grant("explorador_3")

        max_medal = max((MEDAL_RANK.get(str(r.get("best_medal", "")), 0) for r in recs.values()), default=0)
        if max_medal >= 2:
            grant("bronce_club")
        if max_medal >= 4:
            grant("oro_club")

        nsolved = len(prof.get("solved_uids", []))
        if nsolved >= 50:
            grant("maestro_50")
        if nsolved >= 100:
            grant("leyenda_100")

        prof["achievements"] = sorted(existing)
        return unlocked
