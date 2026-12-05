# Recover the XOR-obfuscated AWS key from pk-updater (SPOILER: Stage 1).
# Run from Ghidra's Script Manager. Needs Ghidra 11.3+ with PyGhidra
# (launch Ghidra with support/pyghidraRun, or ghidraRun on 12.x).
# @author cloud-ctf-lab
# @category CloudCTF
# @runtime PyGhidra

import os
import sys

import jpype

# make solutions/keyhunt.py importable when the script lives in the repo
_here = os.path.dirname(os.path.abspath(getSourceFile().getAbsolutePath()))  # noqa: F821
for candidate in (_here, os.path.dirname(_here)):
    if os.path.exists(os.path.join(candidate, "keyhunt.py")):
        sys.path.insert(0, candidate)

from keyhunt import guess_secrets, hunt  # noqa: E402

program = currentProgram  # noqa: F821
found = 0
for block in program.getMemory().getBlocks():
    if not block.isInitialized():
        continue
    size = int(block.getSize())
    buf = jpype.JArray(jpype.JByte)(size)
    block.getBytes(block.getStart(), buf)
    data = bytes((b & 0xFF) for b in buf)

    for f in hunt(data):
        found += 1
        addr = block.getStart().add(f["offset"])
        createLabel(addr, "ENC_AKID_recovered", True)  # noqa: F821
        setPlateComment(addr, "XOR key %s -> %s" % (f["xor_key"], f["access_key_id"]))  # noqa: F821
        print("[+] %s  %s  xor=%s" % (addr, f["access_key_id"], f["xor_key"]))
        for off, text in f["secret_fragments"]:
            a = block.getStart().add(off)
            setEOLComment(a, "decodes to " + text)  # noqa: F821
            print("    %s  %s" % (a, text))
        for s in guess_secrets(f["secret_fragments"]):
            print("    candidate secret: " + s)

if not found:
    print("No obfuscated AWS key IDs found.")
