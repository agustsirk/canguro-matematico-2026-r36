# -*- coding: utf-8 -*-
"""
Pruebas automatizadas completas de 'Canguro Matemático 2026' v2.0 para R36 Ultra:
  - Integridad de los 10 niveles y 264 reactivos oficiales
  - Fórmula oficial KSF (+3/+4/+5, blanco 0, error -pts/4, base N)
  - Vectores oficiales RFC 8032 de Ed25519 + serialización de transacciones Solana SPL Memo
  - Generador QR ISO/IEC 18004 en Python puro
  - Motor Antifraude: PIN, velocidad/adivinanza, abandonos, integridad HMAC y banco $CANG
  - Flujo completo headless + capturas 720x720 de las nuevas pantallas (QR, PIN, Panel Papá)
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
from game.pages.papa_page import PantallaPapa
from game.pages.results_page import PantallaResultados
from game.qrcode_gen import encode_qr_matrix, render_qr_surface
from game.security import GestorSeguridad
from game.solana_client import (
    MEMO_PROGRAM_ID,
    b58decode,
    b58encode,
    build_signed_memo_tx,
    ed25519_public_key,
    ed25519_sign,
)


class TestCanguro2026V2(unittest.TestCase):
    def test_bank_integrity_all_264_questions(self) -> None:
        banco = BancoPreguntas(ROOT)
        self.assertEqual(len(banco.levels), 10)
        self.assertEqual(banco.total_questions, 264)
        for lv in banco.levels:
            for q in lv.questions:
                self.assertIn(q.answer, ("A", "B", "C", "D", "E"))
                self.assertIn(q.points, (3, 4, 5))
                self.assertTrue(os.path.isfile(os.path.join(ROOT, "assets", q.image_rel)))

    def test_official_ksf_scoring_formula(self) -> None:
        banco = BancoPreguntas(ROOT)
        lv = banco.get_level("ecolier_4")
        ses = SesionExamen(lv.id, lv.title, "simulacro", lv.questions, duration_min=60)
        ses.answers[0] = lv.questions[0].answer
        ses.answers[1] = "B" if lv.questions[1].answer != "B" else "C"
        ses.answers[8] = "B" if lv.questions[8].answer != "B" else "C"
        ses.answers[16] = lv.questions[16].answer
        res = ses.compute_result()
        self.assertAlmostEqual(res.score, 30.25, places=2)
        self.assertEqual(res.max_score, 120.0)

    def test_ed25519_rfc8032_official_vectors_and_solana_tx(self) -> None:
        # RFC 8032 Section 7.1 TEST 1 (empty message)
        sk1 = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
        pk1_exp = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
        sig1_exp = bytes.fromhex(
            "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
            "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
        )
        self.assertEqual(ed25519_public_key(sk1), pk1_exp)
        self.assertEqual(ed25519_sign(sk1, b""), sig1_exp)

        # RFC 8032 Section 7.1 TEST 2 (1-byte message 0x72)
        sk2 = bytes.fromhex("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb")
        pk2_exp = bytes.fromhex("3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c")
        sig2_exp = bytes.fromhex(
            "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
            "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"
        )
        self.assertEqual(ed25519_public_key(sk2), pk2_exp)
        self.assertEqual(ed25519_sign(sk2, b"\x72"), sig2_exp)

        # Base58 roundtrip & Solana SPL Memo transaction build
        self.assertEqual(b58encode(b58decode(MEMO_PROGRAM_ID)), MEMO_PROGRAM_ID)
        fake_bh = b58encode(bytes(range(32)))
        tx_bytes, sig_b58 = build_signed_memo_tx(sk1, fake_bh, "CANGURO26|TEST|HONEST|K26-1234-5678")
        self.assertEqual(tx_bytes[0], 1)  # 1 signature
        self.assertEqual(len(b58decode(sig_b58)), 64)
        self.assertIn(b"CANGURO26|TEST|HONEST|K26-1234-5678", tx_bytes)

    def test_qr_encoder_whatsapp_url(self) -> None:
        url = "https://wa.me/5215512345678?text=CANGURO%202026%20Puntaje%2088.5%2F120%20Sello%20K26-ABCD-1234"
        mat = encode_qr_matrix(url)
        n = len(mat)
        self.assertGreaterEqual(n, 29)
        self.assertEqual((n - 17) % 4, 0)
        # Verify top-left 7x7 finder outer border is dark
        for i in range(7):
            self.assertTrue(mat[0][i])
            self.assertTrue(mat[6][i])
            self.assertTrue(mat[i][0])
            self.assertTrue(mat[i][6])
        surf = render_qr_surface(url, target_px=280)
        self.assertEqual(surf.get_size(), (280, 280))

    def test_security_honesty_tamper_abandon_and_cang(self) -> None:
        banco = BancoPreguntas(ROOT)
        lv = banco.get_level("preecolier_1")

        with tempfile.TemporaryDirectory() as tmp:
            seg = GestorSeguridad(tmp)
            self.assertTrue(seg.verificar_pin(["UP", "UP", "DOWN", "DOWN", "L1", "R1"]))
            self.assertFalse(seg.verificar_pin(["UP", "UP", "UP", "UP", "L1", "R1"]))

            # 1) Intento con respuestas ultra-rápidas (<5s) -> FAST_GUESS, 0 $CANG
            att_id, att_num, ab = seg.registrar_inicio("iker", "Iker", lv.id, lv.title, "simulacro", lv.count)
            ses = SesionExamen(lv.id, lv.title, "simulacro", lv.questions, attempt_id=att_id, attempt_num=att_num, prior_abandons=ab)
            for i in range(6):
                ses.answers[i] = lv.questions[i].answer
                ses.question_times[i] = 1.8  # demasiado rápido!
            ses.elapsed_sec = 10.8
            tel_fast = seg.evaluar_y_registrar_fin(att_id, att_num, ab, "iker", "Iker", ses.compute_result(), ses.question_times)
            self.assertEqual(tel_fast.honesty_status, "FAST_GUESS")
            self.assertEqual(tel_fast.cang_earned, 0)

            # 2) Intento honesto en Modo Blindado -> HONEST + premio x1.5 $CANG
            seg.cfg["modo_blindado"] = True
            seg.guardar_config()
            att2, num2, ab2 = seg.registrar_inicio("iker", "Iker", lv.id, lv.title, "simulacro", lv.count)
            ses2 = SesionExamen(lv.id, lv.title, "simulacro", lv.questions, attempt_id=att2, attempt_num=num2, prior_abandons=ab2)
            for i in range(lv.count):
                ses2.answers[i] = lv.questions[i].answer
                ses2.question_times[i] = 42.0
            ses2.elapsed_sec = 42.0 * lv.count
            tel_ok = seg.evaluar_y_registrar_fin(att2, num2, ab2, "iker", "Iker", ses2.compute_result(), ses2.question_times)
            self.assertEqual(tel_ok.honesty_status, "HONEST")
            self.assertGreaterEqual(tel_ok.cang_earned, 30)  # Gran Canguro 30 * 1.5 = 45
            ok_red, _ = seg.canjear_premio("iker", "Iker", "helado")
            self.assertTrue(ok_red)

            # 3) Verificar detección de manipulación de audit_log.jsonl
            seg.cargar_auditoria()
            self.assertTrue(seg.audit_intact)
            with open(seg.audit_path, "r", encoding="utf-8") as fh:
                raw = fh.read()
            with open(seg.audit_path, "w", encoding="utf-8") as fh:
                fh.write(raw.replace("FAST_GUESS", "HONEST"))
            seg.cargar_auditoria()
            self.assertFalse(seg.audit_intact)

    def test_v2_headless_screens_and_screenshots(self) -> None:
        shot_dir = os.path.join(ROOT, "tmp_screenshots")
        os.makedirs(shot_dir, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp:
            app = CanguroApp(base_dir=ROOT, headless=True)
            # Redirigir persistencia a tmp para no ensuciar el repo
            app.progreso.save_path = os.path.join(tmp, "save.json")
            app.seguridad = GestorSeguridad(tmp)
            app.seguridad.cfg["whatsapp_phone"] = "5215512345678"
            app.seguridad.cfg["modo_blindado"] = True
            app.seguridad.cfg["solana_enabled"] = True
            app.seguridad.guardar_config()
            app.notificador.seguridad = app.seguridad
            app.notificador.queue_path = os.path.join(tmp, "q.json")
            app.solana.seguridad = app.seguridad
            app.diplomas.out_dir = os.path.join(tmp, "diplomas")
            os.makedirs(app.diplomas.out_dir, exist_ok=True)

            # 1) Iniciar Simulacro en Pre-Ecolier 1°, contestar 8 honestas (~25s cada una) y terminar
            app.iniciar_examen("preecolier_1", "simulacro")
            for _ in range(15):
                app.step(0.05, InputFrame())
            exam_pg = app.pantallas["examen"]
            assert isinstance(exam_pg, PantallaExamen)
            for i in range(10):
                exam_pg.sesion.answers[i] = exam_pg.sesion.questions[i].answer
                exam_pg.sesion.question_times[i] = 28.5
            exam_pg.sesion.elapsed_sec = 285.0
            app.finalizar_sesion(exam_pg.sesion)
            for _ in range(18):
                app.step(0.05, InputFrame())
            self.assertEqual(app.pantalla_id, "resultados")
            pygame.image.save(app.screen, os.path.join(shot_dir, "10_resultados_v2.png"))

            # 2) Abrir Código QR de WhatsApp en pantalla
            app.step(0.05, InputFrame(a=True))
            app.step(0.05, InputFrame())
            res_pg = app.pantallas["resultados"]
            assert isinstance(res_pg, PantallaResultados)
            self.assertTrue(res_pg.qr_open)
            pygame.image.save(app.screen, os.path.join(shot_dir, "11_qr_whatsapp.png"))
            app.step(0.05, InputFrame(b=True))

            # 3) Intentar Revisar en Modo Blindado -> debe abrir PIN de Papá!
            res_pg.sel = 2
            app.step(0.05, InputFrame(a=True))
            app.step(0.05, InputFrame(dy=-1))
            app.step(0.05, InputFrame(dy=-1))
            self.assertTrue(app.pin_abierto)
            pygame.image.save(app.screen, os.path.join(shot_dir, "12_pin_papa.png"))
            # Cancelar PIN y abrir Panel de Papá directo con PIN completo
            app.pin_abierto = False
            app.pedir_pin_papa("PANEL SECRETO DE PAPÁ", lambda: app.ir_a("papa", direccion=1))
            for f in (
                InputFrame(dy=-1), InputFrame(dy=-1),
                InputFrame(dy=1), InputFrame(dy=1),
                InputFrame(l1=True), InputFrame(r1=True),
            ):
                app.step(0.05, f)
            for _ in range(15):
                app.step(0.05, InputFrame())
            self.assertEqual(app.pantalla_id, "papa")
            pygame.image.save(app.screen, os.path.join(shot_dir, "13_panel_papa_seg.png"))

            # Pestaña Bitácora
            app.step(0.05, InputFrame(r1=True))
            pygame.image.save(app.screen, os.path.join(shot_dir, "14_panel_papa_log.png"))

            # Pestaña Banco $CANG
            app.step(0.05, InputFrame(r1=True))
            pygame.image.save(app.screen, os.path.join(shot_dir, "15_panel_papa_cang.png"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
