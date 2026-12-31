# -*- coding: utf-8 -*-
"""
Pruebas automatizadas headless + generación de capturas 720x720 para validación visual
de 'Canguro Matemático 2026' para R36 Ultra.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
import pygame

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from game.app import CanguroApp
from game.bank import BancoPreguntas
from game.input_mgr import InputFrame
from game.models import SesionExamen
from game.pages.exam_page import PantallaExamen


class TestCanguro2026(unittest.TestCase):
    def test_bank_integrity_all_264_questions(self) -> None:
        banco = BancoPreguntas(ROOT)
        self.assertEqual(len(banco.levels), 10)
        self.assertEqual(banco.total_questions, 264)
        for lv in banco.levels:
            self.assertGreaterEqual(lv.count, 12)
            for q in lv.questions:
                self.assertIn(q.answer, ("A", "B", "C", "D", "E"), f"Bad answer for {q.uid}")
                self.assertIn(q.points, (3, 4, 5), f"Bad points for {q.uid}")
                img_path = os.path.join(ROOT, "assets", q.image_rel)
                self.assertTrue(os.path.isfile(img_path), f"Missing PNG {img_path}")

    def test_official_ksf_scoring_formula(self) -> None:
        banco = BancoPreguntas(ROOT)
        lv = banco.get_level("ecolier_4")
        ses = SesionExamen(lv.id, lv.title, "simulacro", lv.questions, duration_min=60)
        # 1a pregunta (3 pts): correcta -> +3
        ses.answers[0] = lv.questions[0].answer
        # 2a pregunta (3 pts): incorrecta -> -0.75
        wrong_l = "B" if lv.questions[1].answer != "B" else "C"
        ses.answers[1] = wrong_l
        # 9a pregunta (4 pts): incorrecta -> -1.00
        wrong_4 = "B" if lv.questions[8].answer != "B" else "C"
        ses.answers[8] = wrong_4
        # 17a pregunta (5 pts): correcta -> +5
        ses.answers[16] = lv.questions[16].answer
        # Resto en blanco -> 0
        res = ses.compute_result()
        # Base 24 + 3 - 0.75 - 1.00 + 5 = 30.25
        self.assertAlmostEqual(res.score, 30.25, places=2)
        self.assertEqual(res.max_score, 120.0)
        self.assertEqual(res.correct, 2)
        self.assertEqual(res.wrong, 2)
        self.assertEqual(res.blank, 20)

    def test_full_headless_flow_and_screenshots(self) -> None:
        shot_dir = os.path.join(ROOT, "tmp_screenshots")
        os.makedirs(shot_dir, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp:
            # Copiamos solo referencia al banco real pero guardamos save/diplomas en tmp
            app = CanguroApp(base_dir=ROOT, headless=True)
            app.progreso.save_path = os.path.join(tmp, "save_test.json")
            app.diplomas.out_dir = os.path.join(tmp, "diplomas")
            os.makedirs(app.diplomas.out_dir, exist_ok=True)

            # 1. Portada
            for _ in range(5):
                app.step(0.05, InputFrame())
            pygame.image.save(app.screen, os.path.join(shot_dir, "01_portada.png"))

            # 2. Selector de 10 niveles
            app.step(0.05, InputFrame(a=True))
            for _ in range(15):
                app.step(0.05, InputFrame())
            self.assertEqual(app.pantalla_id, "niveles")
            pygame.image.save(app.screen, os.path.join(shot_dir, "02_niveles.png"))

            # 3. Iniciar Ecolier 4° en Práctica
            app.iniciar_examen("ecolier_4", "practica")
            for _ in range(15):
                app.step(0.05, InputFrame())
            self.assertEqual(app.pantalla_id, "examen")
            pygame.image.save(app.screen, os.path.join(shot_dir, "03_examen_ecolier4.png"))

            # 4. Responder correctamente la Q1 (A) y capturar feedback
            exam_pg = app.pantallas["examen"]
            assert isinstance(exam_pg, PantallaExamen)
            correct_idx = ("A", "B", "C", "D", "E").index(exam_pg.sesion.current.answer)
            exam_pg.opt_sel = correct_idx
            app.step(0.05, InputFrame(a=True))
            app.step(0.05, InputFrame())
            pygame.image.save(app.screen, os.path.join(shot_dir, "04_examen_acierto.png"))

            # 5. Abrir Pizarra Borrador Mágica y dibujar un trazo
            app.step(0.05, InputFrame(y=True))
            app.step(0.05, InputFrame(a=True, a_held=True, raw_dx=1.0, raw_dy=0.5))
            app.step(0.05, InputFrame(a_held=True, raw_dx=1.0, raw_dy=0.5))
            app.step(0.05, InputFrame(a_held=True, raw_dx=0.0, raw_dy=1.0))
            pygame.image.save(app.screen, os.path.join(shot_dir, "05_pizarra.png"))
            app.step(0.05, InputFrame(y=True))  # cerrar pizarra

            # 6. Abrir Hoja Óptica y finalizar examen -> Resultados + Diploma
            app.step(0.05, InputFrame(select_btn=True))
            app.step(0.05, InputFrame())
            pygame.image.save(app.screen, os.path.join(shot_dir, "06_mapa_optico.png"))
            app.step(0.05, InputFrame(y=True))  # finalizar examen
            for _ in range(18):
                app.step(0.05, InputFrame())
            self.assertEqual(app.pantalla_id, "resultados")
            pygame.image.save(app.screen, os.path.join(shot_dir, "07_resultados.png"))

            # 7. Exportar diploma PNG (sin levantar socket Wi-Fi para test limpio)
            out = app.diplomas.exportar("Iker Agustín Aragón Castillo", app.pantallas["resultados"].resultado, iniciar_wifi=False)
            self.assertTrue(os.path.isfile(out.png_path))
            pygame.image.save(pygame.image.load(out.png_path), os.path.join(shot_dir, "08_diploma.png"))

            # 8. Sala de Trofeos
            app.ir_a("trofeos", direccion=1)
            for _ in range(15):
                app.step(0.05, InputFrame())
            self.assertEqual(app.pantalla_id, "trofeos")
            pygame.image.save(app.screen, os.path.join(shot_dir, "09_trofeos.png"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
