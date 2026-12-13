#!/usr/bin/env python3
"""Czyta STOCKOWY vendor_boot.img i generuje dla drzewa rodin:
 - generated/BoardConfig.stock.mk  (rozmiar partycji vendor_boot)
 - recovery/root/system/etc/recovery.fstab (z flagami szyfrowania ze stocka)
"""
import argparse
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bootutil import extract_cpio, parse, unpack  # noqa: E402

FSTAB = """# AERA rodin - recovery.fstab (format TWRP/AERA)
# mount point   fstype  device                        flags
/system_root    ext4    system                        flags=display="System";logical;slotselect
/system_root    erofs   system                        flags=display="System";logical;slotselect
/system_ext     ext4    system_ext                    flags=display="System_Ext";logical;slotselect
/system_ext     erofs   system_ext                    flags=display="System_Ext";logical;slotselect
/product        ext4    product                       flags=display="Product";logical;slotselect
/product        erofs   product                       flags=display="Product";logical;slotselect
/vendor         ext4    vendor                        flags=display="Vendor";logical;slotselect
/vendor         erofs   vendor                        flags=display="Vendor";logical;slotselect
/odm            ext4    odm                           flags=display="ODM";logical;slotselect
/odm            erofs   odm                           flags=display="ODM";logical;slotselect
/vendor_dlkm    ext4    vendor_dlkm                   flags=display="Vendor_DLKM";logical;slotselect
/vendor_dlkm    erofs   vendor_dlkm                   flags=display="Vendor_DLKM";logical;slotselect
/odm_dlkm       ext4    odm_dlkm                      flags=display="ODM_DLKM";logical;slotselect
/odm_dlkm       erofs   odm_dlkm                      flags=display="ODM_DLKM";logical;slotselect

/boot           emmc    /dev/block/by-name/boot        flags=display="Boot";backup=1;flashimg=1;slotselect
/vendor_boot    emmc    /dev/block/by-name/vendor_boot flags=display="Vendor_Boot";backup=1;flashimg=1;slotselect
/dtbo           emmc    /dev/block/by-name/dtbo        flags=display="DTBO";backup=1;flashimg=1;slotselect
/vbmeta         emmc    /dev/block/by-name/vbmeta      flags=display="VBMeta";backup=1;flashimg=1;slotselect
/super          emmc    /dev/block/by-name/super       flags=display="Super";backup=1;flashimg=1

/metadata       ext4    /dev/block/by-name/metadata    flags=display="Metadata"
/data           f2fs    /dev/block/by-name/userdata    flags=@DATA_FLAGS@
/misc           emmc    /dev/block/by-name/misc

/external_sd    auto    /dev/block/mmcblk1p1           /dev/block/mmcblk1 flags=display="MicroSD";storage;wipeingui;removable
/usbotg         auto    /dev/block/sda1                /dev/block/sda     flags=display="USB-OTG";storage;wipeingui;removable
"""

DEFAULT_FE = "aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized"
DEFAULT_KD = "/metadata/vold/metadata_encryption"


def render_fstab(fe=None, kd=None, me=None):
    parts = ["fileencryption=" + (fe or DEFAULT_FE), "keydirectory=" + (kd or DEFAULT_KD)]
    if me:
        parts.append("metadata_encryption=" + me)
    return FSTAB.replace("@DATA_FLAGS@", ",".join(parts))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stock", required=True)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--mkbootimg", required=True)
    a = ap.parse_args()

    gen = os.path.join(a.tree, "generated")
    os.makedirs(gen, exist_ok=True)
    size = os.path.getsize(a.stock)

    with tempfile.TemporaryDirectory() as td:
        tokens = unpack(a.mkbootimg, a.stock, os.path.join(td, "u"))
        print("[prepare] argumenty mkbootimg ze stocka:", " ".join(tokens))
        _, frags = parse(tokens)
        if not frags:
            sys.exit("[prepare] BŁĄD: nie znaleziono ramdysków w stockowym vendor_boot")
        stage = os.path.join(td, "stage")
        for f in frags:
            extract_cpio(f["file"], stage)
        fstab_text = ""
        for root, _, files in os.walk(stage):
            for n in sorted(files):
                if n.startswith("fstab."):
                    with open(os.path.join(root, n), errors="ignore") as fh:
                        fstab_text += fh.read() + "\n"

    data_line = next((l for l in fstab_text.splitlines()
                      if re.search(r"\s/data\s", l) and not l.lstrip().startswith("#")), "")

    def pick(key):
        m = re.search(r"(?<![\w])" + key + r"=([^,\s]+)", data_line)
        return m.group(1) if m else None

    fe, kd, me = pick("fileencryption"), pick("keydirectory"), pick("metadata_encryption")
    print("[prepare] szyfrowanie ze stocka: fileencryption=%s keydirectory=%s metadata_encryption=%s"
          % (fe, kd, me))
    if not fe:
        print("[prepare] UWAGA: brak fstab ze stocka lub brak linii /data - użyto domyślnych flag")

    with open(os.path.join(gen, "BoardConfig.stock.mk"), "w") as f:
        f.write("# generowane przez tools/prepare_stock.py\n")
        f.write("BOARD_VENDOR_BOOTIMAGE_PARTITION_SIZE := %d\n" % size)

    fstab_path = os.path.join(a.tree, "recovery/root/system/etc/recovery.fstab")
    os.makedirs(os.path.dirname(fstab_path), exist_ok=True)
    with open(fstab_path, "w") as f:
        f.write(render_fstab(fe, kd, me))
    print("[prepare] gotowe: rozmiar vendor_boot = %d B" % size)


if __name__ == "__main__":
    main()
