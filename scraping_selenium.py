"""Scraping statistik tim hoki NHL dari scrapethissite.com dengan Selenium.

Contoh:
    python scraping_selenium.py
    python scraping_selenium.py "new york" --folder hasil_lain --headless
"""

import argparse
import base64
import re
import time
from pathlib import Path

import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

URL = "https://www.scrapethissite.com/pages/forms/"
FOLDER_HASIL = Path(__file__).resolve().parent / "hasil_scraping"
JEDA_HALAMAN = 1  # detik, agar tidak membebani situs

# Nama kolom di CSV dan selektor CSS selnya di halaman
KOLOM = {
    "team_name": "td.name",
    "year": "td.year",
    "wins": "td.wins",
    "losses": "td.losses",
    "ot_losses": "td.ot-losses",
    "win_pct": "td.pct",
    "goals_for": "td.gf",
    "goals_against": "td.ga",
    "goal_difference": "td.diff",
}


def ambil_baris(driver):
    """Ambil semua baris tim pada halaman yang sedang terbuka."""
    data = []
    for baris in driver.find_elements(By.CSS_SELECTOR, "table.table tr.team"):
        # Sel kosong disimpan sebagai None, bukan nol.
        data.append({
            nama: baris.find_element(By.CSS_SELECTOR, selektor).text.strip() or None
            for nama, selektor in KOLOM.items()
        })
    return data


def foto_tabel(driver, tabel, lokasi):
    """Simpan gambar tabel secara utuh, termasuk bagian di luar layar."""
    kotak = driver.execute_script(
        "const r = arguments[0].getBoundingClientRect();"
        "return {x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height};",
        tabel,
    )
    gambar = driver.execute_cdp_cmd("Page.captureScreenshot", {
        "captureBeyondViewport": True,
        "clip": {**kotak, "scale": 1},
    })
    lokasi.write_bytes(base64.b64decode(gambar["data"]))


def rapikan(data):
    """Bentuk tidy data: satu baris per tim dan musim, satu kolom per variabel."""
    df = pd.DataFrame(data, columns=list(KOLOM))
    for kolom in df.columns.drop("team_name"):
        # Teks yang bukan angka menimbulkan error, tidak diam-diam menjadi kosong.
        angka = pd.to_numeric(df[kolom])
        df[kolom] = angka.astype("Float64" if kolom == "win_pct" else "Int64")
    return df


def periksa(df):
    """Hentikan program jika hasil scraping tidak masuk akal."""
    masalah = []
    wajib = df.columns.drop("ot_losses")  # ot_losses memang kosong sebelum 1999
    if df[wajib].isna().any().any():
        masalah.append("ada nilai kosong di kolom wajib")
    if df.duplicated(["team_name", "year"]).any():
        masalah.append("ada tim dan musim yang tercatat dua kali")
    if (df["goals_for"] - df["goals_against"] != df["goal_difference"]).any():
        masalah.append("selisih gol tidak sama dengan goals_for - goals_against")
    if not df["win_pct"].between(0, 1).all():
        masalah.append("win_pct di luar rentang 0 sampai 1")
    if masalah:
        raise ValueError("Hasil scraping bermasalah: " + "; ".join(masalah))


def scraping(kata_kunci, folder, headless=False):
    opsi = webdriver.ChromeOptions()
    opsi.add_argument("--window-size=1310,950")
    if headless:
        opsi.add_argument("--headless=new")

    # Selenium modern mengelola ChromeDriver secara otomatis jika diperlukan.
    driver = webdriver.Chrome(options=opsi)
    try:
        tunggu = WebDriverWait(driver, 20)

        # Buka situs lalu isi kotak pencarian (id="q").
        driver.get(URL)
        kotak = tunggu.until(EC.element_to_be_clickable((By.ID, "q")))
        kotak.clear()
        kotak.send_keys(kata_kunci)
        driver.save_screenshot(str(folder / "01_form_pencarian.png"))

        # Klik tombol Search, lalu tunggu halaman lama diganti halaman hasil.
        driver.find_element(By.CSS_SELECTOR, 'input[type="submit"]').click()
        tunggu.until(EC.staleness_of(kotak))
        tabel = tunggu.until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, "table.table"))
        )
        driver.save_screenshot(str(folder / "02_hasil_pencarian.png"))
        foto_tabel(driver, tabel, folder / "03_tabel.png")

        # Satu halaman memuat paling banyak 25 baris, jadi buka nomor halaman berikutnya
        # sampai habis. Tombol Next tidak dipakai karena di halaman pertama tautannya
        # kembali ke halaman 1.
        data = ambil_baris(driver)
        halaman = 1
        while berikutnya := driver.find_elements(
            By.XPATH,
            f'//ul[contains(@class, "pagination")]//a[normalize-space()="{halaman + 1}"]',
        ):
            time.sleep(JEDA_HALAMAN)
            driver.get(berikutnya[0].get_attribute("href"))
            tunggu.until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, "table.table"))
            )
            data += ambil_baris(driver)
            halaman += 1
        return data, halaman
    finally:
        # Browser tetap ditutup walaupun scraping gagal.
        driver.quit()


def main():
    parser = argparse.ArgumentParser(description="Scraping statistik tim NHL")
    parser.add_argument("kata_kunci", nargs="?", default="kings", help="nama tim yang dicari")
    parser.add_argument("--folder", type=Path, default=FOLDER_HASIL, help="folder hasil")
    parser.add_argument("--headless", action="store_true", help="jalankan tanpa jendela browser")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)

    data, halaman = scraping(args.kata_kunci, args.folder, args.headless)
    if not data:
        raise SystemExit(f'Tidak ada tim yang cocok dengan "{args.kata_kunci}".')

    df = rapikan(data)
    periksa(df)
    nama = re.sub(r"\W+", "_", args.kata_kunci.strip().lower())
    lokasi_csv = args.folder / f"nhl_{nama}.csv"
    df.to_csv(lokasi_csv, index=False, encoding="utf-8-sig")

    print(f"Kata kunci     : {args.kata_kunci}")
    print(f"Jumlah halaman : {halaman}")
    print(f"Jumlah baris   : {len(df)}")
    print(f"Jumlah kolom   : {len(df.columns)}")
    print(f"Lokasi CSV     : {lokasi_csv}")
    print("\nContoh lima observasi pertama:\n")
    print(df.head().to_string(index=False))


if __name__ == "__main__":
    main()
