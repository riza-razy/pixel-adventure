# Changelog
## 0.7.0
- Grafis atlas 32px baru untuk karakter, terrain, rumah, gua, item, menu, dan splash.
- Rollback lewat USE_ATLAS di config.py.

## 0.5.5
- Menu utama baru.
- Peta Pulau Plain: sembilan rumah, Rumah Tua, tiga pohon apel; danau dihapus.
- Gua menjadi dunia terpisah dengan pintu masuk dan keluar; save mencatat dunia.
- Satu lagu latar berulang: Floating Pixel Refrain.
- Hadiah quest ditampilkan; peti gua terkunci memberi petunjuk.

## 0.5.0 (verifikasi)
- Perbaikan: fade GAME OVER habis selama animasi jatuh.
- Perbaikan: baris android.permissions kosong dihapus.
- Tambah: assets/branding/greenwood_chronicles_icon.png (ikon resmi, belum dipasang).
- Tambah: tests/test_v7.py. Panduan beralih ke virtual environment.
## 0.5.0 (revisi perbaikan)
- Perbaikan: Continue hilang setelah pemulihan save; save tidak valid bisa menimpa save.prev.
- Perbaikan: Cave Bat terhitung di Q004; tombol Back tidak menutup menu.
- Tambah: autosave, konfirmasi Main Menu dan Keluar, kebal 2 detik setelah Continue.
- Tambah: animasi arah, serang, luka, mati; lepas equipment; fade menu; bungkus teks dialog.
- Musuh: perlu garis pandang, membalas saat dipukul, menyamping saat mentok.
- Android: api 36, minapi 21, atribut Back; dependency desktop jadi pygame 2.6.1.
## 0.5.0
- Perbaikan: 3 label inventori meluap; game tidak pause saat app ke latar belakang; crash bila ikon gold hilang.
- Tambah: save.prev, audio on/off, Credits, ikon, splash, cache teks.
## 0.4.0
- 40 sprite PNG buatan sendiri, eksplorasi dan peta, 8 side quest, 3 NPC, Cave Bat, item herba/sayap/jimat.
- buildozer.spec kini menyertakan png.
## 0.3.0
- 5 side quest, objek interaktif, penanda quest, efek hidup, siang-malam, kamera halus.
- Perbaikan: musuh bisa mengejar tanpa batas (840 px pada audit).
- Merchant digeser agar tidak menutupi pintu.
## 0.2.0
- Perbaikan: Q002 bisa macet bila apel dimakan/dijual (apel kini tumbuh lagi).
- Perbaikan: save dengan posisi/status/equipment tidak valid ditolak; backup lama tidak ditimpa.
- Tambah: audio sintetis, Settings, konfirmasi New Game, kebal sesaat, knockback,
  efek serang/kena, status musuh dan kembali ke sarang, semak/bunga/jendela, item tersembunyi.
- Save format versi 2 (versi 1 tetap terbaca).
## 0.1.0
- Rilis playable pertama.
