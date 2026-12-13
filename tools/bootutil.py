#!/usr/bin/env python3
"""Wspólne funkcje: rozpakowanie vendor_boot (unpack_bootimg.py) i parsowanie argumentów mkbootimg."""
import os
import re
import shlex
import subprocess
import sys


def unpack(mkdir, img, out):
    """Rozpakowuje obraz i zwraca listę tokenów argumentów mkbootimg."""
    os.makedirs(out, exist_ok=True)
    res = subprocess.run(
        [sys.executable, os.path.join(mkdir, "unpack_bootimg.py"),
         "--boot_img", os.path.abspath(img), "--out", os.path.abspath(out),
         "--format=mkbootimg"],
        check=True, capture_output=True, text=True)
    return shlex.split(res.stdout)


def parse(tokens):
    """Zwraca (globalne_argumenty, fragmenty_ramdysku).

    Fragment: {'attrs': [...flagi typ/nazwa/board_id...], 'file': ścieżka, 'single': bool}
    Atrybuty poprzedzają flagę --vendor_ramdisk_fragment (tak działa mkbootimg.py).
    """
    glob, frags, pending = [], [], []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in ("--ramdisk_type", "--ramdisk_name") or re.fullmatch(r"--board_id\d+", t):
            pending += [t, tokens[i + 1]]
            i += 2
        elif t == "--vendor_ramdisk_fragment":
            frags.append({"attrs": pending, "file": tokens[i + 1], "single": False})
            pending = []
            i += 2
        elif t == "--vendor_ramdisk":
            frags.append({"attrs": [], "file": tokens[i + 1], "single": True})
            i += 2
        elif t.startswith("--") and i + 1 < len(tokens) and not tokens[i + 1].startswith("--"):
            glob += [t, tokens[i + 1]]
            i += 2
        else:
            glob.append(t)
            i += 1
    return glob, frags


def ftype(frag):
    a = frag["attrs"]
    for i in range(0, len(a) - 1, 2):
        if a[i] == "--ramdisk_type":
            v = a[i + 1].upper()
            return {"2": "RECOVERY", "1": "PLATFORM", "3": "DLKM", "0": "NONE"}.get(v, v)
    return None


def comp_of(path):
    with open(path, "rb") as f:
        m = f.read(4)
    if m[:2] == b"\x1f\x8b":
        return "gzip"
    if m == b"\x02\x21\x4c\x18":
        return "lz4_legacy"
    if m == b"\x04\x22\x4d\x18":
        return "lz4_frame"
    return "raw"


def _dec_cmd(path):
    c = comp_of(path)
    if c == "gzip":
        return ["gzip", "-dc", path]
    if c.startswith("lz4"):
        return ["lz4", "-dc", path]
    return ["cat", path]


def read_decompressed(path):
    return subprocess.run(_dec_cmd(path), check=True, capture_output=True).stdout


def extract_cpio(path, dest):
    """Rozpakowuje fragment (cpio) do katalogu; błędy węzłów urządzeń są ignorowane."""
    os.makedirs(dest, exist_ok=True)
    data = read_decompressed(path)
    subprocess.run(["cpio", "-idm", "--no-absolute-filenames", "--quiet"],
                   input=data, cwd=dest, check=False, capture_output=True)


def compress(src, dst, comp):
    with open(dst, "wb") as out:
        if comp == "gzip":
            subprocess.run(["gzip", "-9", "-c", src], check=True, stdout=out)
        elif comp == "lz4_legacy":
            subprocess.run(["lz4", "-l", "-9", "-c", src], check=True, stdout=out)
        elif comp == "lz4_frame":
            subprocess.run(["lz4", "-9", "-c", src], check=True, stdout=out)
        else:
            with open(src, "rb") as s:
                out.write(s.read())
