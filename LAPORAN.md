# Laporan 0.5.0: RELEASE READINESS REPORT

## Verifikasi (paling baru)
Status: BELUM SIAP v1.0.0.

Terverifikasi (simulator logika / pemeriksaan file):
- Pemulihan save, autosave, konfirmasi menu, tombol Back, Q004, lepas equipment.
- Sintaks semua Python; aset lama identik; ikon resmi identik dengan file asli.

Ditemukan saat audit dan diperbaiki: fade GAME OVER hilang; android.permissions kosong.

Dependency: pygame dan pygame-ce berbagi modul `pygame`. Desktop dipin pygame 2.6.1,
resep p4a yang diperiksa 2.1.0: tidak identik, belum diuji.

Belum teruji: pygame asli, tampilan, suara, sentuhan, FPS, build APK, atribut Back, api 36.

Masalah tersisa:
- Resep pygame mungkin gagal dengan Python bawaan p4a (lihat HANDOFF.md).
- Back dari Inventory/Log/Peta yang dibuka lewat pause langsung ke game.
- Tanpa pathfinding; musuh respawn setelah Continue (desain dipertahankan).
- New Game yang dikonfirmasi menggantikan save lama; autosave bisa menyimpan HP rendah.
- Animasi arah dibuat lewat kode; belum ada pagar, jembatan, signing rilis.

## Revisi perbaikan (terbaru, menggantikan bagian lama di bawah bila berbeda)
Status: BELUM SIAP v1.0.0. Hasil test: lihat TEST_REPORT.md.

Bug tersisa / batasan:
- Belum diuji dengan pygame asli maupun di perangkat.
- Musuh tanpa pathfinding; respawn setelah Continue (desain tidak diubah).
- New Game yang dikonfirmasi akan menggantikan save lama lewat autosave.
- Autosave bisa menyimpan HP rendah (diberi kebal 2 detik saat Continue).
- Animasi arah dibuat dari sprite depan lewat kode, bukan gambar baru.
- Belum ada pagar, jembatan, dan signing rilis.

Android: APK tidak dibuild. Risiko: resep pygame p4a mungkin tidak cocok dengan
Python/Cython baru; atribut Back dan api 36 belum diverifikasi.

---
# Laporan sebelumnya (arsip)

## Audit dan perbaikan
33 test lama dijalankan sebelum perubahan: lolos. Bug ditemukan dan diperbaiki:
1. Tiga label inventori meluap dari tombol.
2. Game tetap berjalan saat aplikasi ditinggalkan.
3. Ikon gold yang hilang menyebabkan crash (ditemukan saat membaca kode).

## Hasil pengujian
39/39 unittest lolos, pyflakes bersih (Linux, pygame-ce 2.5.9, SDL dummy).
Desktop headless, 3000 frame: rata-rata 4,68 ms per frame. Ini BUKAN angka Android
dan tidak membuktikan 60 FPS di perangkat. Heap Python yang terlacak sekitar 10 KB
(tidak termasuk memori surface SDL).

## Balancing
Tidak diubah. Dari angka di kode: Cave Guardian 100 HP = 10 pukulan (4 dengan
Iron Sword), damage 18. Perlu dinilai lewat main manual.

## Selesai (teruji otomatis)
Gerak, kamera, tabrakan, combat, quest utama dan side quest, inventori, toko,
eksplorasi, save/load, settings, sprite, pause otomatis.

## Belum selesai
Animasi serang/terluka/mati dan per arah, transisi UI, pagar dan jembatan.

## Bug / batasan diketahui
Musuh muncul lagi setelah Continue, tanpa pathfinding. Tidak ada autosave:
progres hilang bila Android mematikan aplikasi sebelum Save.

## Berkas berubah
core/game.py, systems/save.py, settings.py, audio.py, config.py,
tools/make_assets.py, buildozer.spec, dokumen; baru: tests/test_v5.py, icon.png, presplash.png.

## Android dan kesiapan rilis
BELUM SIAP v1.0.0. APK belum dibuild (buildozer tidak dijalankan di versi ini),
belum diuji di perangkat. Resep pygame p4a berbeda dari pygame-ce.
Package: org.greenwood.pixeladventure. Tidak meminta permission tambahan di spec.

## Risiko sebelum v1.0.0
Build APK pertama bisa gagal; tampilan, suara, sentuhan, dan FPS belum dicek
manusia; tombol kecil (320x180) perlu dicoba di layar nyata.
