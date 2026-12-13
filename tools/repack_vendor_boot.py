#!/usr/bin/env python3
"""Składa finalny vendor_boot.img: STOCKOWY obraz, w którym fragment RECOVERY
został zastąpiony recovery zbudowanym przez AERA (+ moduły/firmware ze stockowego recovery).
Fragmenty PLATFORM/DLKM i DTB pozostają stockowe, więc zwykły start Androida nie jest ruszany.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bootutil import (comp_of, compress, extract_cpio, ftype, parse,  # noqa: E402
                      read_decompressed, unpack)

KEEP = ["lib/modules", "lib/firmware", "vendor/lib/modules", "vendor/lib/firmware", "vendor/firmware"]
DROP_FLAGS = {"--vendor_boot", "--out", "--output", "-o"}


def die(msg):
    sys.exit("[repack] BŁĄD: " + msg)


def build_overlay_cpio(stock_rec, td):
    stage = os.path.join(td, "stock_rec")
    extract_cpio(stock_rec, stage)
    overlay = os.path.join(td, "overlay")
    os.makedirs(overlay)
    n = 0
    for rel in KEEP:
        src = os.path.join(stage, rel)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(overlay, rel), dirs_exist_ok=True, symlinks=True)
            n += 1
    if not n:
        print("[repack] stockowy recovery nie ma modułów/firmware do przeniesienia")
        return b""
    files = subprocess.run(["find", ".", "-mindepth", "1", "-print0"], cwd=overlay,
                           check=True, capture_output=True).stdout
    for opts in (["-R", "0:0"], []):
        res = subprocess.run(["cpio", "-o", "-H", "newc", "--null", "--quiet"] + opts,
                             input=files, cwd=overlay, capture_output=True)
        if res.returncode == 0:
            print("[repack] przeniesiono ze stockowego recovery: %d katalog(i) modułów/firmware" % n)
            return res.stdout
    die("nie udało się utworzyć cpio z modułami: " + res.stderr.decode(errors="ignore"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stock", required=True)
    ap.add_argument("--built", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mkbootimg", required=True)
    a = ap.parse_args()

    with tempfile.TemporaryDirectory() as td:
        st = unpack(a.mkbootimg, a.stock, os.path.join(td, "stock"))
        bt = unpack(a.mkbootimg, a.built, os.path.join(td, "built"))
        print("[repack] stock :", " ".join(st))
        print("[repack] zbudowany:", " ".join(bt))
        sg, sf = parse(st)
        _, bf = parse(bt)

        built_rec = [f for f in bf if ftype(f) == "RECOVERY"]
        if not built_rec:
            die("w zbudowanym obrazie nie ma fragmentu RECOVERY "
                "(sprawdź BOARD_INCLUDE_RECOVERY_RAMDISK_IN_VENDOR_BOOT w BoardConfig.mk)")
        if not sf:
            die("stockowy vendor_boot nie ma ramdysków")
        if len(sf) == 1 and sf[0]["single"]:
            die("stockowy vendor_boot ma jeden ramdysk bez tablicy fragmentów - "
                "nie da się bezpiecznie podmienić recovery (zgłoś to, dostosuję skrypt)")

        stock_rec = [f for f in sf if ftype(f) == "RECOVERY"]
        comp = comp_of(stock_rec[0]["file"] if stock_rec else sf[0]["file"])
        print("[repack] kompresja stockowych ramdysków:", comp)

        merged = os.path.join(td, "merged.cpio")
        with open(merged, "wb") as m:
            m.write(read_decompressed(built_rec[0]["file"]))
            if stock_rec:
                m.write(build_overlay_cpio(stock_rec[0]["file"], td))
        merged_c = os.path.join(td, "merged.img")
        compress(merged, merged_c, comp)

        if stock_rec:
            stock_rec[0]["file"] = merged_c
        else:
            sf.append({"attrs": ["--ramdisk_type", "RECOVERY", "--ramdisk_name", "recovery"],
                       "file": merged_c, "single": False})
            print("[repack] stock nie miał fragmentu RECOVERY - dodano nowy")

        # globalne argumenty bez flag wyjścia
        g, i = [], 0
        while i < len(sg):
            if sg[i] in DROP_FLAGS:
                i += 2
            else:
                g.append(sg[i])
                i += 1

        cmd = [sys.executable, os.path.join(a.mkbootimg, "mkbootimg.py")] + g
        for f in sf:
            cmd += f["attrs"] + ["--vendor_ramdisk_fragment", f["file"]]
        cmd += ["--vendor_boot", os.path.abspath(a.out)]
        print("[repack] uruchamiam mkbootimg")
        subprocess.run(cmd, check=True)

    ssize, osize = os.path.getsize(a.stock), os.path.getsize(a.out)
    print("[repack] rozmiar: wynik=%d B, partycja(stock)=%d B" % (osize, ssize))
    if osize > ssize:
        die("obraz (%d B) jest większy niż partycja vendor_boot (%d B)" % (osize, ssize))


if __name__ == "__main__":
    main()
