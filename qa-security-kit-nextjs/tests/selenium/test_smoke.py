"""
Uji E2E dasar (smoke test) untuk aplikasi Next.js.

Tes 1–5 bersifat umum dan langsung bisa dipakai.
Tes 6 adalah TEMPLATE alur utama — sesuaikan selector-nya dengan aplikasi Anda.

Jalankan lokal:
    npm run build && npx next start -p 3000
    pip install -r tests/selenium/requirements.txt
    pytest tests/selenium -v
"""

import base64
import json
import re
import urllib.error
import urllib.request
import warnings
from urllib.parse import urljoin

import pytest
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

TIMEOUT = 20
CRASH_GRACE = 2  # detik menunggu kemungkinan crash setelah halaman tampil

# Pesan yang ditampilkan Next.js versi produksi saat komponen React crash di browser
NEXT_CRASH_TEXTS = [
    "Application error: a client-side exception has occurred",  # Next.js 13–15
    "This page couldn",  # Next.js 16+: "This page couldn't load"
]


def _ada_pesan_crash(driver) -> bool:
    body = driver.find_element(By.TAG_NAME, "body").text
    return any(t in body for t in NEXT_CRASH_TEXTS)

# Pesan console yang boleh diabaikan (sesuaikan bila perlu)
IGNORED_CONSOLE = [
    "favicon.ico",
    "Download the React DevTools",
]


def tunggu_halaman_render(driver):
    """Tunggu sampai halaman selesai dimuat dan benar-benar menampilkan teks."""
    WebDriverWait(driver, TIMEOUT).until(
        lambda d: d.execute_script(
            "return document.readyState === 'complete'"
            " && document.body !== null"
            " && document.body.innerText.trim().length > 0;"
        ),
        message="Halaman tetap kosong — aplikasi gagal dirender (blank page)",
    )
    # Crash di komponen client sering muncul sesaat SETELAH render pertama
    # (mis. di useEffect), jadi beri jeda singkat untuk menangkapnya.
    try:
        WebDriverWait(driver, CRASH_GRACE).until(_ada_pesan_crash)
    except TimeoutException:
        return
    pytest.fail("Next.js menampilkan halaman error — ada komponen yang crash di browser")


# 1 ---------------------------------------------------------------------------
def test_halaman_utama_terbuka(driver, base_url):
    driver.get(base_url)
    tunggu_halaman_render(driver)
    assert driver.title.strip(), "Tag <title> kosong — atur metadata di app/layout.tsx"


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
    assert not errors, "Error di console browser:\n" + "\n".join(errors)


# 3 ---------------------------------------------------------------------------
def test_rute_tidak_dikenal_menampilkan_404(driver, base_url):
    """URL yang tidak ada harus menampilkan halaman 404, bukan layar putih atau crash."""
    driver.get(f"{base_url}/rute-yang-tidak-ada-123")
    tunggu_halaman_render(driver)
    try:
        urllib.request.urlopen(f"{base_url}/rute-yang-tidak-ada-123", timeout=TIMEOUT)
        status = 200
    except urllib.error.HTTPError as e:
        status = e.code
    assert status == 404, f"Rute tidak dikenal mengembalikan HTTP {status}, seharusnya 404"


# 4 ---------------------------------------------------------------------------
def test_header_keamanan(base_url):
    """
    Memeriksa header keamanan HTTP. Tidak menggagalkan pipeline — hanya
    memberi peringatan (lihat bagian 'warnings summary' di log pytest).
    Header bisa ditambahkan lewat fungsi headers() di next.config.ts.
    """
    with urllib.request.urlopen(base_url, timeout=TIMEOUT) as resp:
        headers = {k.lower(): v for k, v in resp.headers.items()}

    saran = []
    if "x-powered-by" in headers:
        saran.append("Header 'X-Powered-By' membocorkan teknologi server — set poweredByHeader: false")
    if "x-content-type-options" not in headers:
        saran.append("Tambahkan 'X-Content-Type-Options: nosniff'")
    if "x-frame-options" not in headers and "frame-ancestors" not in headers.get("content-security-policy", ""):
        saran.append("Tambahkan 'X-Frame-Options: DENY' (mencegah clickjacking)")
    if "referrer-policy" not in headers:
        saran.append("Tambahkan 'Referrer-Policy: strict-origin-when-cross-origin'")
    for s in saran:
        warnings.warn(s)


# 5 ---------------------------------------------------------------------------
def _decode_jwt_payload(token: str) -> dict:
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        return json.loads(base64.urlsafe_b64decode(payload))
    except Exception:
        return {}


def test_tidak_ada_kunci_rahasia_di_bundle(driver, base_url):
    """
    Semua file JS di /_next/static/ diunduh browser pengguna, jadi siapa pun
    bisa membacanya. Pastikan tidak ada service_role key atau private key.
    """
    driver.get(base_url)
    tunggu_halaman_render(driver)
    scripts = [
        el.get_attribute("src")
        for el in driver.find_elements(By.CSS_SELECTOR, "script[src]")
        if el.get_attribute("src")
    ]
    assert scripts, "Tidak ada file JavaScript yang dimuat"

    sumber = {"HTML halaman": driver.page_source}
    for src in scripts:
        url = urljoin(base_url + "/", src)
        with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
            sumber[src] = resp.read().decode("utf-8", errors="ignore")

    temuan = []
    for asal, isi in sumber.items():
        for token in re.findall(r"eyJ[\w-]+\.eyJ[\w-]+\.[\w-]+", isi):
            if _decode_jwt_payload(token).get("role") == "service_role":
                temuan.append(f"{asal}: JWT service_role")
        if "-----BEGIN" in isi and "PRIVATE KEY" in isi:
            temuan.append(f"{asal}: private key")
    assert not temuan, "Kunci rahasia ditemukan di kode yang dikirim ke browser:\n" + "\n".join(temuan)


# 6 ---------------------------------------------------------------------------
@pytest.mark.skip(reason="TEMPLATE — sesuaikan selector dengan aplikasi Anda, lalu hapus baris ini")
def test_alur_utama_cari_buku(driver, base_url):
    """
    Contoh alur utama E-Perpus: cari judul buku lalu pastikan hasilnya tampil.
    Disarankan menambahkan atribut data-testid pada elemen penting, misalnya:
        <input data-testid="input-cari" ... />
        <button data-testid="tombol-cari">Cari</button>
        <div data-testid="hasil-item"> ... </div>
    """
    driver.get(f"{base_url}/katalog")
    tunggu_halaman_render(driver)
    wait = WebDriverWait(driver, TIMEOUT)

    kotak = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-testid='input-cari']")))
    kotak.clear()
    kotak.send_keys("Laskar Pelangi")
    driver.find_element(By.CSS_SELECTOR, "[data-testid='tombol-cari']").click()

    hasil = wait.until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, "[data-testid='hasil-item']"))
    )
    assert len(hasil) > 0, "Pencarian tidak menampilkan hasil"
