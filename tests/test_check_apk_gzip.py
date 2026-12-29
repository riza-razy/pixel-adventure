import gzip
import io
import tarfile
import unittest

from tools.check_apk import extract_elf, inspect_elf


def make_elf(alignment=16384):
    """Build a minimal ELF64 ARM64 image with one PT_LOAD segment."""
    data = bytearray(120)

    data[:6] = b"\x7fELF\x02\x01"
    data[16:18] = b"\x03\x00"
    data[18:20] = (183).to_bytes(2, "little")
    data[32:40] = (64).to_bytes(8, "little")
    data[52:54] = (64).to_bytes(2, "little")
    data[54:56] = (56).to_bytes(2, "little")
    data[56:58] = (1).to_bytes(2, "little")

    data[64:68] = (1).to_bytes(4, "little")
    data[112:120] = alignment.to_bytes(8, "little")

    return bytes(data)


def make_tar(files):
    buffer = io.BytesIO()

    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for name, content in files:
            info = tarfile.TarInfo(name)
            info.size = len(content)
            archive.addfile(info, io.BytesIO(content))

    return buffer.getvalue()


class TestGzipExtraction(unittest.TestCase):

    def test_raw_elf(self):
        elf = make_elf()
        result = list(extract_elf(elf, "libtest.so"))

        self.assertEqual(len(result), 1)
        self.assertEqual(inspect_elf(result[0][1]), 16384)

    def test_gzip_compressed_elf(self):
        elf = make_elf()
        compressed = gzip.compress(elf)

        result = list(extract_elf(compressed, "libtest.so"))

        self.assertEqual(len(result), 1)
        self.assertEqual(inspect_elf(result[0][1]), 16384)

    def test_gzip_compressed_tar(self):
        elf = make_elf()
        archive = make_tar([
            ("libinside.so", elf),
            ("data.bin", b"ordinary data"),
        ])

        compressed = gzip.compress(archive)
        result = list(extract_elf(compressed, "bundle.so"))

        self.assertEqual(len(result), 1)
        self.assertEqual(inspect_elf(result[0][1]), 16384)

    def test_plain_tar(self):
        elf = make_elf()
        archive = make_tar([("libinside.so", elf)])

        result = list(extract_elf(archive, "bundle.tar"))

        self.assertEqual(len(result), 1)

    def test_nested_gzip_tar(self):
        elf = make_elf()
        inner = gzip.compress(elf)
        archive = make_tar([("libinside.so", inner)])
        outer = gzip.compress(archive)

        result = list(extract_elf(outer, "bundle.tar.gz"))

        self.assertEqual(len(result), 1)
        self.assertEqual(inspect_elf(result[0][1]), 16384)

    def test_truncated_gzip_fails(self):
        with self.assertRaisesRegex(ValueError, "gzip"):
            list(extract_elf(b"\x1f\x8b\x08broken", "libtest.so"))

    def test_invalid_native_library_fails(self):
        with self.assertRaisesRegex(ValueError, "Native library"):
            list(extract_elf(b"not an ELF file", "libtest.so"))

    def test_bad_alignment_is_detected(self):
        elf = make_elf(alignment=4096)
        self.assertEqual(inspect_elf(elf), 4096)


if __name__ == "__main__":
    unittest.main()
