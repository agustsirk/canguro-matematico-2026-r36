# -*- coding: utf-8 -*-
"""
Banco de preguntas oficial de Canguro Matemático 2026 con caché LRU de imágenes.

Carga `assets/bank_2026.json` (10 niveles, 264 reactivos) y mantiene en RAM como máximo
18 superficies Pygame a la vez para volar fluido en la R36 Ultra (RK3326, 1 GB RAM).
"""

from __future__ import annotations

from collections import OrderedDict
import json
import os
import random
from typing import Dict, List, Optional
import pygame

from game.models import NivelExamen, Pregunta


class BancoPreguntas:
    """Administra los 10 exámenes oficiales y la carga perezosa de sus láminas PNG."""

    MAX_CACHE = 18

    def __init__(self, base_dir: str) -> None:
        self.base_dir = base_dir
        self.assets_dir = os.path.join(base_dir, "assets")
        self.levels: List[NivelExamen] = []
        self._by_id: Dict[str, NivelExamen] = {}
        self._img_cache: "OrderedDict[str, pygame.Surface]" = OrderedDict()
        self._load_bank()

    def _load_bank(self) -> None:
        json_path = os.path.join(self.assets_dir, "bank_2026.json")
        with open(json_path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)

        self.levels.clear()
        self._by_id.clear()
        for lv in raw.get("levels", []):
            qs: List[Pregunta] = []
            for q in lv.get("questions", []):
                qs.append(
                    Pregunta(
                        level_id=str(lv["id"]),
                        num=int(q["num"]),
                        points=int(q["points"]),
                        answer=str(q["answer"]),
                        image_rel=str(q["image"]),
                        width=int(q.get("width", 800)),
                        height=int(q.get("height", 400)),
                        preview=str(q.get("preview", "")),
                        note=str(q.get("note", "")),
                    )
                )
            acc = lv.get("accent", [34, 120, 238])
            nivel = NivelExamen(
                id=str(lv["id"]),
                category=str(lv["category"]),
                title=str(lv["title"]),
                subtitle=str(lv["subtitle"]),
                grade_tag=str(lv["grade_tag"]),
                count=len(qs),
                duration_min=int(lv.get("duration_min", 60)),
                accent=(int(acc[0]), int(acc[1]), int(acc[2])),
                questions=qs,
            )
            self.levels.append(nivel)
            self._by_id[nivel.id] = nivel

    @property
    def total_questions(self) -> int:
        return sum(lv.count for lv in self.levels)

    def get_level(self, level_id: str) -> NivelExamen:
        if level_id in self._by_id:
            return self._by_id[level_id]
        return self.levels[0]

    def level_index(self, level_id: str) -> int:
        for i, lv in enumerate(self.levels):
            if lv.id == level_id:
                return i
        return 0

    def get_question_surface(self, pregunta: Pregunta) -> pygame.Surface:
        """Devuelve la superficie Pygame del reactivo con caché LRU."""
        key = pregunta.image_rel
        if key in self._img_cache:
            self._img_cache.move_to_end(key)
            return self._img_cache[key]

        abs_path = os.path.join(self.assets_dir, pregunta.image_rel)
        try:
            loaded = pygame.image.load(abs_path)
            surf = pygame.Surface(loaded.get_size(), depth=24)
            surf.fill((255, 255, 255))
            surf.blit(loaded, (0, 0))
            if pygame.display.get_surface() is not None:
                surf = surf.convert()
        except Exception:
            surf = pygame.Surface((620, 260), depth=24)
            surf.fill((255, 255, 255))

        self._img_cache[key] = surf
        while len(self._img_cache) > self.MAX_CACHE:
            self._img_cache.popitem(last=False)
        return surf

    def build_lightning_pack(self, level_id: str, count: int = 5, seed: Optional[int] = None) -> List[Pregunta]:
        """Arma un Reto Relámpago balanceado (2 de 3 pts, 2 de 4 pts, 1 de 5 pts)."""
        lv = self.get_level(level_id)
        rng = random.Random(seed)
        by_pts = {3: [], 4: [], 5: []}
        for q in lv.questions:
            by_pts.setdefault(q.points, []).append(q)

        picked: List[Pregunta] = []
        plan = [(3, 2), (4, 2), (5, 1)] if count == 5 else [(3, count // 3), (4, count // 3), (5, count - 2 * (count // 3))]
        for pts, take in plan:
            pool = list(by_pts.get(pts, []))
            rng.shuffle(pool)
            picked.extend(pool[:take])

        if len(picked) < count:
            rest = [q for q in lv.questions if q not in picked]
            rng.shuffle(rest)
            picked.extend(rest[: count - len(picked)])

        picked.sort(key=lambda q: (q.points, q.num))
        return picked[:count]
