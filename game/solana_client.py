# -*- coding: utf-8 -*-
"""
Cliente Solana SPL Memo 100% Python puro (Ed25519 RFC 8032 + Base58 + Legacy Tx).

CERO dependencias externas en la R36 Ultra (solo `hashlib`, `os`, `json`, `base64`, `urllib`):
  - Genera y guarda una wallet local de la consola en `solana_keypair.json` (fuera de Git).
  - En `devnet` (gratis), solicita un airdrop automático si el saldo es 0 SOL.
  - Construye, firma con Ed25519 y envía una transacción real al programa oficial
    SPL Memo (`MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr`) con la huella antifraude
    del examen, devolviendo el link verificable de Solana Explorer.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import threading
from typing import Callable, List, Optional, Tuple
import urllib.request

from game.models import ResultadoExamen
from game.security import GestorSeguridad, TelemetriaExamen


# --- Base58 (estándar Bitcoin / Solana) ---
_B58_ALPHA = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_MAP = {ch: i for i, ch in enumerate(_B58_ALPHA)}


def b58encode(data: bytes) -> str:
    n = int.from_bytes(data, "big")
    chars: List[str] = []
    while n > 0:
        n, rem = divmod(n, 58)
        chars.append(_B58_ALPHA[rem])
    pad = 0
    for b in data:
        if b == 0:
            pad += 1
        else:
            break
    return ("1" * pad) + "".join(reversed(chars))


def b58decode(text: str) -> bytes:
    n = 0
    for ch in text:
        n = n * 58 + _B58_MAP[ch]
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big") if n > 0 else b""
    pad = 0
    for ch in text:
        if ch == "1":
            pad += 1
        else:
            break
    return (b"\x00" * pad) + raw


# --- Ed25519 (RFC 8032) en Python puro ---
_P = (1 << 255) - 19
_L = (1 << 252) + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _P - 2, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = (x * _I) % _P
    if x % 2 != 0:
        x = _P - x
    return x


_BY = (4 * pow(5, _P - 2, _P)) % _P
_BX = _xrecover(_BY)
if _BX % 2 != 0:
    _BX = _P - _BX
_B = (_BX, _BY, 1, (_BX * _BY) % _P)
_ID = (0, 1, 1, 0)


def _ed_add(P1: Tuple[int, int, int, int], P2: Tuple[int, int, int, int]) -> Tuple[int, int, int, int]:
    X1, Y1, Z1, T1 = P1
    X2, Y2, Z2, T2 = P2
    A = ((Y1 - X1) * (Y2 - X2)) % _P
    B = ((Y1 + X1) * (Y2 + X2)) % _P
    C = (2 * _D * T1 * T2) % _P
    D = (2 * Z1 * Z2) % _P
    E = (B - A) % _P
    F = (D - C) % _P
    G = (D + C) % _P
    H = (B + A) % _P
    return ((E * F) % _P, (G * H) % _P, (F * G) % _P, (E * H) % _P)


def _ed_mul(P1: Tuple[int, int, int, int], scalar: int) -> Tuple[int, int, int, int]:
    R = _ID
    Q = P1
    s = scalar
    while s > 0:
        if s & 1:
            R = _ed_add(R, Q)
        Q = _ed_add(Q, Q)
        s >>= 1
    return R


def _ed_encode(Pt: Tuple[int, int, int, int]) -> bytes:
    X, Y, Z, _ = Pt
    zinv = pow(Z, _P - 2, _P)
    x = (X * zinv) % _P
    y = (Y * zinv) % _P
    y |= (x & 1) << 255
    return y.to_bytes(32, "little")


def ed25519_public_key(seed32: bytes) -> bytes:
    h = hashlib.sha512(seed32).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return _ed_encode(_ed_mul(_B, a))


def ed25519_sign(seed32: bytes, message: bytes) -> bytes:
    """Firma RFC 8032 Ed25519 (devuelve 64 bytes)."""
    h = hashlib.sha512(seed32).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    prefix = h[32:]
    pub = _ed_encode(_ed_mul(_B, a))

    r = int.from_bytes(hashlib.sha512(prefix + message).digest(), "little") % _L
    R = _ed_encode(_ed_mul(_B, r))
    k = int.from_bytes(hashlib.sha512(R + pub + message).digest(), "little") % _L
    S = (r + k * a) % _L
    return R + S.to_bytes(32, "little")


# --- Serialización Solana Legacy Transaction ---
MEMO_PROGRAM_ID = "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
RPC_BY_CLUSTER = {
    "devnet": "https://api.devnet.solana.com",
    "testnet": "https://api.testnet.solana.com",
    "mainnet-beta": "https://api.mainnet-beta.solana.com",
}


def encode_compact_u16(val: int) -> bytes:
    out = bytearray()
    v = val
    while True:
        elem = v & 0x7F
        v >>= 7
        if v == 0:
            out.append(elem)
            break
        out.append(elem | 0x80)
    return bytes(out)


def build_signed_memo_tx(seed32: bytes, recent_blockhash_b58: str, memo_text: str) -> Tuple[bytes, str]:
    """Construye y firma una transacción Solana SPL Memo y devuelve (tx_bytes, signature_b58)."""
    pub = ed25519_public_key(seed32)
    memo_prog = b58decode(MEMO_PROGRAM_ID)
    blockhash = b58decode(recent_blockhash_b58)
    memo_bytes = memo_text.encode("utf-8")[:500]

    # Message header: 1 signer, 0 readonly signed, 1 readonly unsigned (Memo program)
    header = bytes([1, 0, 1])
    # Account keys: [0]=payer/signer, [1]=Memo program
    acct_keys = encode_compact_u16(2) + pub + memo_prog
    # 1 Instruction: program_id_index=1, accounts=[0] (signer), data=memo_bytes
    ix = (
        bytes([1])
        + encode_compact_u16(1)
        + bytes([0])
        + encode_compact_u16(len(memo_bytes))
        + memo_bytes
    )
    instructions = encode_compact_u16(1) + ix
    message = header + acct_keys + blockhash + instructions

    sig = ed25519_sign(seed32, message)
    tx_bytes = encode_compact_u16(1) + sig + message
    return tx_bytes, b58encode(sig)


class ClienteSolana:
    """Administra la wallet local de la R36 Ultra y publica memos inmutables en Solana."""

    TIMEOUT_SEC = 8.0

    def __init__(self, base_dir: str, seguridad: GestorSeguridad) -> None:
        self.base_dir = base_dir
        self.seguridad = seguridad
        self.keypair_path = os.path.join(base_dir, "solana_keypair.json")
        self._seed32: bytes = self._load_or_create_seed()
        self.pubkey_b58: str = b58encode(ed25519_public_key(self._seed32))
        self.last_status: str = "Listo"
        self.last_tx: str = ""

    def _load_or_create_seed(self) -> bytes:
        if os.path.exists(self.keypair_path):
            try:
                with open(self.keypair_path, "r", encoding="utf-8") as fh:
                    arr = json.load(fh)
                if isinstance(arr, list) and len(arr) >= 32:
                    return bytes(int(x) & 0xFF for x in arr[:32])
            except Exception:
                pass
        seed = secrets.token_bytes(32)
        pub = ed25519_public_key(seed)
        full64 = list(seed + pub)
        try:
            with open(self.keypair_path, "w", encoding="utf-8") as fh:
                json.dump(full64, fh)
            os.chmod(self.keypair_path, 0o600)
        except Exception:
            pass
        return seed

    @property
    def cluster(self) -> str:
        c = str(self.seguridad.cfg.get("solana_cluster", "devnet")).strip().lower()
        return c if c in RPC_BY_CLUSTER else "devnet"

    @property
    def rpc_url(self) -> str:
        custom = str(self.seguridad.cfg.get("solana_rpc_url", "")).strip()
        return custom or RPC_BY_CLUSTER[self.cluster]

    def explorer_url(self, tx_sig: str) -> str:
        if self.cluster == "mainnet-beta":
            return f"https://explorer.solana.com/tx/{tx_sig}"
        return f"https://explorer.solana.com/tx/{tx_sig}?cluster={self.cluster}"

    def _rpc(self, method: str, params: list) -> dict:
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode("utf-8")
        req = urllib.request.Request(
            self.rpc_url,
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": "Canguro2026-R36/2.0"},
        )
        with urllib.request.urlopen(req, timeout=self.TIMEOUT_SEC) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def format_memo_payload(self, student_short: str, res: ResultadoExamen, tel: TelemetriaExamen) -> str:
        return (
            f"CANGURO26|v1|{student_short}|{res.level_id}|{res.mode}|"
            f"{res.score:.2f}/{res.max_score:.0f}|{res.medal_id}|"
            f"t{int(res.elapsed_sec)}s|fast{tel.fast_answers}|att{tel.attempt_num}|"
            f"{tel.honesty_status}|cang+{tel.cang_earned}|{tel.seal_code}"
        )

    def publicar_memo_sync(self, memo_text: str) -> Tuple[bool, str, str]:
        """Publica un Memo en Solana y devuelve (ok, tx_sig_o_error, explorer_url)."""
        try:
            # 1. Revisar balance; en devnet pedir airdrop gratis si está en 0
            bal_res = self._rpc("getBalance", [self.pubkey_b58])
            lamports = int(bal_res.get("result", {}).get("value", 0))
            if lamports < 10_000:
                if self.cluster == "devnet":
                    self._rpc("requestAirdrop", [self.pubkey_b58, 1_000_000_000])
                    # Esperar breve confirmación de devnet
                    import time
                    for _ in range(6):
                        time.sleep(1.5)
                        b2 = self._rpc("getBalance", [self.pubkey_b58])
                        if int(b2.get("result", {}).get("value", 0)) >= 10_000:
                            break
                else:
                    return False, f"Sin saldo SOL en {self.pubkey_b58[:10]}...", ""

            # 2. Obtener blockhash reciente
            bh_res = self._rpc("getLatestBlockhash", [{"commitment": "confirmed"}])
            bh = bh_res["result"]["value"]["blockhash"]

            # 3. Construir y firmar transacción SPL Memo
            tx_bytes, sig_b58 = build_signed_memo_tx(self._seed32, bh, memo_text)
            tx_b64 = base64.b64encode(tx_bytes).decode("ascii")

            # 4. Enviar a Solana RPC
            send_res = self._rpc("sendTransaction", [tx_b64, {"encoding": "base64", "preflightCommitment": "confirmed"}])
            if "error" in send_res:
                return False, str(send_res["error"].get("message", send_res["error"])), ""
            sig = str(send_res.get("result", sig_b58))
            url = self.explorer_url(sig)
            self.last_tx = sig
            self.last_status = f"On-chain ✓ ({sig[:8]}...)"
            return True, sig, url
        except Exception as exc:
            self.last_status = f"Error RPC: {str(exc)[:36]}"
            return False, str(exc), ""

    def publicar_resultado_async(
        self,
        student_short: str,
        res: ResultadoExamen,
        tel: TelemetriaExamen,
        on_done: Optional[Callable[[bool, str, str], None]] = None,
    ) -> None:
        if not bool(self.seguridad.cfg.get("solana_enabled", False)):
            if on_done:
                on_done(False, "Solana desactivado", "")
            return
        memo = self.format_memo_payload(student_short, res, tel)

        def _worker() -> None:
            ok, sig, url = self.publicar_memo_sync(memo)
            if ok:
                tel.solana_tx = sig
                tel.solana_url = url
                self.seguridad.actualizar_solana_en_auditoria(tel.attempt_id, sig)
            if on_done:
                on_done(ok, sig, url)

        threading.Thread(target=_worker, daemon=True).start()
