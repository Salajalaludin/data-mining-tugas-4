# Scraping Statistik Tim NHL dengan Selenium

Tugas 4 Data Mining. Skrip ini membuka [Scrape This Site](https://www.scrapethissite.com/pages/forms/), mengisi form pencarian, lalu menyimpan tabel statistik tim hoki NHL menjadi CSV. Kata kunci bawaannya adalah `kings`.

## Cara Menjalankan

Diperlukan Python 3.8 atau lebih baru dan Google Chrome.

```bash
pip install -r requirements.txt
python scraping_selenium.py
```

Pilihan lain:

```bash
python scraping_selenium.py "new york" --folder hasil_lain
python scraping_selenium.py --headless
```

`--folder` menentukan folder hasil, dan `--headless` menjalankan skrip tanpa membuka jendela browser. Gunakan `--folder` untuk kata kunci lain agar gambar di `hasil_scraping` tidak tertimpa.

## Alur Kerja

1. Buka halaman dan isi kotak pencarian.
2. Klik **Search** dan tunggu halaman hasil dimuat.
3. Ambil sembilan kolom dari setiap baris. Jika hasilnya lebih dari 25 baris, halaman berikutnya ikut diambil dengan jeda satu detik.
4. Ubah kolom angka ke tipe numerik.
5. Periksa data: tidak ada nilai kosong di kolom wajib, tidak ada tim dan musim yang ganda, dan selisih gol sesuai. Jika ada masalah, CSV tidak disimpan.

## Hasil

| File | Isi |
|---|---|
| `hasil_scraping/nhl_kings.csv` | 21 musim Los Angeles Kings, 9 kolom |
| `hasil_scraping/01_form_pencarian.png` | Form yang sudah diisi |
| `hasil_scraping/02_hasil_pencarian.png` | Halaman hasil pencarian |
| `hasil_scraping/03_tabel.png` | Tabel lengkap |

![Tabel hasil pencarian](hasil_scraping/03_tabel.png)

## Keterangan Kolom

Satu baris adalah satu tim pada satu musim.

| Kolom | Keterangan |
|---|---|
| `team_name` | Nama tim |
| `year` | Tahun musim dimulai (1990 berarti musim 1990/91) |
| `wins` | Jumlah menang |
| `losses` | Jumlah kalah |
| `ot_losses` | Jumlah kalah di perpanjangan waktu, kosong sebelum 1999 |
| `win_pct` | Menang dibagi semua pertandingan, dalam skala 0 sampai 1 |
| `goals_for` | Gol yang dicetak |
| `goals_against` | Gol yang kemasukan |
| `goal_difference` | `goals_for` dikurangi `goals_against` |

## Catatan Data

- Nilai kosong di `ot_losses` berarti **tidak dicatat**, bukan nol.
- Musim 2004 tidak ada karena kompetisi NHL 2004/05 dibatalkan.
- Situs tidak menampilkan hasil seri. Karena itu, sampai musim 2003 jumlah `wins`, `losses`, dan `ot_losses` lebih kecil daripada jumlah pertandingan. Jangan menghitung persentase menang dari ketiga kolom itu; gunakan `win_pct`.
- Jumlah pertandingan tidak selalu sama. Musim 1994 hanya 48 pertandingan, sehingga `wins` dan gol tidak dapat dibandingkan langsung dengan musim lain.
