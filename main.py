#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Punto de entrada de 'Canguro Matemático 2026 — Cuaderno de Olimpiada'
para R36 Ultra (720x720, ArkOS / Pygame).
"""

from __future__ import annotations

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from game.app import CanguroApp


def main() -> None:
    app = CanguroApp(base_dir=BASE_DIR, headless=False)
    app.run()


if __name__ == "__main__":
    main()
