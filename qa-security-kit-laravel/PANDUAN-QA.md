# Panduan Pipeline QA & Security (PHP + Laravel)

Pipeline ini berjalan otomatis setiap kali ada *push* ke `main`, `master`, atau `develop`, setiap *pull request*, dan setiap Senin pukul 02:00 WIB. Ada tiga pekerjaan yang berjalan paralel:

| Job | Tool | Yang diperiksa | Kapan gagal |
|---|---|---|---|
| **SAST · Semgrep** | Semgrep 1.190.0 | Kode PHP, Blade, JavaScript, ditambah pengecekan file `.env` yang ter-commit | Ada temuan tingkat ERROR, atau `.env` ikut ter-commit |
| **SCA · Trivy** | Trivy 0.77.0 | `composer.lock`, `package-lock.json`, secret, Dockerfile | Ada temuan HIGH/CRITICAL yang sudah ada perbaikannya |
| **Build & E2E · Selenium** | PHP 8.3, Composer, PHPUnit/Pest, Selenium | Instalasi, migrasi, unit/feature test, lalu aplikasi dibuka di Chrome | Salah satu langkah gagal, atau ada tes E2E yang gagal |

## Letak file yang benar

Semua file harus berada di **root** repositori, sejajar dengan `artisan` dan `composer.json`. Jangan dibungkus folder lain:

```
proyek-laravel/
├── .github/
│   ├── workflows/qa-security.yml   ← pipeline utama
│   └── dependabot.yml
├── .semgrep/aturan-proyek.yml      ← 8 aturan khusus Laravel
├── .semgrepignore
├── trivy.yaml
├── tests/
│   ├── Feature/  Unit/             ← tes PHPUnit bawaan Laravel (tidak diubah)
│   └── selenium/
│       ├── conftest.py
│       ├── test_smoke.py
│       └── requirements.txt
├── PANDUAN-QA.md
├── app/  config/  database/  resources/  routes/ ...
├── artisan
└── composer.json
```

Tes Selenium berada di `tests/selenium/`. PHPUnit hanya membaca `tests/Feature` dan `tests/Unit`, jadi keduanya tidak saling mengganggu.

## Cara memasang

1. Ekstrak zip. Isinya sudah langsung untuk root, tanpa folder pembungkus.
2. Unggah ke root repositori. Pilih salah satu cara:
   - **Git:** salin isi zip ke folder proyek, lalu `git add .github .semgrep .semgrepignore trivy.yaml tests/selenium PANDUAN-QA.md`, kemudian commit dan push.
   - **Situs GitHub:** pakai **Add file → Create new file** untuk setiap file. Ketik nama lengkap beserta foldernya, misalnya `.github/workflows/qa-security.yml`. Mulai dari file workflow.
3. **Cocokkan versi PHP.** Lihat `"php"` di `composer.json`, lalu sesuaikan `PHP_VERSION` di bagian atas workflow. Contohnya `"8.1"` untuk Laravel 9–10, atau `"8.2"`/`"8.3"` untuk Laravel 11–12.
4. Pastikan repositori punya **`.env.example`** dan **`composer.lock`**. Keduanya dibutuhkan pipeline.
5. Buka tab **Actions**. **QA & Security** akan muncul di panel kiri.

## Cara kerja job Build & E2E

1. Memasang PHP beserta ekstensinya, lalu `composer install`.
2. Menyalin `.env.example` menjadi `.env`, lalu `php artisan key:generate`.
3. Membuat database **SQLite sementara**, lalu `php artisan migrate`. Seeder bisa dinyalakan dengan `RUN_SEEDER: "true"`.
4. Kalau ada `package-lock.json`: `npm ci` lalu `npm run build` (Vite/Mix).
5. Menjalankan **`php artisan test`** (tes PHPUnit/Pest milik Anda).
6. Menjalankan aplikasi dengan `php artisan serve` dalam **mode produksi** (`APP_DEBUG=false`).
7. Membuka aplikasi di Chrome headless dan menjalankan tes Selenium.

### Memakai MySQL

Kalau migrasi Anda memakai fitur khusus MySQL (misalnya `ENUM`, `FULLTEXT`, atau perintah `ALTER` mentah), SQLite bisa gagal. Ganti dengan server MySQL sementara. Di job `build-e2e`, tambahkan blok `services:` dan ubah blok `env:`:

```yaml
  build-e2e:
    name: Build & E2E · Selenium
    runs-on: ubuntu-latest
    services:
      mysql:
        image: mysql:8.4
        env:
          MYSQL_DATABASE: testing
          MYSQL_ROOT_PASSWORD: password
        ports: ["3306:3306"]
        options: >-
          --health-cmd="mysqladmin ping -h 127.0.0.1 -ppassword"
          --health-interval=10s --health-timeout=5s --health-retries=10
    env:
      # ...variabel lain tetap...
      DB_CONNECTION: mysql
      DB_HOST: 127.0.0.1
      DB_PORT: 3306
      DB_DATABASE: testing
      DB_USERNAME: root
      DB_PASSWORD: password
```

Tambahkan juga `pdo_mysql` ke daftar `extensions` pada langkah `setup-php`. Password `password` di atas aman dipakai karena database ini hanya hidup selama pipeline berjalan, lalu dihapus.

## Masa transisi

Pada run pertama, proyek yang sudah berjalan biasanya langsung punya banyak temuan. Ubah baris ini di workflow:

```yaml
FAIL_ON_FINDINGS: "false"
```

