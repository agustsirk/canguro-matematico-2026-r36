# -*- coding: utf-8 -*-
"""Clase base abstracta para todas las pantallas de Canguro Matemático 2026."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Tuple
import pygame

from game.input_mgr import InputFrame


class PantallaBase(ABC):
    """Contrato común (Polimorfismo) para cada vista del cuaderno."""

    screen_id: str = "base"
    titulo: str = "Cuaderno"
    categoria: str = "NIVELES"
    es_portada: bool = False
    con_cuadricula: bool = True

    def __init__(self, app) -> None:
        self.app = app
        self.tiempo: float = 0.0

    def on_enter(self) -> None:
        return

    def on_leave(self) -> None:
        return

    def header_meta(self) -> Tuple[str, str]:
        prof = self.app.progreso.perfil_activo
        solved = len(prof.get("solved_uids", []))
        stars = int(prof.get("stars", 0))
        return (f"{prof['name']} · {solved}/264", f"★{stars} · L2:{self.app.transiciones.modo.upper()}")

    def footer_hints(self) -> str:
        return "D-Pad: Mover · A: Elegir · B: Volver · R2: Tema · START: Menú"

    def update(self, dt: float) -> None:
        self.tiempo += dt

    @abstractmethod
    def handle_input(self, frame: InputFrame) -> None:
        """Procesa las entradas de un fotograma."""

    @abstractmethod
    def draw(self, surf: pygame.Surface, theme: Dict[str, object]) -> None:
        """Renderiza la pantalla sobre el lienzo 720x720."""
