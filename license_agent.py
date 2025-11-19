#!/usr/bin/env python3

import sys
import json
import time
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.exceptions import InvalidSignature
import hashlib

def load_public_key(path: Path):
    pem = path.read_bytes()
    return serialization.load_pem_public_key(pem)

def verify_signature(public_key, data_bytes: bytes, sig_path: Path):
    sig = sig_path.read_bytes()
    try:
        public_key.verify(sig, data_bytes, ec.ECDSA(hashes.SHA256()))
        return True
    except InvalidSignature:
        return False

def parse_license(path: Path):
    j = json.loads(path.read_text())
    return j

def is_expired(expiry_str: str):
    try:
        from datetime import datetime, timezone
        t = datetime.fromisoformat(expiry_str.replace("Z", "+00:00"))
        return t <= datetime.now(tz=timezone.utc)
    except Exception:
        return True

def read_local_fingerprint():
    # Prefer mounted /etc/machine-id equivalent at /etc/machine-id or /tmp/machine-id-demo
    candidates = [Path("/etc/machine-id"), Path("/tmp/machine-id-demo"), Path("/.dockerenv")]
    for c in candidates:
        if c.exists():
            try:
                return c.read_text().strip()
            except:
                pass
    # fallback to hostname
    import socket
    return socket.gethostname()

def check_product_hash(product_path: Path, sha_file: Path):
    if not (product_path.exists() and sha_file.exists()):
        # If missing, we skip the hash check (but you may enforce)
        return True, None, None
    current = hashlib.sha256(product_path.read_bytes()).hexdigest()
    expected = sha_file.read_text().strip().split()[0]
    return current == expected, current, expected

def main():
    if len(sys.argv) < 3 or sys.argv[1] != "validate":
        print("Usage: license_agent.py validate /path/to/license.json")
        sys.exit(2)
    license_path = Path(sys.argv[2])
    sig_path = license_path.with_suffix(license_path.suffix + ".sig")
    public_key_path = Path("/app/public_key.pem")
    if not (license_path.exists() and sig_path.exists() and public_key_path.exists()):
        print("Missing license, signature, or public key", file=sys.stderr)
        sys.exit(3)
    public_key = load_public_key(public_key_path)
    data_bytes = license_path.read_bytes()
    if not verify_signature(public_key, data_bytes, sig_path):
        print("Signature verification failed", file=sys.stderr)
        sys.exit(4)
    lic = parse_license(license_path)
    expiry = lic.get("expiry")
    if not expiry:
        print("Expiry not found in license", file=sys.stderr)
        sys.exit(5)
    if is_expired(expiry):
        print("License expired", file=sys.stderr)
        sys.exit(6)
    required_fp = lic.get("fingerprint")
    local_fp = read_local_fingerprint()
    if required_fp != local_fp:
        print(f"Fingerprint mismatch: expected={required_fp} local={local_fp}", file=sys.stderr)
        sys.exit(7)
    ok, cur, exp = check_product_hash(Path("/app/product-service"), Path("/app/product.sha256"))
    if not ok:
        print(f"Binary hash mismatch! expected={exp} got={cur}", file=sys.stderr)
        sys.exit(8)
    # all checks passed
    print("OK")
    sys.exit(0)

if __name__ == "__main__":
    main()