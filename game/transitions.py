# -*- coding: utf-8 -*-
"""
Transiciones de hoja usando el Patrón Strategy (Estrategia):
  - `TransicionHoja`: doblez realista de cuaderno de espiral.
  - `TransicionPortal`: portal matemático con anillos y estrellas.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import math
from typing import Dict, Optional
import pygame

from config import SCREEN_H, SCREEN_W


class TransicionBase(ABC):
    """Clase abstracta base para transiciones entre pantallas del cuaderno."""

    nombre_corto: str = "Base"
    sonido_id: str = "page_flip"

    def __init__(self, duracion: float = 0.36) -> None:
        self.duracion = max(0.15, duracion)
        self.elapsed = 0.0
        self.activa = False
        self.direccion = 1
        self.surf_origen: Optional[pygame.Surface] = None
        self.surf_destino: Optional[pygame.Surface] = None

    def iniciar(
        self,
        surf_origen: pygame.Surface,
        surf_destino: pygame.Surface,
        direccion: int = 1,
    ) -> None:
        self.surf_origen = surf_origen.copy()
        self.surf_destino = surf_destino.copy()
        self.direccion = 1 if direccion >= 0 else -1
        self.elapsed = 0.0
        self.activa = True

    @property
    def progreso(self) -> float:
        return min(1.0, self.elapsed / self.duracion)

    def update(self, dt: float) -> bool:
        if not self.activa:
            return True
        self.elapsed += dt
        if self.elapsed >= self.duracion:
            self.activa = False
            return True
        return False

    @abstractmethod
    def draw(self, screen: pygame.Surface, theme: Dict[str, object]) -> None:
        """Dibuja el fotograma interpolado."""


class TransicionHoja(TransicionBase):
    """Simula pasar una hoja real del cuaderno de espiral."""

    nombre_corto = "HOJA"
    sonido_id = "page_flip"

    def __init__(self) -> None:
        super().__init__(duracion=0.34)

    def draw(self, screen: pygame.Surface, theme: Dict[str, object]) -> None:
        if self.surf_origen is None or self.surf_destino is None:
            return
        t = self.progreso
        eased = t * t * (3.0 - 2.0 * t)

        if self.direccion > 0:
            screen.blit(self.surf_destino, (0, 0))
            curl_x = int(SCREEN_W * (1.0 - eased))
            if curl_x > 42:
                clip = pygame.Rect(0, 0, curl_x, SCREEN_H)
                screen.blit(self.surf_origen, (0, 0), area=clip)
                shadow_w = max(10, int(42 * math.sin(math.pi * eased)))
                shadow = pygame.Surface((shadow_w, SCREEN_H), pygame.SRCALPHA)
                for sx in range(shadow_w):
                    alpha = int(100 * (1.0 - sx / max(1, shadow_w)))
                    pygame.draw.line(shadow, (18, 28, 52, alpha), (sx, 0), (sx, SCREEN_H))
                screen.blit(shadow, (curl_x, 0))

                flap_w = max(8, int(62 * math.sin(math.pi * eased)))
                flap_x = max(38, curl_x - flap_w)
                flap_rect = pygame.Rect(flap_x, 0, curl_x - flap_x, SCREEN_H)
                pygame.draw.rect(screen, (244, 246, 252), flap_rect)
                pygame.draw.line(screen, (180, 196, 220), (flap_x, 0), (flap_x, SCREEN_H), 2)
                pygame.draw.line(screen, (255, 255, 255), (curl_x - 2, 0), (curl_x - 2, SCREEN_H), 2)
        else:
            screen.blit(self.surf_origen, (0, 0))
            curl_x = int(38 + (SCREEN_W - 38) * eased)
            clip = pygame.Rect(0, 0, curl_x, SCREEN_H)
            screen.blit(self.surf_destino, (0, 0), area=clip)

            shadow_w = max(10, int(38 * math.sin(math.pi * eased)))
            shadow = pygame.Surface((shadow_w, SCREEN_H), pygame.SRCALPHA)
            for sx in range(shadow_w):
                alpha = int(95 * (1.0 - sx / max(1, shadow_w)))
                pygame.draw.line(shadow, (18, 28, 52, alpha), (sx, 0), (sx, SCREEN_H))
            screen.blit(shadow, (curl_x, 0))
            pygame.draw.line(screen, (210, 222, 240), (curl_x, 0), (curl_x, SCREEN_H), 3)


class TransicionPortal(TransicionBase):
    """Abre un portal matemático luminoso entre pantallas."""

    nombre_corto = "PORTAL"
    sonido_id = "portal"

    def __init__(self) -> None:
        super().__init__(duracion=0.38)

    def draw(self, screen: pygame.Surface, theme: Dict[str, object]) -> None:
        if self.surf_origen is None or self.surf_destino is None:
            return
        t = self.progreso
        cx, cy = SCREEN_W // 2, SCREEN_H // 2
        col_a = theme["portal_a"]
        col_b = theme["portal_b"]

        if t < 0.5:
            p = t * 2.0
            scale = max(0.08, 1.0 - p * 0.92)
            screen.fill((16, 22, 44))
            w = max(8, int(SCREEN_W * scale))
            h = max(8, int(SCREEN_H * scale))
            scaled = pygame.transform.smoothscale(self.surf_origen, (w, h))
            screen.blit(scaled, (cx - w // 2, cy - h // 2))
            ring_r = int(410 * (1.0 - p * 0.72))
        else:
            p = (t - 0.5) * 2.0
            scale = max(0.08, 0.08 + p * 0.92)
            screen.fill((16, 22, 44))
            w = max(8, int(SCREEN_W * scale))
            h = max(8, int(SCREEN_H * scale))
            scaled = pygame.transform.smoothscale(self.surf_destino, (w, h))
            screen.blit(scaled, (cx - w // 2, cy - h // 2))
            ring_r = int(112 + 330 * p)

        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        for i in range(4):
            rr = max(14, ring_r - i * 24)
            c = col_a if i % 2 == 0 else col_b
            alpha = max(40, 215 - i * 42)
            pygame.draw.circle(overlay, (*c, alpha), (cx, cy), rr, 6 - i)

        spin = t * math.pi * 4.2 * self.direccion
        for k in range(14):
            ang = spin + k * (2.0 * math.pi / 14.0)
            dist = max(18, ring_r + int(20 * math.sin(t * 9.0 + k)))
            px = int(cx + math.cos(ang) * dist)
            py = int(cy + math.sin(ang) * dist)
            col = (255, 234, 124, 235) if k % 2 == 0 else (*col_b, 220)
            pygame.draw.circle(overlay, col, (px, py), 5 if k % 3 == 0 else 3)

        flash = max(0.0, 1.0 - abs(t - 0.5) * 5.0)
        if flash > 0.01:
            pygame.draw.circle(
                overlay,
                (255, 250, 240, int(225 * flash)),
                (cx, cy),
                int(120 * flash + 18),
            )
        screen.blit(overlay, (0, 0))


class GestorTransiciones:
    """Administra las estrategias de transición disponibles."""

    def __init__(self, modo_inicial: str = "hoja") -> None:
        self._estrategias: Dict[str, TransicionBase] = {
            "hoja": TransicionHoja(),
            "portal": TransicionPortal(),
        }
        self.modo = modo_inicial if modo_inicial in self._estrategias else "hoja"

    @property
    def actual(self) -> TransicionBase:
        return self._estrategias[self.modo]

    @property
    def activa(self) -> bool:
        return self.actual.activa

    def alternar(self) -> str:
        self.modo = "portal" if self.modo == "hoja" else "hoja"
        return self.modo

    def iniciar(
        self,
        surf_origen: pygame.Surface,
        surf_destino: pygame.Surface,
        direccion: int = 1,
    ) -> str:
        estrategia = self.actual
        estrategia.iniciar(surf_origen, surf_destino, direccion=direccion)
        return estrategia.sonido_id

    def update(self, dt: float) -> bool:
        return self.actual.update(dt)

    def draw(self, screen: pygame.Surface, theme: Dict[str, object]) -> None:
        self.actual.draw(screen, theme)
