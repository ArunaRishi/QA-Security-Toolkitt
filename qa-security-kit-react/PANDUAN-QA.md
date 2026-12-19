# Panduan Pipeline QA & Security

Pipeline ini berjalan otomatis setiap kali ada *push* ke `main`/`develop`, setiap *pull request*, dan setiap Senin pukul 02:00 WIB. Ada tiga pekerjaan yang berjalan paralel:

| Job | Tool | Yang diperiksa | Kapan gagal |
|---|---|---|---|
| **SAST · Semgrep** | Semgrep 1.190.0 | Kode sumber (`src/`) | Ada temuan tingkat ERROR |
| **SCA · Trivy** | Trivy 0.77.0 | `package-lock.json`, secret ter-commit, Dockerfile | Ada temuan HIGH/CRITICAL yang sudah ada perbaikannya |
| **Build & E2E · Selenium** | Node 22, Selenium 4.55, pytest | Aplikasi hasil build di Chrome headless | Build gagal atau ada tes E2E yang gagal |

## Isi paket

```
.github/
  workflows/qa-security.yml   ← pipeline utama
  dependabot.yml              ← pembaruan otomatis versi action & dependensi
.semgrep/aturan-proyek.yml    ← 5 aturan khusus React/Vite + Supabase
.semgrepignore
trivy.yaml                    ← konfigurasi Trivy
tests/e2e/
  conftest.py                 ← pengaturan Chrome + screenshot otomatis saat gagal
  test_smoke.py               ← 5 tes siap pakai + 1 template
  requirements.txt
```

## Cara memasang

1. Salin semua file di atas ke root repositori (folder `.github`, `.semgrep`, dan `tests` ikut disalin).
2. Kalau aplikasi butuh Supabase saat build, buka **Settings → Secrets and variables → Actions** di GitHub, lalu tambahkan:
   - `VITE_SUPABASE_URL`: URL project Supabase **staging/test**
   - `VITE_SUPABASE_ANON_KEY`: **anon key** project tersebut

   Jangan pernah memasukkan `service_role` key. Pipeline ini justru akan menolak build yang mengandungnya.
3. Commit dan push. Hasilnya muncul di tab **Actions**.
4. (Disarankan) Di **Settings → Branches**, tambahkan *branch protection* untuk `main` dan wajibkan ketiga job lolos sebelum merge.

## Masa transisi

Pada pemindaian pertama, proyek yang sudah berjalan biasanya langsung punya banyak temuan. Agar pekerjaan tidak macet, ubah baris ini di workflow:

```yaml
FAIL_ON_FINDINGS: "false"
```

Dengan pengaturan itu, pipeline hanya melapor tanpa menggagalkan build. Bereskan temuan secara bertahap, lalu kembalikan ke `"true"`.

## Membaca hasil

- **Ringkasan:** buka run di tab Actions dan gulir ke bawah. Tabel jumlah temuan dan daftar lokasi file:baris tampil di halaman ringkasan.
- **Laporan lengkap:** bagian *Artifacts* di halaman run berisi `laporan-semgrep`, `laporan-trivy`, dan `laporan-e2e`. Laporan E2E memuat screenshot dan HTML halaman untuk tiap tes yang gagal.
- **Tab Security:** temuan juga dikirim ke tab Security → Code scanning. Fitur ini hanya ada di repo publik atau repo yang memakai GitHub Advanced Security. Di repo privat biasa, langkah ini dilewati tanpa menggagalkan pipeline.

## Aturan Semgrep khusus proyek

| Aturan | Tingkat | Menangkap |
|---|---|---|
| `vite-env-rahasia-terekspos` | ERROR | `import.meta.env.VITE_*SECRET/SERVICE/PRIVATE/PASSWORD*`. Variabel `VITE_` ikut terbaca di browser. |
| `supabase-service-role-di-frontend` | ERROR | Kata `service_role` di dalam `src/` |
| `eval-atau-function-dinamis` | ERROR | `eval()` dan `new Function()` |
| `react-html-tanpa-sanitasi` | WARNING | `dangerouslySetInnerHTML` tanpa `DOMPurify.sanitize()` |
| `data-sensitif-di-localstorage` | WARNING | `localStorage`/`sessionStorage.setItem` dengan kunci bernama token/password/secret |

Selain itu, pipeline memakai ruleset publik `p/javascript`, `p/typescript`, `p/react`, `p/secrets`, dan `p/owasp-top-ten`.

**Menandai false positive:** tambahkan komentar `// nosemgrep: <id-aturan>` di baris tersebut dan tulis alasannya.

## Tes E2E Selenium

| Tes | Memastikan |
|---|---|
| `test_halaman_utama_terbuka` | React berhasil merender (tidak blank) dan `<title>` terisi |
| `test_tidak_ada_error_javascript` | Tidak ada error di console browser |
| `test_rute_tidak_dikenal_tidak_blank` | URL yang tidak ada tidak menghasilkan layar putih |
| `test_indexeddb_tersedia` | IndexedDB berfungsi, dan daftar database milik aplikasi tercetak di log |
| `test_tidak_ada_kunci_rahasia_di_bundle` | File JS yang diunduh browser tidak berisi JWT `service_role` Supabase atau private key |
| `test_alur_utama_pencarian` | **Template.** Sesuaikan dengan alur utama aplikasi Anda, lalu hapus baris `@pytest.mark.skip` |

Agar tes tidak mudah rusak saat tampilan berubah, beri atribut `data-testid` pada elemen penting di komponen React, misalnya `<input data-testid="input-cari" />`.

### Menjalankan di komputer sendiri

```bash
npm run build
npx vite preview --port 4173          # biarkan berjalan di terminal ini

# di terminal lain
pip install -r tests/e2e/requirements.txt
pytest tests/e2e -v                   # tambahkan HEADED=1 di depan untuk melihat browsernya
```

Kalau jaringan kantor memblokir unduhan driver otomatis, unduh chromedriver yang versinya sama dengan Chrome Anda, lalu jalankan `CHROMEDRIVER=/path/ke/chromedriver pytest tests/e2e -v`.

Semgrep dan Trivy juga bisa dijalankan lokal:

```bash
pip install semgrep==1.190.0
semgrep scan --config p/react --config .semgrep/ --metrics off

trivy fs . --config trivy.yaml
```

## Catatan keamanan pipeline

- **Action dipatok ke commit SHA.** Tag versi (`@v7`) bisa dipindahkan ke kode lain oleh penyerang yang berhasil mencuri kredensial maintainer, sedangkan SHA tidak bisa diubah. Dependabot (`dependabot.yml`) akan membuka PR saat ada versi baru, dengan jeda 7 hari.
- **Trivy dipasang dari rilis resmi dan checksum-nya diverifikasi.** Pipeline sengaja tidak memakai `aquasecurity/trivy-action`. Saat memperbarui `TRIVY_VERSION`, ganti juga `TRIVY_SHA256` dengan nilai dari file `trivy_<versi>_checksums.txt` di halaman rilis. Sebaiknya tunggu beberapa hari setelah rilis baru keluar.
- **`persist-credentials: false`** mencegah token GitHub tertinggal di folder kerja setelah checkout.
- **Izin token minimum:** default `contents: read`. Izin `security-events: write` hanya diberikan ke job yang perlu mengunggah laporan.

## Menerima risiko secara sadar

Kalau ada CVE yang tidak berdampak pada aplikasi Anda (misalnya hanya ada di dependensi untuk pengembangan), buat file `.trivyignore`:

```
# Hanya dipakai saat dev, tidak ikut ke bundle produksi — ditinjau 2026-12-18
CVE-2025-12345
```
