# -*- coding: utf-8 -*-
"""
Exportador de Diplomas Oficiales PNG (1200x900) + Galería Wi-Fi para imprimir (puerto 8087).

Al finalizar cualquier examen o simulacro de Canguro Matemático 2026, el estudiante
puede generar su diploma con medalla, puntaje oficial, gráfica de bloques (3/4/5 pts)
y descargarlo/imprimirlo desde su celular conectado al mismo Wi-Fi de la R36 Ultra.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import math
import os
import re
import socket
import threading
from typing import Optional
import pygame

from config import POINTS_COLORS
from game.models import ResultadoExamen


@dataclass
class ResultadoDiploma:
    png_path: str
    filename: str
    wifi_url: str
    mensaje: str


class _SilentHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return


class ExportadorDiploma:
    """Genera diplomas imprimibles 1200x900 PNG y levanta servidor Wi-Fi local."""

    WIFI_PORT = 8087

    def __init__(self, base_dir: str) -> None:
        self.base_dir = base_dir
        self.out_dir = os.path.join(base_dir, "diplomas")
        os.makedirs(self.out_dir, exist_ok=True)
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    @staticmethod
    def _slug(txt: str) -> str:
        clean = re.sub(r"[^a-zA-Z0-9]+", "_", txt.lower()).strip("_")
        return clean or "diploma"

    @staticmethod
    def obtener_ip_local() -> str:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(0.3)
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            sock.close()
            return str(ip)
        except Exception:
            return "127.0.0.1"

    def iniciar_servidor_wifi(self) -> str:
        if self._httpd is None:
            try:
                handler = partial(_SilentHandler, directory=self.out_dir)
                self._httpd = ThreadingHTTPServer(("0.0.0.0", self.WIFI_PORT), handler)
                self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
                self._thread.start()
            except Exception:
                self._httpd = None
        ip = self.obtener_ip_local()
        return f"http://{ip}:{self.WIFI_PORT}/"

    def detener_servidor(self) -> None:
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:
                pass
            self._httpd = None

    def _render_diploma(
        self,
        student_name: str,
        res: ResultadoExamen,
        fecha: str,
    ) -> pygame.Surface:
        W, H = 1200, 900
        surf = pygame.Surface((W, H))
        surf.fill((253, 250, 242))

        # Marco diplomático elegante
        pygame.draw.rect(surf, (28, 66, 152), (24, 24, W - 48, H - 48), 10, border_radius=24)
        pygame.draw.rect(surf, (236, 124, 34), (42, 42, W - 84, H - 84), 4, border_radius=18)

        # Banda superior
        hdr = pygame.Rect(74, 68, W - 148, 124)
        pygame.draw.rect(surf, (28, 66, 152), hdr, border_radius=16)
        pygame.draw.rect(surf, (255, 212, 74), hdr, 3, border_radius=16)

        f_big = pygame.font.SysFont("DejaVu Sans", 44, bold=True)
        f_sub = pygame.font.SysFont("DejaVu Sans", 24, bold=True)
        f_name = pygame.font.SysFont("DejaVu Sans", 40, bold=True)
        f_med = pygame.font.SysFont("DejaVu Sans", 26, bold=True)
        f_body = pygame.font.SysFont("DejaVu Sans", 22)

        t1 = f_big.render("DIPLOMA · CANGURO MATEMÁTICO 2026", True, (255, 224, 96))
        t2 = f_sub.render("CUADERNO DE OLIMPIADA · R36 ULTRA (KSF 2026)", True, (230, 242, 255))
        surf.blit(t1, (hdr.centerx - t1.get_width() // 2, hdr.y + 18))
        surf.blit(t2, (hdr.centerx - t2.get_width() // 2, hdr.y + 76))

        # Nombre del estudiante
        otorga = f_body.render("Se otorga el presente reconocimiento a:", True, (92, 102, 124))
        surf.blit(otorga, (W // 2 - otorga.get_width() // 2, 220))
        tn = f_name.render(student_name, True, (24, 36, 62))
        surf.blit(tn, (W // 2 - tn.get_width() // 2, 256))
        pygame.draw.line(surf, (236, 124, 34), (240, 312), (W - 240, 312), 4)

        modo_lbl = {
            "practica": "Aventura Práctica",
            "simulacro": "Simulacro Oficial KSF",
            "relampago": "Reto Relámpago 5×",
        }.get(res.mode, res.mode)
        sub2 = f_med.render(f"Nivel: {res.level_title}   ·   Modo: {modo_lbl}", True, (28, 66, 152))
        surf.blit(sub2, (W // 2 - sub2.get_width() // 2, 330))

        # Medalla vectorial a la izquierda
        mx, my = 260, 520
        pygame.draw.polygon(surf, (218, 56, 74), [(mx - 36, my + 48), (mx - 62, my + 148), (mx - 12, my + 124)])
        pygame.draw.polygon(surf, (30, 106, 224), [(mx + 36, my + 48), (mx + 62, my + 148), (mx + 12, my + 124)])
        pygame.draw.circle(surf, res.medal_rim, (mx, my), 86)
        pygame.draw.circle(surf, res.medal_rgb, (mx, my), 74)
        pygame.draw.circle(surf, (255, 255, 255), (mx, my), 64, 3)
        # Estrella central
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            rad = 36 if i % 2 == 0 else 15
            pts.append((mx + int(math.cos(ang) * rad), my + int(math.sin(ang) * rad)))
        pygame.draw.polygon(surf, (255, 255, 255), pts)
        tm = f_med.render(res.medal_name.upper(), True, res.medal_rim)
        surf.blit(tm, (mx - tm.get_width() // 2, my + 162))

        # Tarjeta de estadísticas a la derecha
        card = pygame.Rect(450, 396, 650, 324)
        pygame.draw.rect(surf, (255, 255, 255), card, border_radius=18)
        pygame.draw.rect(surf, (192, 206, 228), card, 3, border_radius=18)

        sc_txt = f_big.render(f"{res.score:.2f} / {res.max_score:.0f} pts", True, (224, 108, 22))
        surf.blit(sc_txt, (card.x + 30, card.y + 22))

        mins = int(res.elapsed_sec // 60)
        secs = int(res.elapsed_sec % 60)
        meta1 = f_sub.render(
            f"Aciertos: {res.correct}/{res.total}   ·   Errores: {res.wrong}   ·   Blanco: {res.blank}",
            True,
            (32, 46, 72),
        )
        meta2 = f_body.render(
            f"Mejor racha: {res.best_streak} seguidas   ·   Tiempo: {mins:02d}:{secs:02d}",
            True,
            (86, 102, 128),
        )
        surf.blit(meta1, (card.x + 30, card.y + 84))
        surf.blit(meta2, (card.x + 30, card.y + 122))

        # Barras de desempeño por bloque (3 pts, 4 pts, 5 pts)
        for bi, pval in enumerate((3, 4, 5)):
            ok_c, tot_c = res.block_stats.get(pval, (0, 0))
            by = card.y + 174 + bi * 46
            col = POINTS_COLORS[pval]
            lbl = f_sub.render(f"{pval} puntos:", True, col)
            surf.blit(lbl, (card.x + 30, by))
            bar_bg = pygame.Rect(card.x + 178, by + 4, 340, 26)
            pygame.draw.rect(surf, (236, 240, 248), bar_bg, border_radius=8)
            if tot_c > 0:
                fw = int(bar_bg.width * (ok_c / tot_c))
                if fw > 0:
                    pygame.draw.rect(surf, col, (bar_bg.x, bar_bg.y, fw, bar_bg.height), border_radius=8)
            pygame.draw.rect(surf, col, bar_bg, 2, border_radius=8)
            cnt = f_sub.render(f"{ok_c}/{tot_c}", True, (30, 42, 64))
            surf.blit(cnt, (bar_bg.right + 16, by))

        tel = getattr(res, "telemetria", None)
        if tel is not None:
            seal_line = (
                f"Sello Papá: {tel.seal_code}  ·  {tel.honesty_label}  ·  "
                f"Intento #{tel.attempt_num} (Abandonos: {tel.prior_abandons})  ·  +{tel.cang_earned} $CANG"
            )
            st_col = (18, 128, 72) if tel.honesty_status == "HONEST" else (206, 42, 62)
            sf = pygame.font.SysFont("DejaVu Sans", 21, bold=True).render(seal_line, True, st_col)
            surf.blit(sf, (W // 2 - sf.get_width() // 2, H - 126))

        foot = f_body.render(f"Generado en R36 Ultra · {fecha} · ¡Sigue saltando con las matemáticas!", True, (92, 104, 128))
        surf.blit(foot, (W // 2 - foot.get_width() // 2, H - 86))
        return surf

    def _actualizar_html(self, ultimo_png: str, wa_url: str = "", solana_url: str = "") -> None:
        pngs = sorted([f for f in os.listdir(self.out_dir) if f.lower().endswith(".png")], reverse=True)
        cards = []
        for fn in pngs[:20]:
            tag = " <span class='tag'>NUEVO</span>" if fn == ultimo_png else ""
            wa_btn = (
                f"<a class='wa' href='{wa_url}' target='_blank'>Enviar a WhatsApp</a>"
                if (fn == ultimo_png and wa_url)
                else ""
            )
            sol_btn = (
                f"<a class='sol' href='{solana_url}' target='_blank'>Ver en Solana</a>"
                if (fn == ultimo_png and solana_url)
                else ""
            )
            cards.append(
                f"<div class='card'><h3>{fn}{tag}</h3>"
                f"<img src='{fn}' alt='{fn}'/>"
                f"<div class='btns'>"
                f"{wa_btn}{sol_btn}"
                f"<button onclick=\"imprimir('{fn}')\">Imprimir Diploma</button>"
                f"<a class='dl' href='{fn}' download>Descargar PNG</a>"
                f"</div></div>"
            )
        html = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Diplomas Canguro Matemático 2026</title>
<style>
  body {{ font-family: system-ui, sans-serif; background:#141d34; color:#f4f7ff; margin:0; padding:18px; }}
  h1 {{ color:#ffce42; text-align:center; }}
  p.sub {{ text-align:center; color:#c4d4f2; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:18px; max-width:1100px; margin:20px auto; }}
  .card {{ background:#1e2d52; border:2px solid #ec7c22; border-radius:14px; padding:14px; text-align:center; }}
  .card img {{ width:100%; border-radius:10px; background:#fff; }}
  .btns {{ display:flex; gap:10px; justify-content:center; margin-top:12px; flex-wrap:wrap; }}
  button, a.dl, a.wa, a.sol {{ background:#ec7c22; color:#fff; border:none; padding:10px 16px; border-radius:10px; font-weight:700; text-decoration:none; cursor:pointer; }}
  a.dl {{ background:#224082; border:1px solid #ffce42; }}
  a.wa {{ background:#25D366; color:#0b2414; }}
  a.sol {{ background:#8844da; color:#fff; }}
  .tag {{ background:#34a662; color:#fff; padding:2px 8px; border-radius:6px; font-size:12px; }}
</style></head><body>
  <h1>Diplomas · Canguro Matemático 2026</h1>
  <p class="sub">Conecta tu celular al mismo Wi-Fi que tu R36 Ultra para compartir por WhatsApp, verificar en Solana o imprimir.</p>
  <div class="grid">{''.join(cards)}</div>
  <script>
    function imprimir(src) {{
      const w = window.open('', '_blank');
      w.document.write('<html><body style="margin:0;text-align:center"><img src="' + src + '" style="max-width:100%;max-height:98vh" onload="window.print()"/></body></html>');
      w.document.close();
    }}
  </script>
</body></html>"""
        with open(os.path.join(self.out_dir, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(html)

    def exportar(
        self,
        student_name: str,
        res: ResultadoExamen,
        iniciar_wifi: bool = True,
        wa_url: str = "",
        solana_url: str = "",
    ) -> ResultadoDiploma:
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M")
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        fn = f"diploma_{self._slug(student_name)}_{res.level_id}_{stamp}.png"
        png_path = os.path.join(self.out_dir, fn)
        surf = self._render_diploma(student_name, res, fecha)
        pygame.image.save(surf, png_path)
        self._actualizar_html(fn, wa_url=wa_url, solana_url=solana_url)
        wifi_url = self.iniciar_servidor_wifi() if iniciar_wifi else ""
        return ResultadoDiploma(
            png_path=png_path,
            filename=fn,
            wifi_url=wifi_url,
            mensaje=f"Diploma guardado: diplomas/{fn}",
        )
