#!/usr/bin/env python3
"""Składa finalny vendor_boot.img: STOCKOWY obraz z połączonym fragmentem RECOVERY.
Fragmenty PLATFORM/DLKM i DTB pozostają stockowe, więc zwykły start Androida nie jest ruszany.
"""
import argparse
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bootutil import comp_of, compress, ftype, parse, read_decompressed, unpack  # noqa: E402

DROP_FLAGS = {"--vendor_boot", "--out", "--output", "-o"}
NEWC_MAGIC = (b"070701", b"070702")
NEWC_HEADER_SIZE = 110


def die(msg):
    sys.exit("[repack] BŁĄD: " + msg)


def parse_newc(data):
    """Read one or more concatenated newc archives without extracting device nodes."""
    entries = []
    offset = 0
    while offset < len(data):
        while offset < len(data) and data[offset] == 0:
            offset += 1
        if not data[offset:].strip(b"\0"):
            break
        if offset + NEWC_HEADER_SIZE > len(data):
            raise ValueError("truncated newc header")

        magic = data[offset:offset + 6]
        if magic not in NEWC_MAGIC:
            raise ValueError("unsupported recovery cpio format at byte %d" % offset)
        fields = [
            int(data[offset + 6 + i * 8:offset + 14 + i * 8], 16)
            for i in range(13)
        ]
        name_size = fields[11]
        file_size = fields[6]
        name_start = offset + NEWC_HEADER_SIZE
        name_end = name_start + name_size
        if name_size < 1 or name_end > len(data):
            raise ValueError("invalid newc filename size")
        name = data[name_start:name_end - 1]
        if data[name_end - 1] != 0:
            raise ValueError("unterminated newc filename")

        file_start = (name_end + 3) & ~3
        file_end = file_start + file_size
        if file_end > len(data):
            raise ValueError("truncated newc file data")
        entry = (magic, fields, name, data[file_start:file_end])
        offset = (file_end + 3) & ~3
        if name == b"TRAILER!!!":
            continue
        entries.append(entry)

    if not entries:
        raise ValueError("empty recovery cpio archive")
    return entries


def encode_newc(entries):
    """Write entries as one newc archive, preserving metadata and hardlinks."""
    output = bytearray()
    inode_maps = [{}, {}]
    next_inode = 1

    for source_index, source_entries in enumerate(entries):
        for magic, source_fields, name, contents in source_entries:
            fields = list(source_fields)
            inode_key = (fields[7], fields[8], fields[0])
            inode_map = inode_maps[source_index]
            if inode_key not in inode_map:
                inode_map[inode_key] = next_inode
                next_inode += 1
            fields[0] = inode_map[inode_key]
            fields[6] = len(contents)
            fields[11] = len(name) + 1
            fields[12] = 0

            output.extend(b"070701")
            output.extend("".join("%08x" % value for value in fields).encode("ascii"))
            output.extend(name)
            output.append(0)
            output.extend(b"\0" * ((-len(output)) & 3))
            output.extend(contents)
            output.extend(b"\0" * ((-len(output)) & 3))

    trailer = [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, len(b"TRAILER!!!") + 1, 0]
    output.extend(b"070701")
    output.extend("".join("%08x" % value for value in trailer).encode("ascii"))
    output.extend(b"TRAILER!!!\0")
    output.extend(b"\0" * ((-len(output)) & 3))
    output.extend(b"\0" * ((-len(output)) & 511))
    return bytes(output)


def is_newc_directory(entry):
    return (entry[1][1] & 0o170000) == 0o040000


def merge_newc(stock, built):
    """Keep stock recovery files while letting AERA override files it supplies."""
    stock_entries = parse_newc(stock)
    built_entries = parse_newc(built)
    merged = {}
    for entry in stock_entries:
        merged[entry[2]] = (0, entry)
    for entry in built_entries:
        name = entry[2]
        parts = name.rstrip(b"/").split(b"/")
        for index in range(1, len(parts)):
            ancestor = b"/".join(parts[:index])
            parent_entry = merged.get(ancestor)
            if parent_entry and not is_newc_directory(parent_entry[1]):
                del merged[ancestor]
        if not is_newc_directory(entry):
            for existing in list(merged):
                if existing.startswith(name.rstrip(b"/") + b"/"):
                    del merged[existing]
        merged[name] = (1, entry)

    sources = [[], []]
    for source_index, entry in merged.values():
        sources[source_index].append(entry)
    return encode_newc(sources)


def build_recovery_cpio(stock_rec, built_rec):
    return merge_newc(read_decompressed(stock_rec), read_decompressed(built_rec))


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
            if stock_rec:
                m.write(build_recovery_cpio(stock_rec[0]["file"], built_rec[0]["file"]))
                print("[repack] zachowano stockowe pliki recovery; pliki AERA mają pierwszeństwo")
            else:
                m.write(read_decompressed(built_rec[0]["file"]))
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
