# Test Report 0.5.0 (Bagian 3)
Linux, Python 3.12.3.

| Jenis | Hasil |
|---|---|
| pygame asli 2.6.1, unittest (SDL dummy) | 64/64 lulus |
| Sintaks (compileall) | lulus |
| pyflakes | 1 peringatan lama: import tak terpakai di tests/test_v6.py |
| Simulator logika | tidak dijalankan (digantikan pygame asli) |
| Build APK | gagal (lihat RELEASE_READINESS_REPORT.md) |
| Android nyata | tidak tersedia |

Sebelum perubahan: 60/60 lulus dengan pygame asli.
test_v7 diubah: dulu memastikan ikon belum dipasang, sekarang memastikan terpasang.

## Bagian 4
Hanya tests/test_v8.py (checker APK berubah); 64 test lain tidak diulang. Workflow: sintaks YAML saja.
