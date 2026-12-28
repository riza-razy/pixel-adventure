# Pixel Adventure 0.5.0 (Greenwood Chronicles)

## Instalasi dan menjalankan
    pip install -r requirements.txt
    python main.py

## Kontrol (sentuh; mouse untuk uji desktop)
Joystick kiri bawah bergerak. ATK menyerang, TALK bicara/ambil/buka peti,
BAG inventori, LOG quest, II pause (termasuk Save). Back/Esc menutup menu.
Di inventori, ketuk item bertanda [E] untuk melepasnya.
Elder (tengah desa) memberi dan menutup quest. Merchant membuka toko.
Hutan di utara, danau di barat daya, gua di timur laut.

## Pengujian
    python -m unittest discover tests -v

## Android (APK belum pernah dibuild)
Di Linux/WSL:

    pip install buildozer cython
    buildozer android debug

Desktop dan Android memakai `pygame` (bukan `pygame-ce`). Keduanya berbagi nama modul
`pygame`, jadi pakai virtual environment baru; pygame-ce lama tidak perlu dihapus:

    python -m venv .venv
    . .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt

 Desktop dipin 2.6.1; resep python-for-android
memakai versi sendiri (2.1.0 di cabang master saat diperiksa), jadi belum identik.

## Baru di 0.2.0
Settings ada di menu utama dan pause; disimpan di settings.json. Semak dekat danau menyimpan sesuatu.

## Baru di 0.3.0
Papan quest (timur Elder): 5 side quest. TALK pada pintu, papan, pohon apel, peti, kristal.
Air bergerak, daun, debu, siang-malam (240 detik).

## Baru di 0.4.0
Sprite di assets/sprites (buat ulang: python tools/make_assets.py). 8 side quest baru, penemuan wilayah, Peta di menu pause, Guard/Villager/Hermit, Cave Bat.

## Baru di 0.5.0
Auto-pause saat keluar aplikasi/tombol Back, save cadangan save.prev, Audio on/off, Credits.

## Revisi perbaikan 0.5.0
Autosave, pemulihan save, tombol Back, konfirmasi Main Menu, animasi arah/serang/luka/mati,
lepas equipment, musuh tidak melihat menembus tembok. Lihat CHANGELOG.md dan TEST_REPORT.md.
