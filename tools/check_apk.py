"""Strict APK and native ELF alignment verification."""

import gzip
import io
import struct
import sys
import tarfile
import zipfile
import zlib

PAGE_SIZE = 16384
ARM64_MACHINE = 183


def inspect_elf(data):
    """Return the smallest PT_LOAD alignment of an ARM64 ELF."""

    if len(data) < 64:
        raise ValueError("ELF header is truncated")

    if data[:6] != b"\x7fELF\x02\x01":
        raise ValueError("Expected ELF64 little-endian")

    machine = struct.unpack_from("<H", data, 18)[0]
    if machine != ARM64_MACHINE:
        raise ValueError(f"Unexpected ELF architecture: {machine}")

    offset = struct.unpack_from("<Q", data, 32)[0]
    entry_size, count = struct.unpack_from("<HH", data, 54)

    if entry_size < 56:
        raise ValueError("Invalid ELF program header size")

    if offset + entry_size * count > len(data):
        raise ValueError("Invalid ELF program header table")

    alignments = []

    for index in range(count):
        position = offset + index * entry_size
        kind = struct.unpack_from("<I", data, position)[0]

        if kind == 1:
            alignment = struct.unpack_from(
                "<Q", data, position + 48
            )[0]
            alignments.append(alignment)

    if not alignments:
        raise ValueError("No PT_LOAD segments found")

    return min(alignments)


def _open_tar(data):
    """Open a TAR archive without assuming gzip means TAR."""
    try:
        return tarfile.open(
            fileobj=io.BytesIO(data),
            mode="r:"
        )
    except tarfile.ReadError:
        return None


def extract_elf(data, name):
    """Extract ELF files from raw, gzip, and nested TAR data."""

    if data.startswith(b"\x7fELF"):
        yield name, data
        return

    if data.startswith(b"\x1f\x8b"):
        try:
            data = gzip.decompress(data)
        except (OSError, EOFError, zlib.error) as error:
            raise ValueError(
                f"Invalid or truncated gzip data in {name}: {error}"
            ) from error

        if data.startswith(b"\x7fELF"):
            yield name, data
            return

    archive = _open_tar(data)

    if archive is not None:
        with archive:
            for item in archive:
                if not item.isfile():
                    continue

                stream = archive.extractfile(item)
                if stream is not None:
                    yield from extract_elf(
                        stream.read(),
                        f"{name}/{item.name}"
                    )
        return

    if name.endswith(".so"):
        raise ValueError(
            f"Native library is neither ELF nor a valid TAR bundle: {name}"
        )

    if name.lower().endswith((".tar", ".tar.gz", ".tgz")):
        raise ValueError(f"Invalid TAR archive: {name}")


def _inspect_apk(source, require_metadata=True):
    """Inspect APK and return ELF count, bad paths and results."""

    if isinstance(source, bytes):
        source = io.BytesIO(source)

    with zipfile.ZipFile(source) as apk:
        names = apk.namelist()
        name_set = set(names)

        if require_metadata:
            required = {"AndroidManifest.xml", "resources.arsc"}
            missing = required - name_set

            if missing:
                raise ValueError(
                    f"Missing APK files: {sorted(missing)}"
                )

        native_files = [
            name for name in names
            if name.startswith("lib/arm64-v8a/")
            and name.endswith(".so")
        ]

        if not native_files:
            raise ValueError("No arm64-v8a native libraries found")

        results = []

        for name in native_files:
            data = apk.read(name)
            extracted = list(extract_elf(data, name))

            if not extracted:
                raise ValueError(
                    f"Could not inspect native library: {name}"
                )

            for elf_name, elf_data in extracted:
                try:
                    alignment = inspect_elf(elf_data)
                except ValueError as error:
                    raise ValueError(
                        f"{elf_name}: {error}"
                    ) from error

                results.append((elf_name, alignment))

    bad_paths = [
        name for name, alignment in results
        if alignment < PAGE_SIZE
    ]

    return len(results), bad_paths, results


def check(source):
    """Return (ELF count, paths below 16 KB alignment)."""

    count, bad_paths, _ = _inspect_apk(
        source,
        require_metadata=False
    )
    return count, bad_paths


def verify_apk(path):
    count, bad_paths, results = _inspect_apk(
        path,
        require_metadata=True
    )

    print(f"Native ELF files: {count}")

    for name, alignment in results:
        print(f"{name}: alignment={alignment}")

    if bad_paths:
        raise ValueError(
            f"Libraries below 16 KB alignment: {bad_paths}"
        )

    print("All inspected native libraries meet 16 KB alignment.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python tools/check_apk.py app.apk")
        sys.exit(2)

    try:
        verify_apk(sys.argv[1])
    except (
        OSError,
        ValueError,
        struct.error,
        zipfile.BadZipFile,
        tarfile.TarError,
    ) as error:
        print(f"APK verification FAILED: {error}")
        sys.exit(1)

    print("APK verification PASSED.")
