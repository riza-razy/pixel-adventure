# HANDOFF 0.5.0

## Arsitektur
main.py -> core.game.Game: loop (handle, update, draw), layar menu lewat panel(title,
buttons, lines), interaksi (talk/interact), attack. systems/ berisi aturan tanpa gambar.
world/ peta, tabrakan, objek, side quest, efek. entities/ pemain dan musuh.
ui/ joystick dan loader sprite. Catatan: systems/save.py mengimpor SIDE dari world/living.py.

## Aturan save dan menu (revisi)
`Game.autosave()` hanya jalan saat `playing` dan hp > 0: tiap 20 detik (saat tidak dikejar),
saat pause/ke latar belakang/keluar, dan setelah quest, item, toko, equipment, kill, wilayah baru.
`save.load` memulihkan save.json dari save.prev. `panel(..., back=)` menentukan aksi tombol Back
(default: aksi tombol terakhir). Konstanta Android: android/application_attributes.xml.
tests/test_v6.py menguji revisi ini. Gagal build? Cek versi python3 vs resep pygame di buildozer.spec.

## Ikon resmi
assets/branding/greenwood_chronicles_icon.png (ikon resmi Greenwood Chronicles). Jangan diubah.
Belum dipasang; buildozer masih memakai assets/sprites/icon.png. Bagian 3: buat salinan
ukuran 512x512 untuk icon.filename, biarkan file asli.

## Bila build gagal (belum diverifikasi)
Laporan komunitas: resep pygame gagal (longintrepr.h) pada Python 3.11+. Coba di salinan spec:
`requirements = python3==3.10.12,hostpython3==3.10.12,pygame` dan Cython 0.29.33.

## Folder
config.py konstanta; data/quests.json quest utama; assets/sprites PNG;
tools/make_assets.py pembuat sprite/ikon/splash; tests/ (test_phase1, test_game, v2-v5);
buildozer.spec packaging.

## Format data
save.json {"version":2,"pos":[x,y],"state":{hp,gold,inv,equip,quests,flags,taken}};
save.prev salinan sebelumnya; save.bak* file rusak. Save v1 terbaca.
taken: id pickup/objek, loc_<wilayah>, talk_<NPC>, foe<indeks di FOES>.
settings.json: master, music, sfx, opacity, size, scaling, audio.
Lokasi: ANDROID_PRIVATE atau ~/.pixel_adventure.

## Menambah konten
Item: ITEMS/PRICES/SELL di systems/state.py + sprite. Side quest: SIDE di world/living.py
(maks. 16 di papan/4 halaman log; ubah % 4 bila bertambah). Musuh: KINDS dan FOES
(tambah di akhir, indeks dipakai save).

## Menjalankan
pip install -r requirements.txt; python main.py
python -m unittest discover tests -v
Dependency: pygame 2.6.1 (desktop); resep pygame (Android, belum diuji).

## Status
Lihat LAPORAN.md.

## Class dan method
- core/camera.py `Camera`: __init__, follow
- core/game.py `Game`: __init__, panel, close, main_menu, confirm_new, apply_settings, settings_menu, credits, quit, new, load, save, pause, inventory, log, side_log, map_screen, board, shop, notify, near, talk, interact, attack, tap, handle, update, regrow_apples, text, label_lines, draw, run
- core/input.py fungsi `viewport`
- core/input.py fungsi `to_internal`
- core/input.py fungsi `route`
- entities/enemy.py `Enemy`: __init__, reset, hurt, update
- entities/player.py fungsi `make_frame`
- entities/player.py `Player`: __init__, update, image, draw
- systems/audio.py `Audio`: __init__, tone, apply, play
- systems/save.py fungsi `default_path`
- systems/save.py fungsi `save`
- systems/save.py fungsi `load`
- systems/save.py fungsi `_read`
- systems/settings.py fungsi `load`
- systems/settings.py fungsi `save`
- systems/state.py `State`: __init__, add, status, progress, accept, complete, use, buy, sell, damage
- tools/make_assets.py fungsi `surf`
- tools/make_assets.py fungsi `art`
- tools/make_assets.py fungsi `noise`
- tools/make_assets.py fungsi `save`
- tools/make_assets.py fungsi `main`
- ui/assets.py fungsi `image`
- ui/assets.py fungsi `frame`
- ui/joystick.py `Joystick`: __init__, release, down, move, up, draw
- world/living.py fungsi `_kind`
- world/living.py fungsi `progress`
- world/living.py fungsi `discover`
- world/living.py fungsi `explored`
- world/living.py fungsi `board_action`
- world/living.py fungsi `interact`
- world/living.py fungsi `darkness`
- world/living.py `Effects`: __init__, update, ground, sky
- world/tilemap.py `TileMap`: __init__, _tile, solid, blocked, draw

## Bagian 3: build Android
Ubuntu/WSL berinternet penuh, di luar virtualenv:

    sudo apt install openjdk-17-jdk zip unzip autoconf libtool cmake libffi-dev libssl-dev
    pip install buildozer "cython==0.29.36"
    buildozer android debug
    python tools/check_apk.py bin/*.apk
    zipalign -c -P 16 -v 4 bin/*.apk

Berkas baru: p4a-recipes/pygame (pygame 2.6.1, eksperimental), tools/check_apk.py,
tests/test_v8.py, .gitignore. Verifikasi ikon launcher dengan memasang APK.

### Signing rilis
Buat keystore di luar repository (keytool -genkeypair -v -keystore ~/gc.keystore
-alias greenwood -keyalg RSA -keysize 2048 -validity 10000). Set env
P4A_RELEASE_KEYSTORE, P4A_RELEASE_KEYSTORE_PASSWD, P4A_RELEASE_KEYALIAS,
P4A_RELEASE_KEYALIAS_PASSWD, lalu `buildozer android release`. Jangan commit kunci.

## Bagian 4: build lewat GitHub Actions
1. Buat repository GitHub (private boleh), unggah isi folder PixelAdventure, termasuk .github.
2. Tab Actions > "Build APK debug" > Run workflow.
3. Unduh artifact greenwood-apk: APK, build.log, verify.txt.
4. Gagal? Kirim build.log untuk diperbaiki.
5. Berhasil? Cek package org.greenwood.pixeladventure, arm64-v8a, lalu pasang dan mainkan.
Workflow menerima lisensi Android SDK atas nama Anda.
