"""
Uji E2E dasar (smoke test) untuk aplikasi React/Vite.

Tes 1–5 bersifat umum dan langsung bisa dipakai.
Tes 6 adalah TEMPLATE alur utama — sesuaikan selector-nya dengan aplikasi Anda.

Jalankan lokal:
    npm run build && npx vite preview --port 4173
    pip install -r tests/e2e/requirements.txt
    pytest tests/e2e -v
"""

import base64
import json
import re
import urllib.request
from urllib.parse import urljoin

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

TIMEOUT = 15

# Pesan console yang boleh diabaikan (sesuaikan bila perlu)
IGNORED_CONSOLE = [
    "favicon.ico",
    "Download the React DevTools",
]


def tunggu_react_render(driver):
    """Tunggu sampai React selesai merender sesuatu ke dalam #root."""
    WebDriverWait(driver, TIMEOUT).until(
        lambda d: d.execute_script(
            "const r = document.getElementById('root');"
            "return r !== null && r.children.length > 0;"
        ),
        message="#root tetap kosong — aplikasi gagal dirender (blank page)",
    )


# 1 ---------------------------------------------------------------------------
def test_halaman_utama_terbuka(driver, base_url):
    driver.get(base_url)
    tunggu_react_render(driver)
    assert driver.title.strip(), "Tag <title> kosong"


# 2 ---------------------------------------------------------------------------
def test_tidak_ada_error_javascript(driver, base_url):
    driver.get(base_url)
    tunggu_react_render(driver)
    logs = driver.get_log("browser")
    errors = [
        log["message"]
        for log in logs
        if log["level"] == "SEVERE"
        and not any(skip in log["message"] for skip in IGNORED_CONSOLE)
    ]
    assert not errors, "Error di console browser:\n" + "\n".join(errors)


# 3 ---------------------------------------------------------------------------
def test_rute_tidak_dikenal_tidak_blank(driver, base_url):
    """Membuka URL yang tidak ada tidak boleh menghasilkan layar putih."""
    driver.get(f"{base_url}/rute-yang-tidak-ada-123")
    tunggu_react_render(driver)


# 4 ---------------------------------------------------------------------------
def test_indexeddb_tersedia(driver, base_url):
    """Aplikasi yang menyimpan data lokal butuh IndexedDB berfungsi di browser."""
    driver.get(base_url)
    tunggu_react_render(driver)
    result = driver.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        if (!('indexedDB' in window)) { done({ok: false, dbs: []}); return; }
        const req = indexedDB.open('__qa_probe__');
        req.onerror = () => done({ok: false, dbs: []});
        req.onsuccess = async () => {
            req.result.close();
            indexedDB.deleteDatabase('__qa_probe__');
            const dbs = indexedDB.databases ? await indexedDB.databases() : [];
            done({ok: true, dbs: dbs.map(d => d.name)});
        };
        """
    )
    assert result["ok"], "IndexedDB tidak bisa dibuka di browser"
    print("Database IndexedDB milik aplikasi:", [n for n in result["dbs"] if n != "__qa_probe__"])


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
    Semua file JS hasil build diunduh browser pengguna, jadi siapa pun bisa
    membacanya. Pastikan tidak ada service_role key Supabase atau private key.
    """
    driver.get(base_url)
    tunggu_react_render(driver)
    scripts = [
        el.get_attribute("src")
        for el in driver.find_elements(By.CSS_SELECTOR, "script[src]")
        if el.get_attribute("src")
    ]
    assert scripts, "Tidak ada file JavaScript yang dimuat"

    temuan = []
    for src in scripts:
        url = urljoin(base_url + "/", src)
        with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
            js = resp.read().decode("utf-8", errors="ignore")
        for token in re.findall(r"eyJ[\w-]+\.eyJ[\w-]+\.[\w-]+", js):
            if _decode_jwt_payload(token).get("role") == "service_role":
                temuan.append(f"{src}: JWT service_role Supabase")
        if "-----BEGIN" in js and "PRIVATE KEY" in js:
            temuan.append(f"{src}: private key")
    assert not temuan, "Kunci rahasia ditemukan di bundle:\n" + "\n".join(temuan)


# 6 ---------------------------------------------------------------------------
@pytest.mark.skip(reason="TEMPLATE — sesuaikan selector dengan aplikasi Anda, lalu hapus baris ini")
def test_alur_utama_pencarian(driver, base_url):
    """
    Contoh alur utama: cari sebuah pasal lalu pastikan hasilnya tampil.
    Disarankan menambahkan atribut data-testid pada elemen penting, misalnya:
        <input data-testid="input-cari" ... />
        <div data-testid="hasil-item"> ... </div>
    """
    driver.get(base_url)
    tunggu_react_render(driver)
    wait = WebDriverWait(driver, TIMEOUT)

    kotak = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-testid='input-cari']")))
    kotak.clear()
    kotak.send_keys("Pasal 362")
    driver.find_element(By.CSS_SELECTOR, "[data-testid='tombol-cari']").click()

    hasil = wait.until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, "[data-testid='hasil-item']"))
    )
    assert len(hasil) > 0, "Pencarian tidak menampilkan hasil"
    assert "362" in hasil[0].text
