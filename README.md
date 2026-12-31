# Canguro Matemático 2026 — Cuaderno de Olimpiada para R36 Ultra (720×720, POO + Pygame)

Cuaderno interactivo de Olimpiada con los **10 exámenes oficiales de Canguro Matemático 2026 (KSF 2026)** —desde **1° de primaria hasta 11° año** (**264 problemas reales** con sus ilustraciones originales y claves oficiales)— construido en **Python 3 + Pygame (POO)** para la pantalla cuadrada **720×720 IPS** de la consola **R36 Ultra (ArkOS)**.

## ¿Qué incluye?

- **Los 10 Niveles Oficiales KSF 2026 (264 problemas con sus figuras originales):**
  `Pre-Ecolier 1°` (12), `Pre-Ecolier 2°` (24), `Ecolier 3°` (24), `Ecolier 4°` (24 · *Nivel Iker*), `Benjamín 5°` (30 · *Nivel Itzel*), `Benjamín 6°` (30), `Cadete 7°` (30), `Cadete 8°` (30), `Junior 9°` (30) y `Junior 10°–11°` (30).
- **3 Modos de Examen + Revisión:** *Aventura Práctica*, *Simulacro Oficial KSF* (reloj 60/75 min, base `N`, `+3/+4/+5`, blanco `0`, error `-0.75/-1/-1.25` y Hoja Óptica) y *Reto Relámpago 5×*.
- **Herramientas Creativas:** **Lupa HD 1.55× (`X`)**, **Pizarra Borrador Mágica (`Y`)** con 5 colores y modo **Calco Transparente (`X`)** encima del diagrama, y **Descarte (`B`)**.
- **Sistema Antifraude + Panel de Papá (`START` → Panel de Papá, PIN por defecto: `↑ ↑ ↓ ↓ L1 R1`):**
  - **Modo Examen Blindado:** bloquea Aventura Práctica y la revisión de claves sin PIN de Papá, y baraja el orden de preguntas por bloque (3/4/5 pts) para evitar memorización.
  - **Telemetría de Honestidad:** mide segundos por reactivo, detecta adivinanzas (`< 5 s`), registra cada intento y cualquier abandono (incluso si cierran la app o apagan la consola) en `audit_log.jsonl` encadenado con **HMAC-SHA256**.
  - **Banco de Canguro-Coins (`$CANG`):** solo otorga monedas en exámenes verificados honestos (`×1.5` en Modo Blindado) y Papá puede canjearlas por premios reales desde el Panel.
- **WhatsApp, Telegram y Diplomas Wi-Fi:**
  - **Código QR en pantalla (`wa.me`):** escanea con tu celular al terminar y abre WhatsApp con el reporte completo + tiempos + intentos + **Sello Papá `K26-XXXX-XXXX`** (100% offline, sin cuentas ni tokens).
  - **Notificación automática silenciosa por Wi-Fi:** soporta **WhatsApp (CallMeBot)**, **Telegram** (envía el texto + la foto del Diploma PNG 1200×900) y Webhooks, con cola offline (`pending_alerts.json`) que reenvía si el Wi-Fi estaba apagado.
  - **Galería Wi-Fi (`http://<IP-R36>:8087/`):** botón directo para enviar a WhatsApp, verificar en Solana o imprimir el Diploma PNG.
- **Integración Real con Solana (100% Python puro, sin dependencias extra):**
  - Firma transacciones **Ed25519 (RFC 8032)** al **SPL Memo Program** en **Solana Devnet** (gratis, con airdrop automático) o **Mainnet-beta**, generando una bitácora inmutable verificable en Solana Explorer con código QR propio.

## Instalación / Actualización en R36 Ultra (1 comando desde Termux / SSH)

```bash
curl -fsSL https://raw.githubusercontent.com/agustsirk/canguro-matematico-2026-r36/main/instalar_r36ultra.sh | bash
```

### Configurar WhatsApp, Telegram, Modo Blindado y Solana (asistente de 1 minuto)

```bash
bash /roms2/ports/canguro_2026/configurar_papa.sh
```
*(Si tu consola usa una sola microSD, cambia `/roms2` por `/roms`.)*

## Controles en R36 Ultra

| Botón | Acción |
| --- | --- |
| **D-Pad / Stick Izq.** | Elegir opción `(A)–(E)`, mover Lupa/Pizarra o navegar |
| **A** | Confirmar respuesta / Dibujar / Entrar |
| **B** | Tachar opción (descarte) o dejar en blanco / Borrador / Volver |
| **X** | **Lupa HD 1.55×** / Calco transparente en Pizarra / Bandera ★ / Alternar QR WhatsApp↔Solana |
| **Y** | **Pizarra Borrador Mágica** / Finalizar y Calificar en Hoja Óptica |
| **L1 / R1** | Pregunta anterior / siguiente (o cambiar color en Pizarra / pestaña en Panel Papá) |
| **L2 / R2** | Alternar transición Hoja↔Portal / Cambiar entre 5 temas |
| **SELECT** | **Hoja Óptica / Mapa del Examen** (o limpiar Pizarra) |
| **START** | Menú del Cuaderno (incluye **Panel de Papá** con PIN `↑ ↑ ↓ ↓ L1 R1`) |
| **SELECT + START** | Salida segura a EmulationStation (registra abandono si hay examen en curso) |
