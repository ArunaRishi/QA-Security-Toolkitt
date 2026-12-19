"""
Uji E2E dasar (smoke test) untuk aplikasi Laravel.

Tes 1–7 bersifat umum dan langsung bisa dipakai.
Tes 8 adalah TEMPLATE alur login — sesuaikan dengan aplikasi Anda.

Jalankan lokal (aplikasi harus sudah berjalan):
    php artisan serve --port=8000
    pip install -r tests/selenium/requirements.txt
    pytest tests/selenium -v

Tes juga bisa diarahkan ke server STAGING sungguhan, misalnya:
    BASE_URL=https://staging.e-perpus.contoh.id pytest tests/selenium -v
Ini berguna karena tes nomor 5 (file sensitif) paling bermakna di server asli.
"""

import http.cookiejar
import os
import urllib.error
import urllib.request
import warnings
from urllib.parse import urljoin

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

TIMEOUT = 20

# Tanda halaman error / debug Laravel yang tidak boleh terlihat oleh pengguna
TANDA_DEBUG = [
    "Stack trace",
    "vendor/laravel/framework",
    "Illuminate\\",
    "Whoops, looks like something went wrong",
    "_ignition",
    "SQLSTATE[",
]

# Pesan console yang boleh diabaikan (sesuaikan bila perlu)
IGNORED_CONSOLE = [
    "favicon.ico",
]


