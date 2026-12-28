"""Usage: python tools/check_apk.py app.apk  -- icon present and 16 KB ELF alignment."""
import io, struct, sys, tarfile, zipfile


def min_align(elf):
    """Smallest PT_LOAD alignment of a 64-bit little-endian ELF."""
    if elf[:6] != b"\x7fELF\x02\x01":
        raise ValueError("not ELF64 LE")
    off, = struct.unpack_from("<Q", elf, 32)
    size, count = struct.unpack_from("<HH", elf, 54)
    return min(struct.unpack_from("<Q", elf, off + i * size + 48)[0] for i in range(count)
               if struct.unpack_from("<I", elf, off + i * size)[0] == 1)


def libraries(name, data):
    """Yield (name, bytes) of ELF files, looking inside p4a's tar archives."""
    if data[:4] == b"\x7fELF":
        yield name, data
    elif data[:2] == b"\x1f\x8b" or name.endswith(".tar"):  # e.g. libpybundle.so
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            for item in tar:
                if item.isfile():
                    yield from libraries(f"{name}/{item.name}", tar.extractfile(item).read())


def check(path):
    with zipfile.ZipFile(path) as apk:
        names = apk.namelist()
        found = [lib for n in names if n.endswith((".so", ".tar")) for lib in libraries(n, apk.read(n))]
    bad = [n for n, data in found if min_align(data) < 16384]
    return len(found), bad, any("ic_launcher" in n or "/icon" in n for n in names)


if __name__ == "__main__":
    libs, bad, icon = check(sys.argv[1])
    print(f"{libs} library; di bawah 16 KB: {bad or 'tidak ada'}; entri ikon: {icon}")
    print("Ikon: periksa juga secara visual setelah dipasang.")
    sys.exit(1 if bad or not libs else 0)