Dengan pengaturan itu, Semgrep dan Trivy hanya melapor tanpa menggagalkan build. Pengecekan `.env` yang ter-commit, `php artisan test`, dan tes E2E tetap menggagalkan build karena ketiganya menandakan masalah nyata.

## Aturan Semgrep khusus Laravel

| Aturan | Tingkat | Menangkap |
|---|---|---|
| `sql-mentah-dengan-variabel` | ERROR | `DB::select("... $var")`, `->whereRaw('...' . $x)`, `->orderByRaw($request->sort)`, dan sejenisnya (SQL Injection). Query dengan binding `?` tidak ditandai. |
| `eksekusi-perintah-sistem` | ERROR | `exec`/`shell_exec`/`system`/`eval` dengan argumen yang berisi variabel |
| `unserialize-data-tidak-tepercaya` | ERROR | `unserialize()` pada input request |
| `blade-output-tanpa-escape` | WARNING | `{!! $variabel !!}` di file Blade (XSS) |
| `mass-assignment-tanpa-batas` | WARNING | `protected $guarded = [];` |
| `request-all-ke-model` | WARNING | `Model::create($request->all())` dan sejenisnya |
| `env-di-luar-folder-config` | WARNING | `env()` di luar `config/`, yang mengembalikan null setelah `config:cache` |
| `debug-tertinggal` | WARNING | `dd()`, `dump()`, `var_dump()`, `print_r()`, `ray()` |

Selain itu, pipeline memakai ruleset publik `p/php`, `p/javascript`, `p/secrets`, dan `p/owasp-top-ten`.

**Menandai false positive:** tambahkan komentar `// nosemgrep: <id-aturan>` di baris tersebut dan tulis alasannya.

## Tes E2E Selenium

| Tes | Memastikan |
|---|---|
| `test_halaman_utama_terbuka` | Halaman tampil, tidak menampilkan "Server Error" atau stack trace, dan `<title>` terisi |
| `test_tidak_ada_error_javascript` | Tidak ada error di console, termasuk aset CSS/JS yang gagal dimuat |
| `test_rute_tidak_dikenal_menampilkan_404` | URL yang tidak ada menghasilkan HTTP 404 tanpa informasi debug |
| `test_form_punya_token_csrf` | Semua form POST di beranda, `/login`, dan `/register` berisi `@csrf`. Halaman lain bisa ditambahkan lewat env `CSRF_PATHS` |
| `test_file_sensitif_tidak_bisa_diakses` | `/.env`, `/.git/config`, `/storage/logs/laravel.log`, `/telescope`, `/_ignition`, dan sejenisnya tidak terbuka untuk publik |
| `test_cookie_sesi_httponly` | Cookie sesi Laravel memakai `HttpOnly` |
| `test_header_keamanan` | Saran header keamanan HTTP. **Hanya peringatan**, tidak menggagalkan pipeline |
| `test_alur_login` | **Template** login memakai akun uji dari seeder |

### Menguji server staging sungguhan

Di pipeline, aplikasi dijalankan dengan `php artisan serve`, yang hanya menyajikan folder `public/`. Akibatnya, tes file sensitif hampir pasti lolos di sana. Kebocoran `.env` biasanya terjadi di **server asli** yang document root-nya salah diarahkan. Karena itu, jalankan juga tes ini ke server staging Anda:

```bash
pip install -r tests/selenium/requirements.txt
BASE_URL=https://staging.domain-anda.id pytest tests/selenium -v
```

Lakukan ini hanya pada server milik Anda sendiri.

### Menjalankan di komputer sendiri

```bash
php artisan serve --port=8000         # biarkan berjalan di terminal ini

# di terminal lain
pip install -r tests/selenium/requirements.txt
pytest tests/selenium -v              # tambahkan HEADED=1 di depan untuk melihat browsernya
```

## Menambahkan header keamanan

Untuk mengatasi peringatan dari `test_header_keamanan`, buat middleware:

```bash
php artisan make:middleware SecurityHeaders
```

```php
public function handle($request, Closure $next)
{
    $response = $next($request);
    $response->headers->set('X-Content-Type-Options', 'nosniff');
    $response->headers->set('X-Frame-Options', 'SAMEORIGIN');
    $response->headers->set('Referrer-Policy', 'strict-origin-when-cross-origin');
    $response->headers->remove('X-Powered-By');
    return $response;
}
```

Lalu daftarkan middleware tersebut:
- **Laravel 11+:** di `bootstrap/app.php` → `->withMiddleware(fn ($m) => $m->append(\App\Http\Middleware\SecurityHeaders::class))`
- **Laravel 10 ke bawah:** di `$middleware` pada `app/Http/Kernel.php`

## Catatan keamanan pipeline

- **Action dipatok ke commit SHA**, termasuk `shivammathur/setup-php`. Dependabot mengusulkan pembaruan setiap minggu dengan jeda 7 hari, termasuk untuk paket Composer.
- **Trivy dipasang dari rilis resmi dan checksum-nya diverifikasi.** Pipeline sengaja tidak memakai `aquasecurity/trivy-action`.
- **`persist-credentials: false`** dan izin token minimum (`contents: read`).
- Log `storage/logs/` ikut disimpan sebagai artifact untuk membantu debugging. Isinya hanya data uji dari database sementara.

## Menerima risiko secara sadar

Kalau ada CVE yang tidak berdampak pada aplikasi Anda, buat file `.trivyignore`:

```
# Paket hanya dipakai di lingkungan dev — ditinjau 2026-12-18
CVE-2025-12345
```
