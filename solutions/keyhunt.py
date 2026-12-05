"""
keyhunt: recover repeating-XOR-obfuscated AWS keys from raw bytes.

SPOILER for Stage 1. Try Ghidra (by hand, then with pyghidra-mcp) first.

Technique: known-plaintext attack. Every AWS access key ID starts with
"AKIA" (long-term) or "ASIA" (temporary). XOR the bytes at each offset with
that prefix to get a candidate 4-byte key, decode 20 bytes, and keep the
ones that look like a key ID. With the key in hand, decode the whole
buffer at all four phases and pull out long runs of secret-key characters.

Pure Python, no Ghidra needed, so the same code runs in:
  - solutions/extract_keys.py   (raw file on disk)
  - solutions/pyghidra_solve.py (headless PyGhidra, reads program memory)
"""
import re

AKID_RE = re.compile(rb"^(AKIA|ASIA)[A-Z0-9]{16}$")
SECRET_CHARS = set(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789/+")
PREFIXES = (b"AKIA", b"ASIA")


def _xor(chunk, key, phase=0):
    return bytes(b ^ key[(i + phase) % 4] for i, b in enumerate(chunk))


def find_key_ids(data):
    """Yield (offset, xor_key, access_key_id) for every hit."""
    seen = set()
    for off in range(len(data) - 20 + 1):
        chunk = data[off:off + 20]
        # Obfuscated key material has no NUL bytes. Padding and zeroed
        # sections do, and XOR'ing zeros with "AKIA" would otherwise
        # "decode" to AKIAAKIAAKIA... everywhere.
        if 0 in chunk:
            continue
        head = chunk[:4]
        for prefix in PREFIXES:
            key = bytes(a ^ b for a, b in zip(head, prefix))
            if 0 in key:
                continue  # plaintext, not obfuscated
            dec = _xor(chunk, key)
            if AKID_RE.match(dec) and (off, key) not in seen:
                seen.add((off, key))
                yield off, key, dec.decode()


def find_secret_runs(data, key, min_len=16):
    """Decode at every phase; return (offset, text) runs of secret chars."""
    runs = []
    for phase in range(4):
        dec = bytes(b ^ key[(i - phase) % 4] for i, b in enumerate(data))
        start = None
        src = data + b"\x00"
        for i, ch in enumerate(dec + b"\x00"):
            if ch in SECRET_CHARS and src[i] != 0:
                if start is None:
                    start = i
            else:
                if start is not None and i - start >= min_len:
                    # only keep runs that begin on this phase's alignment
                    if (start - phase) % 4 == 0:
                        runs.append((start, dec[start:i].decode()))
                start = None
    # drop exact duplicates, keep order by offset
    uniq = {}
    for off, text in runs:
        uniq.setdefault((off, text), None)
    return sorted(uniq.keys())


def hunt(data):
    """Return a list of findings dicts. Empty list if nothing found."""
    findings = []
    for off, key, akid in find_key_ids(data):
        runs = [(o, t) for o, t in find_secret_runs(data, key) if akid not in t]
        findings.append({"offset": off, "xor_key": key.hex(), "access_key_id": akid,
                         "secret_fragments": runs})
    return findings


def guess_secrets(fragments):
    """Pair 20-char fragments both ways; the binary tells you the real order."""
    parts = [t for _, t in fragments if len(t) == 20]
    whole = [t for _, t in fragments if len(t) == 40]
    out = list(whole)
    for a in parts:
        for b in parts:
            if a != b:
                out.append(a + b)
    return out
