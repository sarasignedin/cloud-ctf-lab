#!/usr/bin/env python3
"""
SPOILER: Stage 1 solver against a raw binary on disk.

    python3 -I solutions/extract_keys.py challenge/build/pk-updater
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keyhunt import guess_secrets, hunt  # noqa: E402


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: extract_keys.py <binary>")
    with open(sys.argv[1], "rb") as f:
        data = f.read()

    findings = hunt(data)
    if not findings:
        print("no obfuscated AWS key IDs found")
        return 1

    for f in findings:
        print(f"[+] access key id {f['access_key_id']} at file offset 0x{f['offset']:x}"
              f"  (xor key {f['xor_key']})")
        for off, text in f["secret_fragments"]:
            print(f"    fragment at 0x{off:x}: {text}")
        print("    candidate secrets (check the order in the decompiler):")
        for s in guess_secrets(f["secret_fragments"]):
            print(f"      {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
