# Release Readiness Report (0.5.0, Bagian 3)
Status: **BELUM SIAP v1.0.0**. Tidak ada APK.

## Selesai
- Back/Tutup dari Inventory, Log, Side Quest, Peta: kembali ke Pause bila dibuka dari Pause.
- New Game mengarsipkan save lama ke save.oldN (tidak menghapus).
- Autosave otomatis dilewati bila HP < 25 dan musuh sedang mengejar/menyerang.
  Kompromi: progres sejak save aman terakhir bisa hilang bila aplikasi dimatikan saat itu.
- Ikon resmi dipakai untuk icon.filename, file tidak diubah (SHA-256 dicek test).
- Musuh: sidestep saat tersangkut sudah ada; dibiarkan. Belum ada pathfinding penuh.

## Build APK: GAGAL
Percobaan nyata `buildozer android debug`. Diperbaiki berurutan: javac tidak ada,
commit p4a perlu branch develop, pip --user gagal di venv. Berhenti di unduhan
Apache Ant (archive.apache.org tidak diizinkan di jaringan ini). Setelah itu pun SDK/NDK
butuh dl.google.com, yang tidak bisa di-resolve.

## Belum terverifikasi
pygame 2.6.1 via resep lokal, Python 3.11.9, NDK 28c, API 36, atribut Back, ikon di
dalam APK, halaman 16 KB, perangkat nyata, tampilan, suara, sentuhan, FPS, signing.
p4a commit bb42398b memakai resep pygame 2.1.0 dan Python 3.14.2 secara bawaan;
resep lokal dan pin Python dibuat untuk itu, belum dibuktikan.

## Risiko
Build pertama mungkin gagal saat mengompilasi pygame (Cython). Save.oldN bertambah
tiap New Game.

## Bagian 4
APK **belum dibuat**. Diperiksa di lingkungan ini (disk kosong 9,5 GB):
- Ant: ada di apt Ubuntu (1.10.14), jadi bukan hambatan mutlak. Tidak dipasang.
- SDK/NDK: dl.google.com tidak terjangkau. Paket google-android-* Ubuntu hanya
  pengunduh dari server yang sama; apt hanya punya platform lama (API 23);
  pencarian di channel conda-forge tidak menemukan SDK/NDK.
- Sumber tak resmi sengaja tidak dipakai.
Disiapkan: .github/workflows/build-apk.yml (belum pernah dijalankan).
Diperbaiki: tools/check_apk.py akan gagal pada libpybundle.so (arsip, bukan ELF).
Kompatibilitas Python 3.11.9, resep pygame 2.6.1, Cython 0.29.36, NDK 28c, API 36
dan 16 KB: semuanya BELUM terverifikasi sampai build berhasil.
