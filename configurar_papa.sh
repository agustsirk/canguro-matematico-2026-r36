#!/bin/bash
# ==============================================================================
# Asistente de Configuración de Papá para 'Canguro Matemático 2026' (R36 Ultra)
# Configura en 1 minuto: Modo Blindado, WhatsApp (QR y CallMeBot), Telegram y Solana.
# ==============================================================================
set -e

if [ -d "/roms2/ports/canguro_2026" ]; then
    APP_DIR="/roms2/ports/canguro_2026"
elif [ -d "/roms/ports/canguro_2026" ]; then
    APP_DIR="/roms/ports/canguro_2026"
else
    APP_DIR="$(dirname "$(readlink -f "$0")")"
fi

CFG="$APP_DIR/papa_config.json"
echo "============================================================="
echo "  Configuración de Papá · Canguro Matemático 2026 (R36 Ultra)"
echo "  Carpeta: $APP_DIR"
echo "============================================================="
echo ""

read -r -p "1) Número de WhatsApp con lada (ej. 5215512345678, Enter para omitir): " WA_PHONE
echo "   (Opcional - Envío automático gratis por CallMeBot: agrega +34 644 71 81 99 y manda 'I allow callmebot to send me messages')"
read -r -p "2) API Key de CallMeBot WhatsApp (Enter para usar solo QR): " CMB_KEY
read -r -p "3) Token de Bot de Telegram (opcional, envía también foto del Diploma): " TG_TOKEN
TG_CHAT=""
if [ -n "$TG_TOKEN" ]; then
    read -r -p "4) Chat ID de Telegram: " TG_CHAT
fi
read -r -p "5) ¿Activar Modo Examen Blindado (bloquea Práctica y claves sin PIN)? [S/n]: " BLIND_IN
read -r -p "6) ¿Activar registro inmutable en Solana (SPL Memo)? [S/n]: " SOL_IN
SOL_NET="devnet"
if [ "${SOL_IN,,}" != "n" ]; then
    read -r -p "   Red Solana (devnet=gratis / mainnet-beta) [devnet]: " SOL_NET_IN
    if [ -n "$SOL_NET_IN" ]; then
        SOL_NET="$SOL_NET_IN"
    fi
fi

python3 - "$CFG" "$WA_PHONE" "$CMB_KEY" "$TG_TOKEN" "$TG_CHAT" "$BLIND_IN" "$SOL_IN" "$SOL_NET" << 'PYEOF'
import json, os, secrets, sys

cfg_path, wa, cmb, tg_tok, tg_chat, blind_in, sol_in, sol_net = sys.argv[1:9]
data = {}
if os.path.exists(cfg_path):
    try:
        with open(cfg_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception:
        data = {}

data.setdefault("papa_pin", ["UP", "UP", "DOWN", "DOWN", "L1", "R1"])
data.setdefault("secret_salt", secrets.token_hex(16))
data.setdefault("barajar_preguntas", True)
data.setdefault("notify_on_start", True)
data.setdefault("notify_on_abandon", True)
data.setdefault("notify_on_finish", True)
data.setdefault("cang_balances", {"iker": 0, "itzel": 0, "papa": 0, "libre": 0})
data.setdefault("redemptions", [])

if wa.strip():
    data["whatsapp_phone"] = "".join(c for c in wa if c.isdigit())
if cmb.strip():
    data["callmebot_apikey"] = cmb.strip()
if tg_tok.strip():
    data["telegram_bot_token"] = tg_tok.strip()
    data["telegram_chat_id"] = tg_chat.strip()

data["modo_blindado"] = (blind_in.strip().lower() != "n")
data["solana_enabled"] = (sol_in.strip().lower() != "n")
data["solana_cluster"] = sol_net.strip().lower() if sol_net.strip() else "devnet"

with open(cfg_path, "w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False, indent=2)

print("\n¡Configuración guardada con éxito en:", cfg_path)
print("  PIN de Papá (botones R36): ↑ ↑ ↓ ↓ L1 R1")
print("  Modo Blindado:", "ACTIVO" if data["modo_blindado"] else "DESACTIVADO")
print("  WhatsApp QR / Auto:", data.get("whatsapp_phone") or "Genérico", "| CallMeBot:", "SÍ" if data.get("callmebot_apikey") else "Solo QR")
print("  Telegram:", "ACTIVO" if data.get("telegram_bot_token") else "No configurado")
print("  Solana:", ("ACTIVO (" + data["solana_cluster"] + ")") if data["solana_enabled"] else "DESACTIVADO")
PYEOF