def ambil(url):
    """GET sederhana yang tidak melempar error untuk status 4xx/5xx."""
    req = urllib.request.Request(url, headers={"User-Agent": "qa-selenium"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", errors="ignore")


def tidak_ada_jejak_debug(teks: str, sumber: str):
    bocor = [t for t in TANDA_DEBUG if t.lower() in teks.lower()]
    assert not bocor, (
        f"{sumber} menampilkan informasi debug ({', '.join(bocor)}). "
        "Pastikan APP_DEBUG=false di server produksi."
    )


def tunggu_halaman_render(driver):
    """Tunggu sampai halaman selesai dimuat dan menampilkan teks."""
    WebDriverWait(driver, TIMEOUT).until(
        lambda d: d.execute_script(
            "return document.readyState === 'complete'"
            " && document.body !== null"
            " && document.body.innerText.trim().length > 0;"
        ),
        message="Halaman tetap kosong (blank page)",
    )
    body = driver.find_element(By.TAG_NAME, "body").text
    assert "Server Error" not in body, "Halaman menampilkan '500 | Server Error'"
    tidak_ada_jejak_debug(driver.page_source, "Halaman")


# 1 ---------------------------------------------------------------------------
def test_halaman_utama_terbuka(driver, base_url):
    status, _, _ = ambil(base_url)
    assert status < 400, f"Halaman utama mengembalikan HTTP {status}"
    driver.get(base_url)
    tunggu_halaman_render(driver)
    assert driver.title.strip(), "Tag <title> kosong"


# 2 ---------------------------------------------------------------------------
def test_tidak_ada_error_javascript(driver, base_url):
    driver.get(base_url)
    tunggu_halaman_render(driver)
    logs = driver.get_log("browser")
    errors = [
        log["message"]
        for log in logs
        if log["level"] == "SEVERE"
        and not any(skip in log["message"] for skip in IGNORED_CONSOLE)
    ]
    assert not errors, "Error di console browser (termasuk aset CSS/JS yang gagal dimuat):\n" + "\n".join(errors)


# 3 ---------------------------------------------------------------------------
def test_rute_tidak_dikenal_menampilkan_404(driver, base_url):
    url = f"{base_url}/rute-yang-tidak-ada-123"
    status, _, html = ambil(url)
    assert status == 404, f"Rute tidak dikenal mengembalikan HTTP {status}, seharusnya 404"
    tidak_ada_jejak_debug(html, "Halaman 404")
    driver.get(url)
    tunggu_halaman_render(driver)


# 4 ---------------------------------------------------------------------------
def test_form_punya_token_csrf(driver, base_url):
    """
    Setiap form POST di Laravel wajib berisi @csrf. Tanpa token itu, form
    akan ditolak (error 419) atau, kalau proteksi CSRF dimatikan, rawan
    disalahgunakan situs lain.
    """
    halaman = [base_url] + [
        f"{base_url}{p}" for p in os.environ.get("CSRF_PATHS", "/login,/register").split(",") if p
    ]
    tanpa_token = []
    for url in halaman:
        status, _, _ = ambil(url)
        if status >= 400:
            continue  # halaman tidak ada di aplikasi ini — lewati
        driver.get(url)
        tunggu_halaman_render(driver)
        for form in driver.find_elements(By.TAG_NAME, "form"):
            method = (form.get_attribute("method") or "get").lower()
            if method != "post":
                continue
            if not form.find_elements(By.CSS_SELECTOR, "input[name='_token']"):
                aksi = form.get_attribute("action") or "(tanpa action)"
                tanpa_token.append(f"{url} → form ke {aksi}")
    assert not tanpa_token, "Form POST tanpa @csrf:\n" + "\n".join(tanpa_token)


# 5 ---------------------------------------------------------------------------
PATH_SENSITIF = [
    "/.env",
    "/.env.backup",
    "/.git/config",
    "/composer.json",
    "/storage/logs/laravel.log",
    "/_ignition/health-check",
    "/telescope",
    "/horizon",
    "/phpinfo.php",
]


def test_file_sensitif_tidak_bisa_diakses(base_url):
    """
    File konfigurasi, log, dan panel debug tidak boleh terbuka ke publik.
    Biasanya terjadi kalau document root server diarahkan ke folder proyek,
    bukan ke folder public/.
    """
    terbuka = []
    for path in PATH_SENSITIF:
        status, _, body = ambil(f"{base_url}{path}")
        if status == 200:
            terbuka.append(f"{path} (HTTP 200)")
        elif path == "/.env" and "APP_KEY=" in body:
            terbuka.append(f"{path} (isi .env terlihat)")
    assert not terbuka, "Path sensitif bisa diakses publik:\n" + "\n".join(terbuka)


# 6 ---------------------------------------------------------------------------
def test_cookie_sesi_httponly(base_url):
    """
    Cookie sesi Laravel harus HttpOnly agar tidak bisa dicuri lewat JavaScript
    (XSS). Cookie XSRF-TOKEN memang sengaja bisa dibaca JavaScript — dikecualikan.
    """
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    try:
        opener.open(base_url, timeout=TIMEOUT)
    except urllib.error.HTTPError:
        pass
    sesi = [c for c in jar if c.name.lower().endswith("session")]
    if not sesi:
        pytest.skip("Halaman utama tidak membuat cookie sesi")
    bermasalah = [c.name for c in sesi if not c.has_nonstandard_attr("HttpOnly")]
    assert not bermasalah, f"Cookie sesi tanpa HttpOnly: {bermasalah} — periksa 'http_only' di config/session.php"


# 7 ---------------------------------------------------------------------------
def test_header_keamanan(base_url):
    """
    Memeriksa header keamanan HTTP. Tidak menggagalkan pipeline — hanya
    memberi peringatan (lihat bagian 'warnings summary' di log pytest).
    """
    _, headers, _ = ambil(base_url)
    headers = {k.lower(): v for k, v in headers.items()}
    saran = []
    if "x-powered-by" in headers:
        saran.append(f"Header 'X-Powered-By: {headers['x-powered-by']}' membocorkan versi PHP — set expose_php=Off di php.ini")
    if "x-content-type-options" not in headers:
        saran.append("Tambahkan 'X-Content-Type-Options: nosniff'")
    if "x-frame-options" not in headers and "frame-ancestors" not in headers.get("content-security-policy", ""):
        saran.append("Tambahkan 'X-Frame-Options: SAMEORIGIN' (mencegah clickjacking)")
    if "referrer-policy" not in headers:
        saran.append("Tambahkan 'Referrer-Policy: strict-origin-when-cross-origin'")
    for s in saran:
        warnings.warn(s)


# 8 ---------------------------------------------------------------------------
@pytest.mark.skip(reason="TEMPLATE — sesuaikan dengan aplikasi Anda, lalu hapus baris ini")
def test_alur_login(driver, base_url):
    """
    Contoh alur login. Akun uji dibuat oleh seeder (set RUN_SEEDER: "true"
    di workflow), dan email/password-nya disimpan di GitHub Secrets:
        E2E_EMAIL, E2E_PASSWORD
    lalu diteruskan lewat blok env: di workflow.
    """
    email = os.environ["E2E_EMAIL"]
    password = os.environ["E2E_PASSWORD"]

    driver.get(f"{base_url}/login")
    tunggu_halaman_render(driver)
    wait = WebDriverWait(driver, TIMEOUT)

    wait.until(EC.element_to_be_clickable((By.NAME, "email"))).send_keys(email)
    driver.find_element(By.NAME, "password").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    wait.until(EC.url_contains("/dashboard"))
    tunggu_halaman_render(driver)
    assert "/login" not in driver.current_url, "Login gagal — masih di halaman login"
