# -*- coding: utf-8 -*-
"""
Modelos de dominio (POO) de 'Canguro Matemático 2026' para R36 Ultra.

Incluye la fórmula oficial de puntuación KSF (Canguro Matemático):
  - Puntos iniciales = número de preguntas (12, 24 o 30).
  - Respuesta correcta = +3, +4 o +5 puntos según bloque.
  - Respuesta en blanco = 0 puntos.
  - Respuesta incorrecta = -0.75, -1.00 o -1.25 puntos (-pts / 4).
  - Puntaje máximo = 5 * N (60 para 12 preguntas, 120 para 24, 150 para 30).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from config import MEDAL_SPECS


@dataclass(frozen=True)
class Pregunta:
    """Representa un reactivo oficial del Canguro Matemático 2026."""

    level_id: str
    num: int
    points: int
    answer: str
    image_rel: str
    width: int
    height: int
    preview: str = ""
    note: str = ""

    @property
    def uid(self) -> str:
        return f"{self.level_id}:q{self.num:02d}"


@dataclass
class NivelExamen:
    """Representa uno de los 10 niveles oficiales (Pre-Ecolier 1° a Junior 10°–11°)."""

    id: str
    category: str
    title: str
    subtitle: str
    grade_tag: str
    count: int
    duration_min: int
    accent: Tuple[int, int, int]
    questions: List[Pregunta] = field(default_factory=list)

    @property
    def max_score(self) -> float:
        return float(self.count + sum(q.points for q in self.questions))


@dataclass
class ResultadoExamen:
    """Resumen completo al finalizar un examen, práctica o reto relámpago."""

    level_id: str
    level_title: str
    mode: str  # "practica", "simulacro", "relampago"
    total: int
    correct: int
    wrong: int
    blank: int
    score: float
    max_score: float
    elapsed_sec: float
    best_streak: int
    medal_id: str
    medal_name: str
    medal_rgb: Tuple[int, int, int]
    medal_rim: Tuple[int, int, int]
    block_stats: Dict[int, Tuple[int, int]]  # pts -> (correct, total)
    questions: List[Pregunta] = field(default_factory=list)
    answers: Dict[int, str] = field(default_factory=dict)  # index -> letter
    telemetria: Optional[Any] = None

    @property
    def ratio(self) -> float:
        if self.max_score <= 0:
            return 0.0
        return max(0.0, min(1.0, self.score / self.max_score))


def calcular_medalla(ratio: float) -> Dict[str, object]:
    """Devuelve la especificación de medalla oficial según razón de puntaje [0..1]."""
    for spec in MEDAL_SPECS:
        if ratio >= float(spec["min_ratio"]):
            return spec
    return MEDAL_SPECS[-1]


class SesionExamen:
    """Estado activo de una sesión de examen (Práctica, Simulacro Oficial o Relámpago)."""

    def __init__(
        self,
        level_id: str,
        level_title: str,
        mode: str,
        questions: List[Pregunta],
        duration_min: int = 60,
        attempt_id: str = "",
        attempt_num: int = 1,
        prior_abandons: int = 0,
    ) -> None:
        self.level_id = level_id
        self.level_title = level_title
        self.mode = mode  # "practica" | "simulacro" | "relampago"
        self.questions = list(questions)
        self.duration_sec = float(duration_min * 60)
        self.elapsed_sec = 0.0
        self.index = 0
        self.answers: Dict[int, str] = {}          # idx -> 'A'..'E'
        self.eliminated: Dict[int, List[str]] = {} # idx -> letras tachadas por el alumno
        self.flagged: Dict[int, bool] = {}         # idx -> bandera de revisión
        self.checked: Dict[int, bool] = {}         # idx -> ya verificada en modo práctica/relámpago
        self.question_times: Dict[int, float] = {} # idx -> segundos invertidos en esa pregunta
        self.attempt_id = attempt_id
        self.attempt_num = attempt_num
        self.prior_abandons = prior_abandons
        self.streak = 0
        self.best_streak = 0
        self.finished = False

    @property
    def current(self) -> Pregunta:
        return self.questions[self.index]

    @property
    def remaining_sec(self) -> float:
        return max(0.0, self.duration_sec - self.elapsed_sec)

    def toggle_flag(self, idx: Optional[int] = None) -> bool:
        i = self.index if idx is None else idx
        val = not self.flagged.get(i, False)
        self.flagged[i] = val
        return val

    def toggle_eliminate(self, letter: str, idx: Optional[int] = None) -> bool:
        i = self.index if idx is None else idx
        lst = self.eliminated.setdefault(i, [])
        if letter in lst:
            lst.remove(letter)
            return False
        lst.append(letter)
        return True

    def is_eliminated(self, letter: str, idx: Optional[int] = None) -> bool:
        i = self.index if idx is None else idx
        return letter in self.eliminated.get(i, [])

    def submit_answer(self, letter: str) -> Optional[bool]:
        """Registra respuesta. En práctica/relámpago devuelve True/False inmediato; en simulacro None."""
        idx = self.index
        if self.mode in ("practica", "relampago") and self.checked.get(idx, False):
            return self.answers.get(idx) == self.questions[idx].answer

        self.answers[idx] = letter
        if self.mode in ("practica", "relampago"):
            self.checked[idx] = True
            is_ok = letter == self.questions[idx].answer
            if is_ok:
                self.streak += 1
                self.best_streak = max(self.best_streak, self.streak)
            else:
                self.streak = 0
            return is_ok
        return None

    def clear_answer(self, idx: Optional[int] = None) -> bool:
        """Deja en blanco (útil en Simulacro Oficial para evitar penalización -pts/4)."""
        i = self.index if idx is None else idx
        if self.mode == "simulacro" and i in self.answers:
            del self.answers[i]
            return True
        return False

    def compute_result(self) -> ResultadoExamen:
        """Calcula puntaje oficial KSF, estadísticas por bloque y medalla."""
        n = len(self.questions)
        correct = 0
        wrong = 0
        blank = 0
        block_correct = {3: 0, 4: 0, 5: 0}
        block_total = {3: 0, 4: 0, 5: 0}

        if self.mode == "simulacro":
            score = float(n)
            max_score = float(n + sum(q.points for q in self.questions))
        else:
            score = 0.0
            max_score = float(sum(q.points for q in self.questions))

        run_streak = 0
        calc_best = self.best_streak
        for i, q in enumerate(self.questions):
            pts = q.points if q.points in (3, 4, 5) else 3
            block_total[pts] = block_total.get(pts, 0) + 1
            chosen = self.answers.get(i)
            if not chosen:
                blank += 1
                run_streak = 0
            elif chosen == q.answer:
                correct += 1
                block_correct[pts] = block_correct.get(pts, 0) + 1
                score += float(pts)
                run_streak += 1
                calc_best = max(calc_best, run_streak)
            else:
                wrong += 1
                run_streak = 0
                if self.mode == "simulacro":
                    score -= float(pts) * 0.25

        score = max(0.0, round(score, 2))
        ratio = (score / max_score) if max_score > 0 else 0.0
        # En simulacro se parte con base N (20% del máximo), ajustamos medalla por % real sobre máximo
        medal = calcular_medalla(ratio)

        return ResultadoExamen(
            level_id=self.level_id,
            level_title=self.level_title,
            mode=self.mode,
            total=n,
            correct=correct,
            wrong=wrong,
            blank=blank,
            score=score,
            max_score=max_score,
            elapsed_sec=self.elapsed_sec,
            best_streak=calc_best,
            medal_id=str(medal["id"]),
            medal_name=str(medal["name"]),
            medal_rgb=tuple(medal["rgb"]),  # type: ignore[arg-type]
            medal_rim=tuple(medal["rim"]),  # type: ignore[arg-type]
            block_stats={p: (block_correct[p], block_total[p]) for p in (3, 4, 5)},
            questions=list(self.questions),
            answers=dict(self.answers),
        )
