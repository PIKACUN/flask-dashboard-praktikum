-- Jalankan di Supabase SQL Editor. Jika tabel users sudah ada dari template,
-- cocokkan kolomnya dengan aplikasi sebelum menjalankan bagian CREATE TABLE users.
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mahasiswa (
    id BIGSERIAL PRIMARY KEY,
    nim VARCHAR(30) NOT NULL UNIQUE,
    nama VARCHAR(120) NOT NULL,
    program_studi VARCHAR(120) NOT NULL,
    email VARCHAR(254) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE mahasiswa ENABLE ROW LEVEL SECURITY;

-- Akun demo opsional. Hash berikut adalah hash Werkzeug untuk password admin123.
INSERT INTO users (username, password_hash, full_name)
VALUES ('admin', 'scrypt:32768:8:1$KampusKita2026$d12c71a29564f2e414798766cef4a069447634c26ac2baa23e971b933422dfbd4fd6575dd2baa125458f03513d7fdaafbb2f2244c3b8be0bebe912ba68a25115', 'Administrator')
ON CONFLICT (username) DO NOTHING;
