#!/usr/bin/env python3
"""
SPOILER: Stage 1 solver, headless, through PyGhidra.

Loads the binary into a throwaway Ghidra project, walks every initialized
memory block, runs the known-plaintext key hunt, and labels what it finds
so you can open the project in the GUI afterwards and see the annotations.

    pip install pyghidra
    export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.x_PUBLIC
    python3 -I solutions/pyghidra_solve.py challenge/build/pk-updater

Written against the pyghidra package that ships with Ghidra 11.3+.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keyhunt import guess_secrets, hunt  # noqa: E402


def block_bytes(block):
    import jpype
    size = int(block.getSize())
    buf = jpype.JArray(jpype.JByte)(size)
    block.getBytes(block.getStart(), buf)
    return bytes((b & 0xFF) for b in buf)


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: pyghidra_solve.py <binary>")
    binary = os.path.abspath(sys.argv[1])

    import pyghidra
    pyghidra.start()

    project_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ghidra", "projects")
    os.makedirs(project_dir, exist_ok=True)

    with pyghidra.open_program(binary, project_location=project_dir,
                               project_name="solver", analyze=True) as flat:
        program = flat.getCurrentProgram()
        mem = program.getMemory()
        hits = 0
        for block in mem.getBlocks():
            if not block.isInitialized():
                continue
            data = block_bytes(block)
            for f in hunt(data):
                hits += 1
                addr = block.getStart().add(f["offset"])
                print(f"[+] {block.getName()} {addr}: {f['access_key_id']} (xor key {f['xor_key']})")
                flat.createLabel(addr, "ENC_AKID_recovered", True)
                flat.setPlateComment(addr, f"XOR key {f['xor_key']} -> {f['access_key_id']}")
                for off, text in f["secret_fragments"]:
                    a = block.getStart().add(off)
                    print(f"    {a}: {text}")
                    flat.setEOLComment(a, f"decodes to {text}")
                for s in guess_secrets(f["secret_fragments"]):
                    print(f"    candidate secret: {s}")
        if not hits:
            print("no obfuscated AWS key IDs found")
            return 1
    print(f"annotations saved in {os.path.abspath(project_dir)}/solver.gpr")
    return 0


if __name__ == "__main__":
    sys.exit(main())
