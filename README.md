# KampusKita — Flask, Supabase, Vercel

Aplikasi login dan pengelolaan data mahasiswa untuk tugas praktikum. Dibuat dengan Flask, PostgreSQL di Supabase, dan siap di-deploy ke Vercel.

## Fitur

- Registrasi akun dengan validasi dan hash password Werkzeug.
- Login dan logout menggunakan session.
- Dashboard menampilkan jumlah akun, akun baru hari ini dan 7 hari terakhir, serta direktori mahasiswa.
- Grafik garis pendaftaran 7 hari dan grafik komposisi pengguna memakai Chart.js.
- Tabel lima akun terbaru menampilkan waktu pendaftaran WIB.
- CRUD mahasiswa: tambah, tampilkan, ubah, dan hapus.
- Query database berparameter, perlindungan CSRF untuk form, serta RLS di Supabase.
- Tampilan responsif berbahasa Indonesia.

## Menjalankan lokal

1. Buat project Supabase, lalu buka **SQL Editor** dan jalankan semua isi `schema.sql`.
2. Buat virtual environment dan pasang dependensi:

   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
   pip install -r requirements.txt
   ```

3. Salin `.env.example` menjadi `.env`, kemudian isi `DATABASE_URL` dari Supabase (Transaction Pooler, port 6543) dan `SECRET_KEY` acak.
4. Jalankan aplikasi:

   ```bash
   python api/index.py
   ```

5. Buka `http://127.0.0.1:5000`. Buat akun lewat halaman **Daftar**. Akun demo `admin` / `admin123` juga tersedia jika schema membuat akun demo.

## Deploy

Unggah repository ini ke GitHub. Import repository tersebut di Vercel dengan preset Flask dan tambahkan environment variables `DATABASE_URL` serta `SECRET_KEY`. Pastikan keduanya tidak dimasukkan ke GitHub. Jalankan ulang deployment setelah mengubah variabel.

## Struktur

```text
api/index.py                 Aplikasi Flask dan route
api/templates/               Halaman login, registrasi, dashboard
api/static/style.css         Gaya antarmuka
schema.sql                   Skema tabel users dan mahasiswa
requirements.txt             Dependensi Python
pyproject.toml               Konfigurasi project
```

## Catatan skema

`schema.sql` membuat tabel `users` dengan kolom `username`, `password_hash`, dan `full_name`. Jika database dari template praktikum sudah memiliki tabel `users`, cocokkan nama kolomnya terlebih dahulu sebelum memakai aplikasi. Tabel `mahasiswa` memiliki kolom NIM, nama, program studi, dan email.
