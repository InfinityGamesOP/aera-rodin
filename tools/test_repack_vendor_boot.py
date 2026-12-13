import stat
import unittest

from repack_vendor_boot import merge_newc, parse_newc


def newc_archive(entries):
    output = bytearray()
    for ino, mode, name, contents in entries:
        name = name.encode("utf-8")
        fields = [ino, mode, 0, 0, 1, 0, len(contents), 0, 0, 0, 0,
                  len(name) + 1, 0]
        output.extend(b"070701")
        output.extend("".join("%08x" % value for value in fields).encode("ascii"))
        output.extend(name + b"\0")
        output.extend(b"\0" * ((-len(output)) & 3))
        output.extend(contents)
        output.extend(b"\0" * ((-len(output)) & 3))

    fields = [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, len(b"TRAILER!!!") + 1, 0]
    output.extend(b"070701")
    output.extend("".join("%08x" % value for value in fields).encode("ascii"))
    output.extend(b"TRAILER!!!\0")
    output.extend(b"\0" * ((-len(output)) & 3))
    return bytes(output)


def entries_by_name(archive):
    return {entry[2].decode("utf-8"): entry for entry in parse_newc(archive)}


class MergeRecoveryCpioTests(unittest.TestCase):
    def test_keeps_stock_device_files_and_prefers_aera_overrides(self):
        stock = newc_archive([
            (1, stat.S_IFDIR | 0o755, "first_stage_ramdisk", b""),
            (2, stat.S_IFREG | 0o644, "first_stage_ramdisk/fstab.emmc", b"stock fstab"),
            (3, stat.S_IFREG | 0o644, "prop.default", b"stock properties"),
        ])
        built = newc_archive([
            (1, stat.S_IFDIR | 0o755, "first_stage_ramdisk", b""),
            (2, stat.S_IFREG | 0o644, "AERA/init", b"AERA init"),
            (3, stat.S_IFREG | 0o644, "prop.default", b"AERA properties"),
        ])

        result = entries_by_name(merge_newc(stock, built))

        self.assertEqual(result["first_stage_ramdisk/fstab.emmc"][3], b"stock fstab")
        self.assertEqual(result["AERA/init"][3], b"AERA init")
        self.assertEqual(result["prop.default"][3], b"AERA properties")

    def test_replaces_stock_directory_children_when_aera_supplies_a_file(self):
        stock = newc_archive([
            (1, stat.S_IFDIR | 0o755, "config", b""),
            (2, stat.S_IFREG | 0o644, "config/old.conf", b"stock"),
        ])
        built = newc_archive([
            (1, stat.S_IFREG | 0o755, "config", b"AERA config"),
        ])

        result = entries_by_name(merge_newc(stock, built))

        self.assertIn("config", result)
        self.assertNotIn("config/old.conf", result)

    def test_replaces_stock_file_ancestor_when_aera_supplies_a_directory(self):
        stock = newc_archive([
            (1, stat.S_IFREG | 0o644, "config", b"stock config"),
        ])
        built = newc_archive([
            (1, stat.S_IFDIR | 0o755, "config", b""),
            (2, stat.S_IFREG | 0o644, "config/new.conf", b"AERA config"),
        ])

        result = entries_by_name(merge_newc(stock, built))

        self.assertTrue(stat.S_ISDIR(result["config"][1][1]))
        self.assertEqual(result["config/new.conf"][3], b"AERA config")

    def test_assigns_distinct_inodes_to_stock_and_built_entries(self):
        stock = newc_archive([(1, stat.S_IFREG | 0o644, "stock", b"stock")])
        built = newc_archive([(1, stat.S_IFREG | 0o644, "AERA", b"AERA")])

        result = entries_by_name(merge_newc(stock, built))

        self.assertNotEqual(result["stock"][1][0], result["AERA"][1][0])


if __name__ == "__main__":
    unittest.main()
