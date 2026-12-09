#!/usr/bin/env python3
"""Apply the reviewed, no-logic VHDL subtype bridge required by strict GHDL analysis."""
from __future__ import annotations
import hashlib
import sys
from pathlib import Path

EXPECTED_INPUT = "a5e1c4c9b606b03d226444439d996aebd35f6897115a3c46ff718de4b2bd3dbf"
EXPECTED_OUTPUT = "b2deaff79768ca017e964da6edc984c6a07d2f42add84b1a9c71769575ea449d"

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_display_mode_subtype.py <project>/rtl/lab5_top.vhd")

path = Path(sys.argv[1])
raw = path.read_bytes()
input_hash = hashlib.sha256(raw).hexdigest()
if input_hash != EXPECTED_INPUT:
    raise SystemExit(f"unexpected lab5_top input SHA-256: {input_hash}")

text = raw.decode("utf-8").replace("\r\n", "\n")
old_decl = "signal mode_value : natural range 0 to 3;"
new_decl = old_decl + "\n\tsignal display_mode : natural range 0 to 15;"
old_map = (
    "left_digit : entity work.seg7_decode\n"
    "\t\tport map (value => mode_value, segments => seg_left);"
)
new_map = (
    "display_mode <= mode_value;\n"
    "\tleft_digit : entity work.seg7_decode\n"
    "\t\tport map (value => display_mode, segments => seg_left);"
)

if text.count(old_decl) != 1 or "signal display_mode" in text:
    raise SystemExit("mode_value declaration no longer matches the reviewed source")
if text.count(old_map) != 1:
    raise SystemExit("left display decoder port map no longer matches the reviewed source")

text = text.replace(old_decl, new_decl, 1).replace(old_map, new_map, 1)
path.write_text(text, encoding="utf-8", newline="\n")
output_hash = hashlib.sha256(path.read_bytes()).hexdigest()
if output_hash != EXPECTED_OUTPUT:
    raise SystemExit(f"patched lab5_top SHA-256 mismatch: {output_hash}")

print(f"PATCH_DISPLAY_SUBTYPE_PASS {output_hash}")
