#!/bin/bash
# ==============================================================================
# Instalador automático 1-clic de 'Canguro Matemático 2026' para R36 Ultra (ArkOS)
# Detecta /roms2/ports o /roms/ports, preserva progreso, configuración de Papá,
# bitácora antifraude, wallet Solana y diplomas, y deja listo Ports -> Canguro_2026.
# ==============================================================================
set -e

REPO_URL="https://github.com/agustsirk/canguro-matematico-2026-r36.git"
TAR_URL="https://github.com/agustsirk/canguro-matematico-2026-r36/archive/refs/heads/main.tar.gz"

if [ -d "/roms2/ports" ]; then
    PORTS_DIR="/roms2/ports"
elif [ -d "/roms/ports" ]; then
    PORTS_DIR="/roms/ports"
else
    PORTS_DIR="$HOME/ports"
    mkdir -p "$PORTS_DIR"
fi

TARGET_DIR="$PORTS_DIR/canguro_2026"
echo "========================================================="
echo "  Instalando Canguro Matemático 2026 en: $PORTS_DIR"
echo "========================================================="

# Respaldar progreso, configuración de Papá, bitácora HMAC, wallet Solana y diplomas
BAK_DIR="/tmp/canguro2026_state_bak"
rm -rf "$BAK_DIR"
mkdir -p "$BAK_DIR"
for fn in save_canguro2026.json papa_config.json audit_log.jsonl pending_alerts.json solana_keypair.json; do
    if [ -f "$TARGET_DIR/$fn" ]; then
        cp "$TARGET_DIR/$fn" "$BAK_DIR/$fn"
        echo "[0/3] Respaldando $fn..."
    fi
done
if [ -d "$TARGET_DIR/diplomas" ]; then
    cp -r "$TARGET_DIR/diplomas" "$BAK_DIR/diplomas"
fi

SCRIPT_DIR=""
if [ -f "$0" ]; then
    SCRIPT_DIR="$(dirname "$(readlink -f "$0" 2>/dev/null || echo "$0")")"
fi
if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/main.py" ] && [ -f "$SCRIPT_DIR/Canguro_2026.sh" ]; then
    echo "[1/3] Copiando desde carpeta local..."
    rm -rf "$TARGET_DIR"
    mkdir -p "$TARGET_DIR"
    cp -r "$SCRIPT_DIR"/* "$TARGET_DIR"/
elif command -v git >/dev/null 2>&1; then
    if [ -d "$TARGET_DIR/.git" ]; then
        echo "[1/3] Actualizando repositorio existente..."
        if ! (git -c safe.directory='*' -C "$TARGET_DIR" fetch --depth 1 origin main && git -c safe.directory='*' -C "$TARGET_DIR" reset --hard origin/main); then
            rm -rf "$TARGET_DIR"
            git clone --depth 1 "$REPO_URL" "$TARGET_DIR"
        fi
    else
        echo "[1/3] Clonando desde GitHub..."
        rm -rf "$TARGET_DIR"
        git clone --depth 1 "$REPO_URL" "$TARGET_DIR"
    fi
else
    echo "[1/3] Descargando archivo desde GitHub (sin git)..."
    TMP_TAR="/tmp/canguro_2026.tar.gz"
    TMP_DIR="/tmp/canguro_2026_extract"
    rm -rf "$TMP_TAR" "$TMP_DIR" "$TARGET_DIR"
    curl -fSL "$TAR_URL" -o "$TMP_TAR"
    mkdir -p "$TMP_DIR"
    tar -xzf "$TMP_TAR" -C "$TMP_DIR"
    mv "$TMP_DIR"/canguro-matematico-2026-r36-* "$TARGET_DIR"
    rm -rf "$TMP_TAR" "$TMP_DIR"
fi

# Restaurar estado respaldado
for fn in save_canguro2026.json papa_config.json audit_log.jsonl pending_alerts.json solana_keypair.json; do
    if [ -f "$BAK_DIR/$fn" ]; then
        mv "$BAK_DIR/$fn" "$TARGET_DIR/$fn"
        echo "      Restaurado: $fn"
    fi
done
if [ -d "$BAK_DIR/diplomas" ]; then
    mkdir -p "$TARGET_DIR/diplomas"
    cp -r "$BAK_DIR/diplomas"/* "$TARGET_DIR/diplomas"/ 2>/dev/null || true
fi
rm -rf "$BAK_DIR"

echo "[2/3] Copiando lanzador Canguro_2026.sh..."
cp "$TARGET_DIR/Canguro_2026.sh" "$PORTS_DIR/Canguro_2026.sh"
chmod +x "$PORTS_DIR/Canguro_2026.sh" "$TARGET_DIR/Canguro_2026.sh" "$TARGET_DIR/configurar_papa.sh" "$TARGET_DIR/main.py"

echo "[3/3] Verificando Python y Pygame..."
if python3 -c "import pygame" 2>/dev/null; then
    echo "OK: Python3 + Pygame listos."
else
    echo "AVISO: No se detectó pygame todavía. Instálalo con: sudo apt update && sudo apt install -y python3-pygame"
fi

echo ""
echo "¡LISTO! Canguro Matemático 2026 instalado en $PORTS_DIR"
echo "Opcional: configura WhatsApp/Telegram/Solana ejecutando:"
echo "  bash $TARGET_DIR/configurar_papa.sh"
echo "Luego entra a Ports -> Canguro_2026."
