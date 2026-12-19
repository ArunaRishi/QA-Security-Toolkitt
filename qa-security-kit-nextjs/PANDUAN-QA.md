# Panduan Pipeline QA & Security (Next.js)

Pipeline ini berjalan otomatis setiap kali ada *push* ke `main`, `master`, atau `develop`, setiap *pull request*, dan setiap Senin pukul 02:00 WIB. Ada tiga pekerjaan yang berjalan paralel:

| Job | Tool | Yang diperiksa | Kapan gagal |
|---|---|---|---|
| **SAST · Semgrep** | Semgrep 1.190.0 | Kode sumber (`app/`, `lib/`, dll.) | Ada temuan tingkat ERROR |
| **SCA · Trivy** | Trivy 0.77.0 | `package-lock.json`, secret ter-commit, Dockerfile | Ada temuan HIGH/CRITICAL yang sudah ada perbaikannya |
| **Build & E2E · Selenium** | Node 22, Selenium 4.55, pytest | Aplikasi hasil `next build` yang dibuka di Chrome headless | Lint, unit test, atau build gagal, atau ada tes E2E yang gagal |

## Letak file yang benar

Semua file harus berada di **root** repositori, sejajar dengan `package.json` dan `next.config.ts`. Jangan dibungkus folder lain:

```
E-Perpus/
├── .github/
│   ├── workflows/qa-security.yml   ← pipeline utama
│   └── dependabot.yml              ← pembaruan otomatis versi
├── .semgrep/aturan-proyek.yml      ← 6 aturan khusus Next.js
├── .semgrepignore
├── trivy.yaml
├── tests/
│   ├── (tes Anda yang sudah ada tetap di sini)
│   └── selenium/
│       ├── conftest.py
│       ├── test_smoke.py
│       └── requirements.txt
├── PANDUAN-QA.md
├── app/  lib/  public/ ...
├── next.config.ts
└── package.json
```

GitHub hanya mendeteksi workflow yang lokasinya persis `.github/workflows/` di root.

## Cara memasang

1. **Hapus folder `qa-security-kit/` lama** dari repositori. Caranya: buka folder itu di github.com, klik **⋯** di kanan atas, pilih **Delete directory**, lalu commit.
2. Ekstrak zip baru. **Isi** zip ini langsung berada di root, tanpa folder pembungkus.
3. Unggah ke root repositori. Pilih salah satu cara:
   - **Git:** salin isi zip ke folder proyek, lalu `git add .github .semgrep .semgrepignore trivy.yaml tests/selenium PANDUAN-QA.md`, kemudian commit dan push.
   - **Situs GitHub:** pakai **Add file → Create new file** untuk setiap file. Ketik nama lengkap beserta foldernya, misalnya `.github/workflows/qa-security.yml`, lalu tempel isinya. Mulai dari file workflow.
4. **Isi variabel lingkungan** kalau `next build` membutuhkannya. Lihat bagian berikutnya.
5. Buka tab **Actions**. **QA & Security** akan muncul di panel kiri.

## Variabel lingkungan (.env)

Banyak proyek Next.js butuh variabel seperti URL API, koneksi database, atau secret autentikasi agar `next build` berhasil. File `.env.local` di komputer Anda tidak ikut ke GitHub, jadi nilainya perlu didaftarkan ulang:

1. Buka **Settings → Secrets and variables → Actions**.
2. Untuk nilai rahasia (password database, secret auth), pakai tab **Secrets → New repository secret**.
   Untuk nilai biasa (URL API publik), pakai tab **Variables → New repository variable**.
3. Di `qa-security.yml`, cari blok `env:` pada job `build-e2e`. Buka komentar (hapus `# `) pada baris yang dibutuhkan, lalu sesuaikan namanya.

Selalu pakai database atau layanan **staging/test**, jangan produksi. Tes E2E membuka aplikasi dan bisa memicu aksi sungguhan.

## Masa transisi

Pada run pertama, proyek yang sudah berjalan biasanya langsung punya banyak temuan. Agar pekerjaan tidak macet, ubah baris ini di workflow:

```yaml
FAIL_ON_FINDINGS: "false"
```

Dengan pengaturan itu, Semgrep dan Trivy hanya melapor tanpa menggagalkan build. Bereskan temuan secara bertahap, lalu kembalikan ke `"true"`.

Catatan: lint (`npm run lint`) dan tes E2E tetap bisa menggagalkan build walaupun mode ini aktif.

## Aturan Semgrep khusus Next.js

| Aturan | Tingkat | Menangkap |
|---|---|---|
| `next-public-env-rahasia` | ERROR | `process.env.NEXT_PUBLIC_*SECRET/SERVICE/PRIVATE/PASSWORD/TOKEN*`. Awalan `NEXT_PUBLIC_` membuat nilainya terbaca di browser. |
| `service-role-di-client-component` | ERROR | Kata `service_role` di file berawalan `"use client"`. Di kode server, ini tidak ditandai. |
| `eval-atau-function-dinamis` | ERROR | `eval()` dan `new Function()` |
| `env-server-di-client-component` | WARNING | `process.env.X` tanpa awalan `NEXT_PUBLIC_` di Client Component |
| `react-html-tanpa-sanitasi` | WARNING | `dangerouslySetInnerHTML` tanpa `DOMPurify.sanitize()` |
| `data-sensitif-di-localstorage` | WARNING | `localStorage`/`sessionStorage.setItem` dengan kunci bernama token/password/secret |

Selain itu, pipeline memakai ruleset publik `p/javascript`, `p/typescript`, `p/react`, `p/secrets`, dan `p/owasp-top-ten`.

**Menandai false positive:** tambahkan komentar `// nosemgrep: <id-aturan>` di baris tersebut dan tulis alasannya.

## Tes E2E Selenium

| Tes | Memastikan |
|---|---|
| `test_halaman_utama_terbuka` | Halaman tampil (tidak blank), tidak muncul halaman error Next.js, dan `<title>` terisi |
| `test_tidak_ada_error_javascript` | Tidak ada error di console browser |
| `test_rute_tidak_dikenal_menampilkan_404` | URL yang tidak ada menampilkan halaman 404 dengan status HTTP 404 |
| `test_header_keamanan` | Saran header keamanan HTTP. **Hanya peringatan**, tidak menggagalkan pipeline |
| `test_tidak_ada_kunci_rahasia_di_bundle` | File JS di `/_next/static/` tidak berisi JWT `service_role` atau private key |
| `test_alur_utama_cari_buku` | **Template.** Sesuaikan dengan alur E-Perpus, lalu hapus baris `@pytest.mark.skip` |

Agar tes tidak mudah rusak saat tampilan berubah, beri atribut `data-testid` pada elemen penting, misalnya `<input data-testid="input-cari" />`.

### Menambahkan header keamanan

Untuk mengatasi peringatan dari `test_header_keamanan`, tambahkan ini di `next.config.ts`:

```ts
const nextConfig = {
  poweredByHeader: false,
  async headers() {
    return [{
      source: "/(.*)",
      headers: [
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
      ],
    }];
  },
};
```

### Menjalankan di komputer sendiri

```bash
npm run build
npx next start -p 3000                # biarkan berjalan di terminal ini

# di terminal lain
pip install -r tests/selenium/requirements.txt
pytest tests/selenium -v              # tambahkan HEADED=1 di depan untuk melihat browsernya
```

Kalau jaringan kantor memblokir unduhan driver otomatis, unduh chromedriver yang versinya sama dengan Chrome Anda, lalu jalankan `CHROMEDRIVER=/path/ke/chromedriver pytest tests/selenium -v`.

## Catatan keamanan pipeline

- **Action dipatok ke commit SHA**, bukan tag yang bisa dipindahkan penyerang. Dependabot mengusulkan pembaruan setiap minggu, dengan jeda 7 hari.
- **Trivy dipasang dari rilis resmi dan checksum-nya diverifikasi.** Pipeline sengaja tidak memakai `aquasecurity/trivy-action`. Saat memperbarui `TRIVY_VERSION`, ganti juga `TRIVY_SHA256` dengan nilai dari file `trivy_<versi>_checksums.txt` di halaman rilis.
- **`persist-credentials: false`** mencegah token GitHub tertinggal setelah checkout.
- **Izin token minimum:** default `contents: read`.

## Menerima risiko secara sadar

Kalau ada CVE yang tidak berdampak pada aplikasi Anda, buat file `.trivyignore`:

```
# Hanya dipakai saat dev, tidak ikut ke produksi — ditinjau 2026-12-18
CVE-2025-12345
```
