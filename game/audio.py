# -*- coding: utf-8 -*-
"""
Sintetizador de efectos sonoros 100% procedural (sin WAV externos).

Efectos incluidos: click, jump (salto de canguro), ok, combo, retry, medal,
stamp, page_flip, portal, paint.
"""

from __future__ import annotations

import io
import math
import random
import struct
import wave
from typing import Dict, Optional
import pygame


class SintetizadorAudio:
    """Genera y reproduce efectos sonoros para el Cuaderno Canguro Matemático 2026."""

    SAMPLE_RATE = 22050

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.ready = False
        self._sounds: Dict[str, pygame.mixer.Sound] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=self.SAMPLE_RATE, size=-16, channels=1, buffer=512)
            self.ready = True
            self._build_bank()
        except Exception:
            self.ready = False

    def _make_wav_sound(self, samples) -> Optional[pygame.mixer.Sound]:
        if not self.ready:
            return None
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.SAMPLE_RATE)
            raw = bytearray()
            for s in samples:
                clamped = max(-1.0, min(1.0, float(s)))
                raw.extend(struct.pack("<h", int(clamped * 32767)))
            wf.writeframes(bytes(raw))
        buf.seek(0)
        try:
            return pygame.mixer.Sound(file=buf)
        except Exception:
            return None

    def _tone(self, freq: float, duration: float, vol: float = 0.26, slide_to: Optional[float] = None):
        n = int(self.SAMPLE_RATE * duration)
        out = []
        phase = 0.0
        for i in range(n):
            t = i / max(1, n - 1)
            f = freq if slide_to is None else freq + (slide_to - freq) * t
            phase += 2.0 * math.pi * f / self.SAMPLE_RATE
            env = math.sin(math.pi * min(1.0, t / 0.08)) if t < 0.08 else (1.0 - t) ** 1.3
            out.append(math.sin(phase) * vol * env)
        return out

    def _build_bank(self) -> None:
        self._sounds["click"] = self._make_wav_sound(self._tone(640, 0.04, 0.15, 820))
        self._sounds["paint"] = self._make_wav_sound(self._tone(460, 0.06, 0.18, 720))
        self._sounds["jump"] = self._make_wav_sound(self._tone(280, 0.14, 0.24, 720))
        self._sounds["ok"] = self._make_wav_sound(
            self._tone(523.25, 0.10, 0.24) + self._tone(783.99, 0.17, 0.26)
        )
        self._sounds["combo"] = self._make_wav_sound(
            self._tone(587.33, 0.08, 0.24)
            + self._tone(783.99, 0.09, 0.25)
            + self._tone(1174.66, 0.20, 0.28)
        )
        self._sounds["retry"] = self._make_wav_sound(self._tone(310, 0.13, 0.20, 220))
        self._sounds["stamp"] = self._make_wav_sound(
            self._tone(523.25, 0.10, 0.25)
            + self._tone(659.25, 0.10, 0.25)
            + self._tone(783.99, 0.11, 0.27)
            + self._tone(1046.50, 0.28, 0.29)
        )
        self._sounds["medal"] = self._make_wav_sound(
            self._tone(523.25, 0.09, 0.25)
            + self._tone(659.25, 0.09, 0.25)
            + self._tone(783.99, 0.09, 0.26)
            + self._tone(1046.50, 0.12, 0.28)
            + self._tone(1318.51, 0.30, 0.30)
        )

        # Vuelta de hoja de papel
        rng = random.Random(2026)
        n_page = int(self.SAMPLE_RATE * 0.20)
        page_s = []
        prev = 0.0
        for i in range(n_page):
            t = i / max(1, n_page - 1)
            white = rng.uniform(-1.0, 1.0)
            prev = 0.72 * prev + 0.28 * white
            env = math.sin(math.pi * t) * 0.22
            page_s.append(prev * env)
        self._sounds["page_flip"] = self._make_wav_sound(page_s)

        # Portal matemático cósmico
        n_portal = int(self.SAMPLE_RATE * 0.32)
        portal_s = []
        phase = 0.0
        for i in range(n_portal):
            t = i / max(1, n_portal - 1)
            f = 330.0 + 840.0 * (t ** 1.2) + 40.0 * math.sin(2.0 * math.pi * 15.0 * t)
            phase += 2.0 * math.pi * f / self.SAMPLE_RATE
            env = math.sin(math.pi * t) * 0.23
            val = (0.7 * math.sin(phase) + 0.3 * math.sin(phase * 2.0)) * env
            portal_s.append(val)
        self._sounds["portal"] = self._make_wav_sound(portal_s)

    def play(self, name: str) -> None:
        if not self.enabled or not self.ready:
            return
        snd = self._sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except Exception:
                pass

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled
