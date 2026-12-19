# 🛡️ QA & Security Toolkit — E-Perpus

Toolkit ini adalah **pipeline pemeriksaan otomatis** yang berjalan di GitHub Actions. Setiap kali kode dikirim ke GitHub, tiga "petugas pemeriksa" bekerja bersamaan untuk memastikan kode aman dan aplikasi berfungsi, **sebelum** perubahan sampai ke pengguna.

| Petugas | Tool | Tugasnya |
|---|---|---|
| 🔍 **SAST · Semgrep** | [Semgrep](https://semgrep.dev/docs) | Membaca kode sumber baris demi baris untuk mencari pola berbahaya |
| 📦 **SCA · Trivy** | [Trivy](https://trivy.dev) | Memeriksa paket npm yang dipakai, secret yang bocor, dan konfigurasi server |
| 🧪 **Build & E2E · Selenium** | [Selenium](https://www.selenium.dev/documentation/) + pytest | Membangun aplikasi, menjalankannya, lalu mengujinya di browser Chrome sungguhan |

Hasil akhirnya hanya dua: **✅ centang hijau** (aman) atau **❌ silang merah** (ada masalah yang perlu dibereskan).

> **Toolkit ini tidak mengubah website.** Semua file toolkit hanya dibaca oleh GitHub Actions dan tidak ikut di-build oleh Next.js maupun di-deploy oleh Vercel. Lihat bagian [Dampak terhadap website](#9-dampak-terhadap-website).

---

## Daftar isi

1. [Isi toolkit](#1-isi-toolkit)
2. [Syarat sebelum memasang](#2-syarat-sebelum-memasang)
3. [Cara memasang ke GitHub](#3-cara-memasang-ke-github)
4. [Pengaturan setelah memasang](#4-pengaturan-setelah-memasang)
5. [Cara kerja toolkit](#5-cara-kerja-toolkit)
6. [Membaca hasil pemeriksaan](#6-membaca-hasil-pemeriksaan)
7. [Pemecahan masalah](#7-pemecahan-masalah)
8. [Pemeliharaan & pengembangan](#8-pemeliharaan--pengembangan)
9. [Dampak terhadap website](#9-dampak-terhadap-website)
10. [Menjalankan pemeriksaan di komputer sendiri](#10-menjalankan-pemeriksaan-di-komputer-sendiri)
11. [Catatan keamanan pipeline](#11-catatan-keamanan-pipeline)

---

## 1. Isi toolkit

Semua file berada di **root** repositori, sejajar dengan `package.json` dan `next.config.ts`:

```
E-Perpus/
├── .github/
│   ├── workflows/
│   │   └── qa-security.yml      ← "resep" pipeline: kapan & apa yang dijalankan
│   └── dependabot.yml           ← robot pengusul pembaruan versi paket & action
├── .semgrep/
│   └── aturan-proyek.yml        ← 6 aturan Semgrep khusus Next.js
├── .semgrepignore               ← folder yang dilewati Semgrep (node_modules, .next, dll.)
├── trivy.yaml                   ← pengaturan Trivy (tingkat keparahan, folder yang dilewati)
├── tests/
│   ├── ...                      ← tes milik proyek (tidak diubah)
│   └── selenium/
│       ├── conftest.py          ← pengaturan Chrome + screenshot otomatis saat gagal
│       ├── test_smoke.py        ← 5 tes E2E siap pakai + 1 template
│       └── requirements.txt     ← versi Selenium & pytest
├── QA-SECURITY.md               ← dokumen ini
├── app/  lib/  public/ ...      ← kode website (tidak disentuh toolkit)
├── next.config.ts
└── package.json
```

| File | Fungsi |
|---|---|
| `.github/workflows/qa-security.yml` | Inti toolkit. GitHub otomatis membaca semua file `.yml` di folder `.github/workflows/` dan menjalankannya sesuai pemicu yang tertulis |
| `.github/dependabot.yml` | Membuka Pull Request otomatis setiap minggu jika ada versi baru untuk GitHub Actions, paket npm, dan paket Python tes |
| `.semgrep/aturan-proyek.yml` | Aturan pemeriksaan kode yang dibuat khusus untuk pola rawan di Next.js |
| `.semgrepignore` | Daftar folder yang tidak perlu dipindai (hasil build, dependensi) |
| `trivy.yaml` | Mengatur agar Trivy hanya melaporkan temuan HIGH/CRITICAL yang sudah ada perbaikannya |
| `tests/selenium/*` | Skrip uji end-to-end yang membuka aplikasi di Chrome tanpa layar |

---

## 2. Syarat sebelum memasang

- Kode sumber berada di repositori GitHub.
- Proyek adalah **Next.js** dengan `package.json` yang punya skrip `build`.
- File **`package-lock.json`** ikut ter-commit. Pipeline memakai `npm ci`, yang mewajibkan file ini.
- Anda punya akses tulis ke repositori.

---

## 3. Cara memasang ke GitHub

Ada tiga cara. **Cara A** tidak butuh terminal sama sekali.

### ⚠️ Dua kesalahan yang paling sering terjadi

1. **File terbungkus folder lain**, misalnya `qa-security-kit/.github/workflows/...`. GitHub **hanya** mendeteksi workflow yang lokasinya persis `.github/workflows/` di root. Kalau terbungkus, tab Actions akan tetap menampilkan *"No workflows found"*.
2. **Folder berawalan titik tidak ikut terunggah.** Fitur *Upload files* (seret-lepas) di situs GitHub **melewatkan folder yang namanya diawali titik**, seperti `.github` dan `.semgrep`, walaupun *Hidden items* di komputer sudah ditampilkan. File-file di dalam kedua folder itu harus dibuat dengan **Create new file** (lihat langkah A3).

### Cara A: lewat situs GitHub (tanpa terminal)

#### A1. Siapkan file di komputer

1. Ekstrak file zip toolkit.
2. Tampilkan file tersembunyi:
   - **Windows 11:** File Explorer → **View → Show → Hidden items**
   - **Windows 10:** File Explorer → tab **View** → centang **Hidden items**
   - **Mac:** di Finder, tekan **Cmd + Shift + .** (titik)
3. Pastikan isi folder hasil ekstrak adalah: `.github`, `.semgrep`, `tests`, `.semgrepignore`, `trivy.yaml`, dan file dokumentasi.

#### A2. Unggah file dan folder biasa (seret-lepas)

1. Buka repositori di github.com, tab **Code**, di **root** (halaman yang menampilkan `app`, `lib`, `package.json`). Jangan masuk ke folder mana pun.
2. Klik **Add file → Upload files**.
3. Buka folder hasil ekstrak di File Explorer. Pilih **`tests`**, **`.semgrepignore`**, **`trivy.yaml`**, dan **`QA-SECURITY.md`**, lalu **seret** semuanya ke kotak unggah. Jangan pakai tombol *choose your files*, karena tombol itu tidak bisa memilih folder.
4. Periksa daftar yang muncul. Harus ada entri seperti `tests/selenium/test_smoke.py`, lengkap dengan nama foldernya.
5. Isi pesan commit, misalnya `Tambah konfigurasi QA`, pilih **Commit directly to the main branch**, lalu klik **Commit changes**.

Folder `tests/` yang sudah ada **tidak tertimpa**. GitHub hanya menambahkan subfolder `selenium/`.

#### A3. Buat file di folder berawalan titik (Create new file)

Untuk **setiap baris** tabel di bawah, ulangi langkah ini:

1. Di tab **Code** (root), klik **Add file → Create new file**.
2. Di kotak **Name your file...**, ketik path dari kolom kedua **persis sama**, termasuk titik di depannya. Setiap kali Anda mengetik `/`, GitHub otomatis membuat foldernya.
3. Di komputer, klik kanan file yang bersangkutan, pilih **Open with → Notepad**, lalu tekan **Ctrl + A** dan **Ctrl + C**.
4. Di GitHub, klik area editor dan tekan **Ctrl + V**.
5. Klik **Commit changes...** → **Commit directly to the main branch** → **Commit changes**.

| Urutan | Ketik path ini di GitHub | Salin isi dari |
|---|---|---|
| 1 | `.semgrep/aturan-proyek.yml` | folder `.semgrep` |
| 2 | `.github/dependabot.yml` | folder `.github` |
| 3 | `.github/workflows/qa-security.yml` | folder `.github/workflows` |

**Workflow (nomor 3) dibuat paling akhir.** Begitu file itu masuk, pemeriksaan pertama langsung berjalan, dan semua file pendukungnya harus sudah ada saat itu.

### Cara B: lewat Git di terminal

```bash
# 1. Masuk ke folder proyek dan ambil perubahan terbaru
cd path/ke/E-Perpus
git pull

# 2. Ekstrak zip langsung ke folder proyek
#    Windows (PowerShell):
#      Expand-Archive -Path "$HOME\Downloads\qa-security-kit-nextjs.zip" -DestinationPath . -Force
#    Mac/Linux:
#      unzip ~/Downloads/qa-security-kit-nextjs.zip -d .

# 3. Periksa — yang muncul harus .github/, .semgrep/, tests/selenium/, dll.
git status

# 4. Commit dan kirim
git add .github .semgrep .semgrepignore trivy.yaml tests/selenium QA-SECURITY.md
git commit -m "Tambah pipeline QA & security"
git push
```

Cara ini tidak terkena masalah folder berawalan titik.

### Cara C: lewat GitHub Desktop

1. Ekstrak isi zip ke folder proyek di komputer.
2. Buka GitHub Desktop. Semua file baru akan terdaftar di panel *Changes*.
3. Tulis pesan commit, klik **Commit to main**, lalu **Push origin**.

### Memastikan pemasangan berhasil

1. **Tab Code:** di root ada `.github`, `.semgrep`, `.semgrepignore`, `trivy.yaml`, dan folder `tests` yang berisi `selenium`. Klik `.github` → `workflows`, dan pastikan `qa-security.yml` ada di sana.
2. **Tab Actions:** di panel kiri, bagian *Workflows*, muncul **QA & Security**.
3. Biasanya sudah ada run yang berjalan (titik kuning). Kalau belum ada, klik **QA & Security → Run workflow → Run workflow**.

---

## 4. Pengaturan setelah memasang

### 4.1 Mendaftarkan variabel lingkungan (.env)

File `.env.local` di komputer **tidak ikut** ke GitHub. Kalau website butuh variabel seperti URL database, secret login, atau kunci API, pipeline tidak akan bisa menjalankan aplikasi tanpa variabel itu (biasanya muncul sebagai **HTTP 500**).

1. Buka **Settings → Secrets and variables → Actions**.
2. Untuk nilai **rahasia** (password database, secret autentikasi), pakai tab **Secrets → New repository secret**. Untuk nilai **biasa** (URL API publik), pakai tab **Variables → New repository variable**.
3. Edit `.github/workflows/qa-security.yml` (ikon pensil). Di job `build-e2e`, cari blok `env:` lalu tambahkan atau buka komentar barisnya:
   ```yaml
       env:
         BASE_URL: http://localhost:3000
         NEXT_TELEMETRY_DISABLED: "1"
         DATABASE_URL: ${{ secrets.DATABASE_URL_TEST }}
         AUTH_SECRET: ${{ secrets.AUTH_SECRET_TEST }}
         NEXT_PUBLIC_API_URL: ${{ vars.NEXT_PUBLIC_API_URL }}
   ```
4. Commit. Pipeline akan berjalan ulang.

> Selalu gunakan database atau layanan **staging/test**, jangan produksi. Tes E2E membuka aplikasi sungguhan dan bisa memicu aksi seperti menulis data.

Nilai secret otomatis disamarkan menjadi `***` di log, sehingga tidak terlihat oleh siapa pun yang membaca hasil pemeriksaan.

### 4.2 Mode transisi (hanya melapor)

Pada pemasangan pertama, proyek yang sudah berjalan biasanya langsung punya banyak temuan. Agar pekerjaan tidak terhambat, ubah baris ini di bagian atas workflow:

```yaml
FAIL_ON_FINDINGS: "false"
```

| Nilai | Perilaku |
|---|---|
| `"true"` (bawaan) | Temuan ERROR (Semgrep) atau HIGH/CRITICAL (Trivy) menggagalkan pipeline |
| `"false"` | Semgrep dan Trivy hanya melapor. Lint, build, dan tes E2E tetap bisa menggagalkan pipeline |

Bereskan temuan secara bertahap, lalu kembalikan ke `"true"`.

### 4.3 Mengunci cabang utama (opsional, disarankan)

Agar kode yang gagal pemeriksaan tidak bisa digabung ke `main`:

1. **Settings → Branches → Add branch ruleset** (atau *Add rule*).
2. Terapkan ke cabang `main`.
3. Centang **Require status checks to pass**, lalu pilih ketiga job: `SAST · Semgrep`, `SCA · Trivy`, dan `Build & E2E · Selenium`.

Setelah itu, tombol **Merge** di Pull Request terkunci selama masih ada silang merah.

---

## 5. Cara kerja toolkit

### 5.1 Gambaran besar

```mermaid
flowchart TD
    A["Push kode / Pull Request / Jadwal Senin 02.00 WIB"] --> B["GitHub membaca .github/workflows/qa-security.yml"]
    B --> C["GitHub menyalakan komputer Ubuntu sementara (runner)"]
    C --> D["SAST · Semgrep<br/>periksa kode sumber"]
    C --> E["SCA · Trivy<br/>periksa paket & secret"]
    C --> F["Build & E2E · Selenium<br/>jalankan & uji aplikasi"]
    D --> G{"Gerbang kualitas"}
    E --> G
    F --> G
    G -->|semua lolos| H["✅ Centang hijau"]
    G -->|ada temuan serius| I["❌ Silang merah + laporan"]
```

### 5.2 Istilah dasar GitHub Actions

| Istilah | Perumpamaan | Penjelasan |
|---|---|---|
| **Workflow** | SOP tertulis | File `qa-security.yml`. GitHub otomatis membaca semua file `.yml` di `.github/workflows/` |
| **Trigger** (`on:`) | Kapan SOP dijalankan | Push, Pull Request, jadwal, atau tombol manual |
| **Runner** | Ruang kerja pinjaman | Komputer Linux baru yang disiapkan GitHub. Kode disalin ke sana, dikerjakan, lalu komputernya **dihapus total** setelah selesai |
| **Job** | Satu petugas | Toolkit ini punya 3 job. Masing-masing mendapat runner sendiri, jadi ketiganya berjalan **bersamaan** |
| **Step** | Daftar tugas petugas | Langkah dalam satu job dijalankan **berurutan**. Kalau satu langkah gagal, langkah berikutnya dilewati, kecuali langkah bertanda `if: always()` seperti menyimpan laporan |
| **Action** (`uses:`) | Alat siap pakai | Alat buatan GitHub atau pihak lain, misalnya untuk menyalin kode (`actions/checkout`) atau memasang Node.js |
| **Secret** | Brankas | Nilai rahasia yang disimpan terenkripsi dan disamarkan di log |
| **Artifact** | Arsip bukti | File laporan yang disimpan setelah run selesai dan bisa diunduh |

### 5.3 Kapan pipeline berjalan

| Pemicu | Keterangan |
|---|---|
| `push` ke `main`, `master`, atau `develop` | Setiap commit ke cabang-cabang ini |
| `pull_request` | Setiap Pull Request dibuat atau diperbarui |
| `schedule` setiap **Senin 02.00 WIB** | Walaupun kode tidak berubah. Gunanya menangkap celah keamanan baru yang diumumkan minggu itu |
| `workflow_dispatch` | Manual lewat **Actions → QA & Security → Run workflow** |

Kalau Anda push lagi sebelum run sebelumnya selesai, run yang lama otomatis dibatalkan (`concurrency`) supaya tidak membuang kuota.

### 5.4 Job 1: SAST · Semgrep

**SAST** (*Static Application Security Testing*) memeriksa **kode sumber tanpa menjalankannya**, mirip meneliti isi berkas sebelum dilimpahkan.

**Langkah-langkahnya:**

| Step | Yang terjadi |
|---|---|
| `actions/checkout` | Menyalin kode repositori ke runner |
| `actions/setup-python` | Memasang Python, karena Semgrep berbasis Python |
| Pasang Semgrep | Memasang Semgrep versi tetap (`SEMGREP_VERSION`) |
| Pindai kode sumber | Menjalankan ruleset publik dan aturan khusus proyek, lalu menyimpan hasilnya ke `semgrep.sarif` |
| Ringkasan & gerbang kualitas | Menghitung temuan, menulis ringkasan, lalu memutuskan lolos atau gagal |
| Unggah ke tab Security GitHub | Mengirim temuan ke **Security → Code scanning** (dilewati tanpa error kalau fitur ini tidak tersedia di repo privat) |
| Simpan laporan | Menyimpan `semgrep.sarif` sebagai artifact `laporan-semgrep` selama 30 hari |

**Ruleset publik yang dipakai:** `p/javascript`, `p/typescript`, `p/react`, `p/secrets`, dan `p/owasp-top-ten`.

**Aturan khusus Next.js** (`.semgrep/aturan-proyek.yml`):

| Aturan | Tingkat | Yang ditangkap | Kenapa berbahaya |
|---|---|---|---|
| `next-public-env-rahasia` | 🔴 ERROR | `process.env.NEXT_PUBLIC_*` yang namanya mengandung SECRET, SERVICE, PRIVATE, PASSWORD, atau TOKEN | Semua variabel berawalan `NEXT_PUBLIC_` ikut dibundel ke JavaScript yang diunduh browser, sehingga siapa pun bisa membacanya |
| `service-role-di-client-component` | 🔴 ERROR | Kata `service_role` di file berawalan `"use client"` | Kunci ini melewati seluruh pembatasan akses database. Di kode server, pemakaiannya sah dan tidak ditandai |
| `eval-atau-function-dinamis` | 🔴 ERROR | `eval()` dan `new Function()` | Menjalankan teks sebagai kode, sehingga rawan disusupi |
| `env-server-di-client-component` | 🟡 WARNING | `process.env.X` tanpa awalan `NEXT_PUBLIC_` di Client Component | Nilainya `undefined` di browser. Kalau berisi rahasia, tempatnya bukan di sini |
| `react-html-tanpa-sanitasi` | 🟡 WARNING | `dangerouslySetInnerHTML` tanpa `DOMPurify.sanitize()` | Celah XSS kalau isinya berasal dari database atau input pengguna |
| `data-sensitif-di-localstorage` | 🟡 WARNING | `localStorage.setItem` dengan kunci bernama token, password, atau secret | Bisa dicuri lewat XSS. Gunakan cookie `httpOnly` |

**Gerbang kualitas:**
- Temuan **ERROR** menggagalkan job (kalau `FAIL_ON_FINDINGS: "true"`).
- Temuan **WARNING** hanya dilaporkan.
- Kalau ada aturan yang **gagal dimuat** (misalnya file `.semgrep/aturan-proyek.yml` rusak atau tidak ada), job **selalu gagal**. Ini mencegah aturan yang rusak diam-diam dianggap "aman".

### 5.5 Job 2: SCA · Trivy

**SCA** (*Software Composition Analysis*) memeriksa **komponen buatan pihak lain** yang dipakai aplikasi, mirip memeriksa barang bukti yang datang dari luar.

**Yang dipindai:**

| Pemindai | Memeriksa |
|---|---|
| `vuln` | Setiap paket di `package-lock.json` dicocokkan dengan database celah keamanan publik (CVE) |
| `secret` | Password, token, atau API key yang tidak sengaja ter-commit ke repositori |
| `misconfig` | Pengaturan Dockerfile, Kubernetes, dan sejenisnya |

**Langkah-langkahnya:**

| Step | Yang terjadi |
|---|---|
| Pasang Trivy (versi tetap + verifikasi checksum) | Mengunduh Trivy dari rilis resmi, lalu mencocokkan sidik jari SHA-256-nya. Kalau tidak cocok, job berhenti (lihat [bagian 11](#11-catatan-keamanan-pipeline)) |
| Pindai repositori | Menjalankan pemindaian dan menyimpan hasilnya ke `trivy-fs.json` |
| Ringkasan & gerbang kualitas | Menampilkan **tabel lengkap** dan **ringkasan per paket**, lalu memutuskan lolos atau gagal |
| Build & pindai image Docker | Hanya berjalan kalau ada `Dockerfile`. Kalau tidak ada, dilewati |
| Unggah ke tab Security GitHub | Mengirim temuan ke **Security → Code scanning** |
| Simpan laporan | Artifact `laporan-trivy` (JSON + SARIF) selama 30 hari |

**Contoh ringkasan per paket** yang tampil di log:

```
next 15.3.1 → perbarui ke: 15.3.6 (3 celah: CRITICAL, HIGH)
xlsx 0.18.5 → perbarui ke: 0.19.3 / 0.20.2 (2 celah: HIGH)
```

**Gerbang kualitas:** Trivy hanya melaporkan temuan **HIGH** dan **CRITICAL** yang **sudah ada perbaikannya** (`ignore-unfixed: true` di `trivy.yaml`), jadi setiap temuan selalu bisa ditindaklanjuti. Satu temuan saja sudah cukup untuk menggagalkan job (kalau `FAIL_ON_FINDINGS: "true"`).

### 5.6 Job 3: Build & E2E · Selenium

**E2E** (*End-to-End*) berarti menguji aplikasi **secara utuh dari sisi pengguna**: aplikasi benar-benar dijalankan dan dibuka di browser.

```mermaid
flowchart LR
    A["npm ci"] --> B["Lint"] --> C["Unit test"] --> D["next build"] --> E["next start<br/>port 3000"] --> F["Chrome headless<br/>+ Selenium"] --> G["Laporan &<br/>screenshot"]
```

**Langkah-langkahnya:**

| Step | Yang terjadi |
|---|---|
| `actions/setup-node` | Memasang Node.js 22 dan mengaktifkan cache npm |
| Pasang dependensi | `npm ci`, yang memasang paket persis sesuai `package-lock.json` |
| Lint | `npm run lint` (dilewati kalau skrip ini tidak ada) |
| Unit test | `npm test` (dilewati kalau skrip ini tidak ada) |
| Build produksi | `npm run build` (`next build`) |
| Jalankan aplikasi | `next start -p 3000`, lalu menunggu sampai aplikasi merespons (maksimal 60 detik) |
| Pasang Selenium & pytest | Sesuai `tests/selenium/requirements.txt` |
| Uji E2E | Menjalankan semua tes di `tests/selenium/` dengan Chrome tanpa layar |
| Tampilkan log server Next.js | **Hanya kalau ada yang gagal.** Menampilkan baris error dari server, lalu isi lengkap `server.log` |
| Simpan screenshot & laporan E2E | Artifact `laporan-e2e` berisi screenshot, HTML halaman, dan `server.log`, disimpan 14 hari |

**Tes yang dijalankan** (`tests/selenium/test_smoke.py`):

| Tes | Yang dipastikan |
|---|---|
| `test_halaman_utama_terbuka` | Halaman tampil (tidak blank), tidak muncul halaman error Next.js, dan `<title>` terisi |
| `test_tidak_ada_error_javascript` | Tidak ada error di console browser |
| `test_rute_tidak_dikenal_menampilkan_404` | URL yang tidak ada menampilkan halaman 404 dengan status HTTP 404 |
| `test_header_keamanan` | Saran header keamanan HTTP. **Hanya peringatan**, tidak menggagalkan pipeline |
| `test_tidak_ada_kunci_rahasia_di_bundle` | File JavaScript di `/_next/static/` tidak berisi JWT `service_role` atau private key |
| `test_alur_utama_cari_buku` | **Template** (dilewati). Sesuaikan selector-nya dengan alur E-Perpus, lalu hapus baris `@pytest.mark.skip` |

Kalau sebuah tes gagal, `conftest.py` otomatis menyimpan **screenshot** dan **HTML halaman** saat itu sebagai bukti.

### 5.7 Perkiraan waktu satu run

| Waktu | Yang terjadi |
|---|---|
| Detik ke-0 | GitHub menerima push dan menemukan workflow |
| Detik ke-5 sampai 30 | Status *Queued*: GitHub menyiapkan 3 runner |
| Menit ke-1 sampai 2 | Semgrep dan Trivy selesai |
| Menit ke-1 sampai 4 | Build & E2E selesai (biasanya job paling lama) |
| Sekitar menit ke-3 sampai 5 | Status akhir ditetapkan |

Karena ketiga job berjalan paralel, total waktunya kurang lebih sama dengan job yang paling lama.

---

## 6. Membaca hasil pemeriksaan

### 6.1 Di mana melihat status

| Tempat | Yang terlihat |
|---|---|
| **Tab Actions** | Daftar semua run. 🟡 sedang berjalan, ✅ lolos, ❌ gagal, ⊘ dibatalkan |
| **Halaman Pull Request** | Kotak status di dekat tombol Merge: *All checks have passed* atau *Some checks were not successful* |
| **Halaman utama repo / daftar commit** | Ikon kecil di samping setiap commit |
| **Email** | GitHub mengirim email kalau run yang Anda picu gagal |

Centang **Vercel** di daftar status berasal dari layanan deploy, bukan dari toolkit ini.

### 6.2 Dua halaman yang berbeda

Di dalam sebuah run ada dua jenis halaman:

| Halaman | Cara membuka | Isinya |
|---|---|---|
| **Summary** | Klik **Summary** (ikon rumah) di **paling atas** panel kiri | Diagram ketiga job, **tabel ringkasan** Semgrep dan Trivy, serta daftar **Artifacts** di bagian bawah |
| **Log job** | Klik nama job di panel kiri | Output setiap langkah. Langkah yang gagal ditandai ❌ dan bisa diklik untuk dibuka |

### 6.3 Langkah menindaklanjuti silang merah

1. Buka run yang gagal di tab **Actions**.
2. Lihat job mana yang bertanda ❌.
3. Buka langkah yang gagal sesuai tabel ini:

   | Job | Buka langkah ini | Cari bagian |
   |---|---|---|
   | SAST · Semgrep | Ringkasan & gerbang kualitas | Daftar `ERROR`/`WARNING` beserta file:baris |
   | SCA · Trivy | Ringkasan & gerbang kualitas | **RINGKASAN PER PAKET** |
   | Build & E2E | Langkah yang ❌ pertama kali. Kalau yang gagal Uji E2E, buka **Tampilkan log server Next.js** | **BARIS YANG MENGANDUNG ERROR** |

4. Perbaiki di komputer, lalu push. Pipeline berjalan ulang otomatis.
5. Kalau kegagalan disebabkan gangguan sementara (misalnya koneksi putus), klik **Re-run jobs** di pojok kanan atas halaman run.

### 6.4 Mengunduh laporan lengkap

Di halaman **Summary**, gulir ke bagian **Artifacts**:

| Artifact | Isi |
|---|---|
| `laporan-semgrep` | `semgrep.sarif`, laporan lengkap Semgrep |
| `laporan-trivy` | `trivy-fs.json` dan `trivy-fs.sarif` |
| `laporan-e2e` | Screenshot dan HTML setiap tes yang gagal, `junit.xml`, dan `server.log` |

---

## 7. Pemecahan masalah

| Gejala | Penyebab | Solusi |
|---|---|---|
| Tab Actions: *"No workflows found"* | File workflow tidak berada persis di `.github/workflows/` pada cabang utama | Periksa lokasi file di tab Code. Hapus folder pembungkus kalau ada, lalu buat ulang file dengan **Create new file** ([langkah A3](#a3-buat-file-di-folder-berawalan-titik-create-new-file)) |
| `.github` / `.semgrep` tidak ikut saat seret-lepas | Upload GitHub melewatkan folder berawalan titik | Pakai **Create new file**, Git, atau GitHub Desktop |
| Workflow ada, tapi tidak berjalan saat push | Nama cabang utama bukan `main`, `master`, atau `develop` | Tambahkan nama cabang Anda di `branches:`, atau jalankan manual dengan **Run workflow** |
| Semgrep: `gagal memuat sebagian aturan` atau `semgrep.sarif tidak ada` | File `.semgrep/aturan-proyek.yml` tidak ada atau isinya salah | Buat ulang file tersebut. Baris pertamanya harus `# Aturan Semgrep khusus proyek Next.js` |
| Semgrep: `menemukan N temuan tingkat ERROR` | Ada kode rawan | Lihat file:baris di ringkasan dan perbaiki. Kalau temuan itu keliru (*false positive*), tambahkan `// nosemgrep: <id-aturan>` beserta alasannya |
| Trivy: `menemukan N temuan HIGH/CRITICAL` | Paket npm punya celah yang sudah ada perbaikannya | Lihat **RINGKASAN PER PAKET**, lalu jalankan `npm audit fix` di komputer (lihat catatan di bawah tabel) |
| Trivy menandai paket `xlsx` (SheetJS) | Versi terakhir `xlsx` di registry npm adalah 0.18.5. Versi yang sudah diperbaiki hanya tersedia di CDN SheetJS | Lihat [catatan khusus xlsx](#catatan-khusus-paket-xlsx-sheetjs) |
| Build & E2E gagal di **Lint** | Ada error ESLint | Jalankan `npm run lint` di komputer, lalu perbaiki |
| Build & E2E gagal di **Build produksi** | Ada error saat `next build`, sering karena variabel env tidak ada | Baca pesan error-nya, lalu daftarkan variabel yang kurang ([bagian 4.1](#41-mendaftarkan-variabel-lingkungan-env)) |
| Semua tes E2E gagal dan muncul **HTTP 500** | Server Next.js error saat dijalankan. Paling sering karena variabel env (URL database, secret auth) belum didaftarkan | Buka langkah **Tampilkan log server Next.js**, baca baris error-nya, lalu daftarkan variabel yang dibutuhkan |
| `test_header_keamanan` gagal dengan `HTTPError 500` | Akibat dari error 500 di atas, bukan masalah header | Selesaikan error 500-nya. Tes ini akan kembali hanya memberi peringatan |
| Aplikasi tidak bisa diakses (`Aplikasi tidak bisa diakses`) | `next start` gagal berjalan | Isi `server.log` langsung ditampilkan di log langkah tersebut |

**Catatan `npm audit fix`:** jangan pakai `npm audit fix --force` sebelum dicek. Opsi itu bisa menaikkan versi mayor (misalnya Next.js 15 ke 16) dan berisiko merusak aplikasi. Selalu jalankan `npm run build` dan coba fitur-fitur utama setelah memperbarui paket.

### Catatan khusus paket `xlsx` (SheetJS)

SheetJS tidak lagi menerbitkan versi baru ke registry npm. Versi yang sudah diperbaiki didistribusikan lewat CDN resminya:

```bash
npm rm xlsx
npm i --save https://cdn.sheetjs.com/xlsx-0.20.3/xlsx-0.20.3.tgz
npm ls xlsx          # pastikan yang terpasang versi dari CDN
npm run build
```

Kode tidak perlu diubah, karena `import * as XLSX from "xlsx"` tetap berfungsi. Setelah itu, uji fitur impor atau ekspor Excel. Dependabot **tidak** memperbarui paket ini secara otomatis, jadi periksa versi terbaru secara berkala di [cdn.sheetjs.com](https://cdn.sheetjs.com).

---

## 8. Pemeliharaan & pengembangan

### 8.1 Pull Request dari Dependabot

Dependabot membuka Pull Request setiap minggu kalau ada versi baru untuk:
- GitHub Actions (memperbarui SHA dan komentar versinya),
- paket npm,
- paket Python di `tests/selenium/`.

Usulan baru menunggu **7 hari** sejak rilis (`cooldown`), untuk memberi waktu komunitas menemukan rilis yang ternyata berbahaya. Setiap PR Dependabot ikut diperiksa pipeline. **Gabungkan hanya PR yang bercentang hijau.**

### 8.2 Memperbarui versi Trivy

1. Buka halaman rilis Trivy di GitHub dan pilih versi baru. Sebaiknya tunggu beberapa hari setelah rilis.
2. Unduh file `trivy_<versi>_checksums.txt` dari halaman rilis tersebut, lalu cari baris `trivy_<versi>_Linux-64bit.tar.gz`.
3. Di workflow, perbarui **dua** baris sekaligus:
   ```yaml
   TRIVY_VERSION: "<versi baru>"
   TRIVY_SHA256: "<checksum dari file checksums.txt>"
   ```

### 8.3 Menambah tes E2E

Tambahkan fungsi baru berawalan `test_` di `tests/selenium/test_smoke.py`, atau buat file baru `tests/selenium/test_<nama>.py`. Agar tes tidak mudah rusak saat tampilan berubah, beri atribut `data-testid` pada elemen penting di komponen React:

```tsx
<input data-testid="input-cari" />
<button data-testid="tombol-cari">Cari</button>
```

Lalu pilih elemen tersebut di tes:

```python
driver.find_element(By.CSS_SELECTOR, "[data-testid='input-cari']")
```

### 8.4 Menambahkan header keamanan

Untuk mengatasi peringatan dari `test_header_keamanan`, tambahkan konfigurasi ini di `next.config.ts`:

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

### 8.5 Menerima risiko secara sadar

Kalau ada CVE yang tidak berdampak pada aplikasi (misalnya paket hanya dipakai saat pengembangan), buat file `.trivyignore` di root:

```
# Paket hanya dipakai saat dev, tidak ikut ke produksi — ditinjau 2026-12-19
CVE-2025-12345
```

Selalu tulis alasan dan tanggal peninjauannya.

### 8.6 Menghentikan sementara

Buka **Actions → QA & Security**, klik **⋯** di kanan atas, lalu pilih **Disable workflow**. Untuk menyalakannya lagi, pilih **Enable workflow**.

---

## 9. Dampak terhadap website

| Pertanyaan | Jawaban |
|---|---|
| Apakah file toolkit ikut ke website? | **Tidak.** Next.js tidak memakai file-file ini saat build, dan Vercel tetap men-deploy seperti biasa |
| Apakah silang merah menghalangi deploy? | **Tidak.** Vercel dan pipeline berjalan terpisah. Merge baru terkunci kalau Anda mengaktifkan *branch protection* ([bagian 4.3](#43-mengunci-cabang-utama-opsional-disarankan)) |
| Apakah tes menyentuh website atau database asli? | **Tidak.** Aplikasi dijalankan di komputer sementara milik GitHub yang dihapus setelah selesai. Database asli hanya tersentuh kalau Anda sendiri mendaftarkan kredensial produksi, dan itu **tidak boleh** dilakukan |
| Apa yang bisa mengubah website? | Hanya **perbaikan yang Anda lakukan sendiri**, misalnya memperbarui paket. Uji dulu dengan `npm run build` sebelum push |
| Apakah pipeline menyebabkan celah keamanan? | **Tidak.** Celah yang ditemukan Trivy atau Semgrep sudah ada sebelumnya. Pipeline hanya memperlihatkannya |

Untuk repositori privat, GitHub Actions memakai kuota menit gratis bulanan akun Anda.

---

## 10. Menjalankan pemeriksaan di komputer sendiri

### Tes E2E Selenium

```bash
npm run build
npx next start -p 3000                # biarkan berjalan di terminal ini

# di terminal lain
pip install -r tests/selenium/requirements.txt
pytest tests/selenium -v
```

| Variabel | Fungsi |
|---|---|
| `HEADED=1` | Menampilkan jendela browser agar proses tes bisa dilihat |
| `BASE_URL=...` | Mengarahkan tes ke alamat lain, misalnya server staging Anda sendiri |
| `CHROMEDRIVER=/path/ke/chromedriver` | Dipakai kalau jaringan memblokir unduhan driver otomatis |

### Semgrep

```bash
pip install semgrep==1.190.0
semgrep scan --config p/react --config .semgrep/ --metrics off
```

### Trivy

```bash
trivy fs . --config trivy.yaml
```

### Cek paket npm

```bash
npm audit
```

---

## 11. Catatan keamanan pipeline

Pipeline keamanan juga harus aman. Toolkit ini menerapkan beberapa lapis pengaman:

| Pengaman | Penjelasan |
|---|---|
| **Action dipatok ke commit SHA** | Setiap `uses:` menunjuk ke sidik jari commit (contoh: `actions/checkout@3d3c42e…`), bukan tag seperti `@v7`. Tag bisa dipindahkan ke kode lain oleh penyerang yang mencuri akun pembuatnya, sedangkan SHA tidak bisa diubah |
| **Trivy dipasang manual + verifikasi checksum** | Pipeline sengaja **tidak** memakai `aquasecurity/trivy-action`. Pada 19 Maret 2026, tag-tag action tersebut sempat dibajak dan diarahkan ke malware pencuri kredensial. Trivy diunduh dari rilis resmi dengan versi tetap, lalu sidik jari SHA-256-nya dicocokkan sebelum dipakai |
| **Izin token minimum** | Default `contents: read`. Izin `security-events: write` hanya diberikan ke job yang perlu mengunggah laporan |
| **`persist-credentials: false`** | Token GitHub tidak tertinggal di folder kerja setelah kode disalin |
| **Jeda 7 hari untuk pembaruan** | Dependabot tidak langsung mengusulkan rilis yang baru keluar |
| **Secret disamarkan** | Nilai dari GitHub Secrets tampil sebagai `***` di semua log |

---

## Referensi

- [Dokumentasi GitHub Actions](https://docs.github.com/actions)
- [Dokumentasi Semgrep](https://semgrep.dev/docs)
- [Dokumentasi Trivy](https://trivy.dev)
- [Dokumentasi Selenium](https://www.selenium.dev/documentation/)
- [Dokumentasi Dependabot](https://docs.github.com/code-security/dependabot)
