#!/usr/bin/env python3
"""Build report/laporan.md and laporan.html from benchmark CSV files.

Angka ditulis dengan konvensi Indonesia: koma untuk desimal dan spasi untuk
pemisah ribuan, agar tidak ambigu (mis. 0,048 vs 2 047).
"""

from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = Path(__file__).resolve().parent
NBSP = "\u00a0"


def fmt_int_id(value: int | float) -> str:
    return f"{int(value):,}".replace(",", NBSP)


def fmt_num_id(value: float, decimals: int) -> str:
    text = f"{value:,.{decimals}f}"
    # Python uses comma as thousands separator and dot as decimal separator.
    text = text.replace(",", NBSP).replace(".", ",")
    return text


def fmt_ms(x: float) -> str:
    if x < 1:
        return fmt_num_id(x, 3)
    if x < 100:
        return fmt_num_id(x, 2)
    return fmt_num_id(x, 1)


def fmt_ratio(x: float) -> str:
    if x >= 100:
        return fmt_int_id(round(x)) + "×"
    return fmt_num_id(x, 1) + "×"


def load_raw():
    rows = list(csv.DictReader((ROOT / "results/raw_measurements.csv").open(encoding="utf-8")))
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["scenario"], row["algorithm"], row["param_d"] or row["n_nodes"])].append(row)
    return rows, grouped


def median_time(grouped, scenario: str, algorithm: str, size: str) -> float:
    rows = grouped[(scenario, algorithm, size)]
    return statistics.median(float(r["time_ms"]) for r in rows)


def first(grouped, scenario: str, algorithm: str, size: str):
    return grouped[(scenario, algorithm, size)][0]


def markdown_table(headers: list[str], rows: list[list[str]], align: list[str] | None = None) -> str:
    align = align or ["---"] * len(headers)
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(align) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def build_markdown() -> str:
    raw_rows, grouped = load_raw()
    correctness = list(csv.DictReader((ROOT / "results/correctness.csv").open(encoding="utf-8")))

    diamond_depths = ["6", "8", "10", "12", "14", "16", "18", "19", "20", "21", "22"]
    diamond_rows = []
    for d in diamond_depths:
        rec = first(grouped, "diamond", "recursive", d)
        it = first(grouped, "diamond", "iterative", d)
        t_rec = median_time(grouped, "diamond", "recursive", d)
        t_it = median_time(grouped, "diamond", "iterative", d)
        diamond_rows.append(
            [
                d,
                rec["n_nodes"],
                rec["n_edges"],
                fmt_ms(t_rec),
                fmt_int_id(rec["op_count"]),
                rec["max_recursion_depth"],
                fmt_ms(t_it),
                fmt_int_id(it["op_count"]),
                fmt_ratio(t_rec / t_it),
            ]
        )

    chain_sizes = ["50", "100", "200", "300", "500", "700", "1000", "1300", "1600", "2000"]
    chain_rows = []
    for n in chain_sizes:
        rec = first(grouped, "chain", "recursive", n)
        it = first(grouped, "chain", "iterative", n)
        t_rec = median_time(grouped, "chain", "recursive", n)
        t_it = median_time(grouped, "chain", "iterative", n)
        chain_rows.append(
            [
                fmt_int_id(n),
                fmt_int_id(rec["n_nodes"]),
                fmt_int_id(rec["n_edges"]),
                fmt_ms(t_rec),
                rec["max_recursion_depth"],
                fmt_int_id(rec["op_count"]),
                fmt_ms(t_it),
                fmt_int_id(it["op_count"]),
            ]
        )

    random_sizes = ["100", "200", "500", "1000", "2000", "5000", "10000", "20000", "50000", "100000"]
    random_rows = []
    for n in random_sizes:
        it = first(grouped, "random", "iterative", n)
        t_it = median_time(grouped, "random", "iterative", n)
        random_rows.append(
            [
                fmt_int_id(n),
                fmt_int_id(it["n_nodes"]),
                fmt_int_id(it["n_edges"]),
                fmt_ms(t_it),
                fmt_int_id(it["op_count"]),
                fmt_int_id(it["edge_checks"]),
            ]
        )

    correctness_rows = []
    for row in correctness:
        correctness_rows.append(
            [
                row["case"],
                row["n_nodes"],
                row["n_edges"],
                row["result_size"],
                row["recursive_ops"],
                row["iterative_ops"],
                row["recursive_depth"],
                "Ya" if row["match"] == "True" else "Tidak",
            ]
        )

    # Empirical doubling factor for recursive diamond (consecutive depths >= 18).
    ratios = []
    for a, b in zip(diamond_depths, diamond_depths[1:]):
        if int(a) >= 18:
            ta = median_time(grouped, "diamond", "recursive", a)
            tb = median_time(grouped, "diamond", "recursive", b)
            ratios.append(tb / ta)
    ratio_text = f"{fmt_num_id(min(ratios), 2)}–{fmt_num_id(max(ratios), 2)}" if ratios else "-"

    # Key numbers used in the narrative, formatted consistently with the tables.
    t_rec_22 = median_time(grouped, "diamond", "recursive", "22")
    t_it_22 = median_time(grouped, "diamond", "iterative", "22")
    ratio_22 = fmt_ratio(t_rec_22 / t_it_22)
    t_rec_2000 = median_time(grouped, "chain", "recursive", "2000")
    t_it_2000 = median_time(grouped, "chain", "iterative", "2000")
    t_rand_100 = median_time(grouped, "random", "iterative", "100")
    t_rand_100000 = median_time(grouped, "random", "iterative", "100000")
    edges_rand_100 = first(grouped, "random", "iterative", "100")["n_edges"]
    edges_rand_100000 = first(grouped, "random", "iterative", "100000")["n_edges"]
    ops_d6 = first(grouped, "diamond", "recursive", "6")["op_count"]
    ops_d22 = first(grouped, "diamond", "recursive", "22")["op_count"]
    it_ops_d6 = first(grouped, "diamond", "iterative", "6")["op_count"]
    it_ops_d22 = first(grouped, "diamond", "iterative", "22")["op_count"]
    d22_edges = first(grouped, "diamond", "recursive", "22")["n_edges"]
    d22_nodes = first(grouped, "diamond", "recursive", "22")["n_nodes"]
    d6_nodes = first(grouped, "diamond", "recursive", "6")["n_nodes"]
    d6_edges = first(grouped, "diamond", "recursive", "6")["n_edges"]

    md = f"""# Analisis Kompleksitas Resolusi Dependensi Transitif pada Package Manager Lingua Tungga: DFS Rekursif Tanpa Memoization vs Worklist Iteratif

**Tugas Besar CAK2BAB2 — Analisis Kompleksitas Algoritma**
**Semester Ganjil 2026/2027**

## 1. Identitas Anggota dan Tujuan Laporan

| Nama | NIM |
|---|---|
| Muhammad Najib Robbani | 103042580006 |

Seed data uji: **103042580006** (jumlah NIM anggota kelompok).

**Tujuan laporan ini** adalah membandingkan dua cara mencari seluruh paket yang dibutuhkan oleh sebuah paket pada package manager Lingua Tungga: cara **rekursif** dan cara **iteratif**. Perbandingan dilakukan dari dua sisi: teori kompleksitas waktu dan hasil pengukuran nyata (waktu berjalan, jumlah operasi, dan kedalaman rekursi). Hasilnya dipakai untuk menentukan algoritma mana yang lebih tepat untuk kasus package manager.

**Peta laporan:** Bagian 2 menjelaskan masalah dengan bahasa sederhana dan daftar istilah; Bagian 3 menjelaskan dua algoritma; Bagian 4–5 menjelaskan cara dan hasil pengujian; Bagian 6 menghubungkan hasil dengan teori; Bagian 7 berisi kesimpulan.

## 2. Studi Kasus dan Istilah Penting

### 2.1 Apa itu Lingua Tungga dan package manager `lt`?

**Lingua Tungga** adalah bahasa pemrograman dengan compiler bernama `lt`. Satu berkas sumber `.lt` dapat dikompilasi menjadi library untuk beberapa bahasa target (TypeScript, Python, Go, C, dan Rust) dengan perilaku yang sama. Lingua Tungga tidak memiliki runtime, `main`, atau I/O sendiri; hasilnya adalah library untuk bahasa host.

`lt` berperan sebagai **package manager** untuk proyek Lingua Tungga. Dependensi dideklarasikan di berkas `lt.toml`, lalu hasil resolusinya disimpan di `lt.lock` sebagai graf dependensi. Perintah seperti `lt add`, `lt update`, dan `lt vendor` harus menghitung seluruh paket yang dibutuhkan secara transitif. Implementasi aslinya dapat dilihat pada [sumber lt-pkg](https://github.com/gntrees/lingua-tungga/blob/main/crates/lt-pkg/src/lib.rs) (fungsi `resolve_deep` dan `prune_lock`). Dokumentasi resmi: [lingua-tungga.gntrees.com](https://lingua-tungga.gntrees.com/).

Contoh sederhana graf dependensi:

```text
app  ->  ui, util
ui   ->  util
util ->  core
```

Jika root-nya `app`, maka seluruh paket yang harus tersedia adalah `{{app, ui, util, core}}`. Bentuk *diamond* muncul ketika dua paket (misalnya `ui` dan fitur lain) sama-sama membutuhkan `util`, sehingga `util` dapat dicapai melalui lebih dari satu jalur.

**Klarifikasi metodologi:** aplikasi yang diuji pada tugas ini adalah program simulasi mandiri berbahasa Python yang memodelkan graf dependensi tersebut dengan data sintetis ber-seed. Program ini **tidak menjalankan compiler `lt` secara langsung**; repositori Lingua Tungga menjadi acuan domain, konteks nyata, dan model masalah.

### 2.2 Deskripsi masalah dengan bahasa sederhana

Bayangkan sebuah proyek membutuhkan paket **A**. Paket A sendiri membutuhkan paket **B** dan **C**. Paket B membutuhkan **D**, dan paket C juga membutuhkan **D**. Pertanyaannya: **paket apa saja yang harus tersedia agar A bisa dipakai?** Jawabannya adalah A, B, C, dan D. Kumpulan paket itulah yang disebut **transitive dependency closure**.

Package manager Lingua Tungga melakukan pekerjaan ini ketika pengguna menjalankan `lt add`, `lt update`, atau `lt vendor`. Hal ini terdokumentasi pada [dokumentasi package manager](https://github.com/gntrees/lingua-tungga/blob/main/docs/package-manager.md) dan [desain import v4](https://github.com/gntrees/lingua-tungga/blob/main/docs/import-v4.md), serta diimplementasikan pada [sumber lt-pkg](https://github.com/gntrees/lingua-tungga/blob/main/crates/lt-pkg/src/lib.rs) (fungsi `resolve_deep` dan `prune_lock`).

Secara formal, masalah dimodelkan sebagai **graf berarah** `G = (V, E)`:

- **node** `v ∈ V` menyatakan sebuah paket;
- **edge** berarah `(u, v) ∈ E` menyatakan bahwa paket `u` bergantung pada paket `v`;
- **masukan** adalah graf dependensi dan himpunan paket root `R` (paket awal yang ditanyakan);
- **keluaran** adalah daftar paket yang dapat dicapai (**reachable**) dari `R`, diurutkan menurut aturan tetap (abjad) agar hasil kedua algoritma bisa dibandingkan langsung.

### 2.3 Glosarium istilah

| Istilah | Arti sederhana |
|---|---|
| Package manager | Program yang mengelola paket/dependensi proyek, misalnya `lt`. |
| Dependensi | Paket lain yang dibutuhkan oleh sebuah paket. |
| Transitive dependency closure | Semua paket yang akhirnya dibutuhkan, termasuk kebutuhan dari kebutuhan (A butuh B, B butuh D → A juga butuh D). |
| Graf berarah | Kumpulan node dan panah antar node; panah `u → v` berarti `u` butuh `v`. |
| Root | Paket awal tempat pencarian dimulai. |
| Reachable | Dapat dijangkau dari root dengan mengikuti panah dependensi. |
| DAG | *Directed Acyclic Graph*: graf berarah yang tidak memiliki putaran/siklus. |
| Siklus | Ketika paket saling membutuhkan secara melingkar, misalnya A → B → A. |
| Diamond | Bentuk graf bercabang lalu menyatu kembali (A → B, A → C, B → D, C → D). |
| Rekursif | Fungsi yang memanggil dirinya sendiri untuk menyelesaikan sub-masalah. |
| Iteratif | Penyelesaian dengan perulangan/loop dan struktur data tumpukan/daftar tunggu (stack, LIFO = Last-In First-Out). |
| DFS | Depth-First Search: penelusuran mendalam dengan mengikuti satu cabang sedalam mungkin sebelum mundur. |
| BFS | Breadth-First Search: penelusuran melebar, memeriksa semua tetangga satu lapisan sebelum lapisan berikutnya. |
| Hash keluaran | Sidik digital pendek dari hasil, dipakai untuk membandingkan keluaran dua algoritma tanpa mencetak seluruh daftar. |
| Memoization | Menyimpan hasil yang sudah pernah dihitung agar tidak dihitung ulang. |
| `visited` | Himpunan paket yang sudah pernah dikunjungi (dipakai versi iteratif). |
| `active` | Himpunan paket pada jalur yang sedang ditelusuri (dipakai versi rekursif untuk mencegah siklus). |
| Worklist / stack | Daftar paket yang menunggu diproses; pada implementasi ini berbentuk stack (LIFO). |
| Kompleksitas `O(...)` | Notasi untuk menggambarkan bagaimana waktu tumbuh ketika ukuran masukan membesar. Misalnya `O(V + E)` berarti waktu tumbuh sebanding dengan jumlah paket ditambah jumlah dependensi. |
| Rekurens | Relasi yang menyatakan nilai `T(d)` berdasarkan nilai sebelumnya, `T(d-1)`. |
| Stack overflow | Kesalahan ketika rekursi terlalu dalam sehingga memori stack habis. |

### 2.4 Alasan pemilihan studi kasus

1. Berakar pada konteks nyata: resolusi dependensi adalah fungsi inti package manager, bukan soal buku teks.
2. Graf dependensi nyata dapat berbentuk **diamond**: banyak paket berbagi dependensi yang sama. Bentuk ini membuat perbedaan antara penelusuran rekursif tanpa memoization dan penelusuran iteratif dengan himpunan `visited` sangat terasa.
3. Tidak termasuk studi kasus yang dilarang (Fibonacci, faktorial, Menara Hanoi, binary search murni, perpangkatan, atau pengurutan umum tanpa konteks domain).
4. Pengecekan spreadsheet pengajuan saat pengerjaan tidak menunjukkan topik serupa dari kelompok lain.

## 3. Deskripsi Algoritma

Kedua algoritma menerima masukan graf dependensi dan daftar root, lalu menghasilkan himpunan paket reachable yang sama. Keluaran diurutkan abjad sebelum dibandingkan/dicetak.

### 3.1 Versi Rekursif (DFS / Depth-First Search naive tanpa memoization)

```text
function CLOSURE_REC(v, adj, result, active):
    if v in active: return              # sudah ada di jalur ini -> hentikan agar tidak berulang tanpa henti
    active.add(v)                       # tandai v sedang ditelusuri
    result.add(v)                       # catat v sebagai paket yang ditemukan
    for w in adj[v]:                    # untuk setiap dependensi langsung v
        CLOSURE_REC(w, adj, result, active)
    active.remove(v)                    # hapus dari jalur aktif setelah selesai
```

**Arti parameter:**

| Parameter | Arti |
|---|---|
| `v` | Paket yang sedang dikunjungi. |
| `adj` | Peta `adj[paket]` = daftar paket yang dibutuhkan oleh `paket`. |
| `result` | Himpunan semua paket yang sudah ditemukan. |
| `active` | Himpunan paket pada jalur saat ini; hanya untuk mencegah siklus, bukan untuk memangkas penelusuran. |

Untuk versi iteratif: `roots` adalah daftar paket awal, `visited` adalah himpunan paket yang sudah selesai diproses, dan `stack` adalah daftar tunggu (tumpukan, LIFO) paket yang akan diproses.

Versi ini **tidak** memakai himpunan `visited` global. Akibatnya, paket yang dapat dicapai melalui banyak jalur akan dieksplorasi ulang melalui setiap jalur. Baris `active.remove(v)` penting: setelah selesai menelusuri satu cabang, `v` dihapus dari jalur aktif agar cabang lain tidak salah mengira terjadi siklus.

### 3.2 Versi Iteratif (worklist + visited)

```text
function CLOSURE_ITER(roots, adj):
    visited = empty set                 # paket yang sudah selesai diproses
    stack = salin roots                 # paket yang menunggu diproses
    while stack not empty:
        v = stack.pop()
        if v in visited: continue       # sudah pernah diproses -> lewati
        visited.add(v)                  # tandai v sudah diproses
        for w in adj[v]:                # untuk setiap dependensi langsung v
            if w not in visited:
                stack.push(w)           # masukkan w ke daftar tunggu
    return visited
```

Versi ini memproses setiap node paling banyak sekali dan memeriksa setiap edge dari node yang diproses sekali. Karena tidak ada pemanggilan fungsi ke diri sendiri, versi ini tidak dibatasi kedalaman rekursi.

### 3.3 Contoh penelusuran graf kecil

Misalkan A membutuhkan B dan C, lalu B dan C sama-sama membutuhkan D (`A → B, A → C, B → D, C → D`).

- **Rekursif:** A memanggil B, B memanggil D (D dicatat), kembali ke A, lalu A memanggil C, C memanggil D lagi. D dikunjungi **dua kali**, sehingga total pemanggilan fungsi = 5 (A, B, D, C, D) untuk 4 paket.
- **Iteratif:** A diproses dan memasukkan B, C; B diproses dan memasukkan D; C diproses dan D sudah ada di `visited`/tidak diproses ulang; D diproses sekali. Total node diproses = **4** (A, B, C, D).

Inilah inti perbedaan kedua algoritma: pada graf dengan subgraf berbagi, versi rekursif tanpa memoization mengulang pekerjaan, sedangkan versi iteratif dengan `visited` tidak.

### 3.4 Alasan pemilihan algoritma

Pemilihan kedua versi didasarkan pada karakteristik masalah package manager: dependensi dapat membentuk diamond (subgraf berbagi), sehingga biaya penelusuran sangat ditentukan oleh ada/tidaknya pemangkasan subgraf yang sudah dikunjungi. Versi rekursif naive mewakili pendekatan langsung yang intuitif, sedangkan versi iteratif dengan `visited` mewakili pendekatan worklist yang lazim dipakai pada resolver package manager produksi.

## 4. Metode Pengujian

### 4.1 Lingkungan Pengujian

| Komponen | Spesifikasi |
|---|---|
| Sistem operasi | Linux x86_64 (Ubuntu, kernel 6.8.0-51-generic) |
| CPU | AMD Ryzen 3 3250U (4 logical CPU) |
| RAM | ±13 GiB |
| Bahasa | Python 3.12.3 |
| Pustaka grafik | matplotlib 3.11.0 |
| Mode eksekusi | satu proses, tanpa paralelisme |

Agar percobaan rantai panjang tidak berhenti karena batas bawaan Python (sekitar 1 000), batas rekursi dinaikkan menjadi **20 000** melalui `sys.setrecursionlimit(max(..., 20000))` pada program benchmark dan correctness. Kedalaman rekursi maksimum yang benar-benar terjadi tetap dicatat di CSV.

### 4.2 Seed dan Generator Data

- Seed: **103042580006** = jumlah NIM anggota.
- Setiap ukuran menggunakan seed turunan `random.Random(f"{{seed}}:{{scenario}}:{{ukuran}}")`, sehingga data dapat direproduksi secara independen.
- **Skenario diamond:** graf berlapis dengan 1 root, `d` transisi, dan 2 node per layer selain layer root. Setiap node pada layer `i` terhubung ke semua node layer `i+1`. Jumlah jalur root-ke-leaf adalah `2^d` (untuk `d = 2` ada 4 jalur: kiri-kiri, kiri-kanan, kanan-kiri, kanan-kanan; untuk `d = 3` ada 8 jalur). Label node dan urutan adjacency dibangkitkan pseudo-acak dari seed. Ini adalah kasus terburuk untuk algoritma rekursif.
- **Skenario chain:** rantai `n` node (setiap node hanya punya satu dependensi berikutnya), kasus terbaik untuk kedua algoritma.
- **Skenario random:** DAG berlapis acak (`Directed Acyclic Graph`, graf berarah tanpa siklus) dengan `n` node, 4 layer (tingkat kedalaman dari root), out-degree 1–3 (banyaknya dependensi langsung), dan setiap node dijamin punya minimal satu incoming edge (panah masuk dari layer sebelumnya). Dipakai sebagai pelengkap pengujian skala iteratif dari 100 sampai 100 000 node (tiga orde besaran).

### 4.3 Ukuran, Pengulangan, dan Metrik

- Minimal 10 ukuran berbeda per skenario utama:
  - diamond: `d = 6, 8, 10, 12, 14, 16, 18, 19, 20, 21, 22`;
  - chain: `n = 50, 100, 200, 300, 500, 700, 1 000, 1 300, 1 600, 2 000`;
  - random: `n = 100, 200, 500, 1 000, 2 000, 5 000, 10 000, 20 000, 50 000, 100 000`.
- Setiap ukuran diulang **5 kali**; dilaporkan **median** waktu berjalan.
- Metrik yang dicatat: waktu berjalan (ms), jumlah operasi dasar (versi rekursif = jumlah pemanggilan fungsi; versi iteratif = jumlah paket yang diambil dan diproses dari stack), jumlah edge diperiksa, kedalaman rekursi maksimum, jumlah hasil, dan hash keluaran (sidik digital hasil untuk membandingkan keluaran).
- Batas waktu per percobaan rekursif: 60 detik (ketentuan untuk algoritma eksponensial). Pada rentang yang dipilih, seluruh percobaan selesai di bawah batas.
- Data mentah lengkap (260 baris) disertakan dalam paket pengumpulan sebagai berkas data mentah hasil pengukuran `raw_measurements.csv`.

## 5. Hasil Pengukuran

> **Catatan format angka:** pada laporan ini koma (`,`) adalah pemisah desimal dan spasi adalah pemisah ribuan. Contoh: `0,048` berarti nol koma nol empat delapan; `2 047` berarti dua ribu empat puluh tujuh. Nilai pada tabel adalah median 5 ulangan; data lengkap dan presisi penuh ada pada berkas data mentah hasil pengukuran `raw_measurements.csv` yang disertakan dalam paket pengumpulan.

### 5.1 Pengujian Kebenaran

Seluruh 13 kasus uji (termasuk graf kosong, node tunggal, siklus, siklus dengan ekor, diamond, multi-root, disconnected, chain, dan DAG acak) menghasilkan keluaran identik antara versi rekursif, versi iteratif, dan **oracle BFS** (*Breadth-First Search*, penelusuran melebar; algoritma pembanding sederhana yang hasilnya dianggap benar). Pada seluruh 260 baris benchmark, `output_hash` versi rekursif dan iteratif juga identik untuk setiap ukuran. Pada baris `diamond_small`, paket D dikunjungi dua kali oleh versi rekursif sehingga operasinya 5, bukan 4.

**Tabel 5.1** Hasil pengujian kebenaran. Kolom `Ops rek.` = jumlah pemanggilan fungsi rekursif; `Ops iter.` = jumlah node diproses; `Depth rek.` = kedalaman rekursi maksimum.

{markdown_table(
    ["Kasus", "V", "E", "Hasil", "Ops rek.", "Ops iter.", "Depth rek.", "Cocok"],
    correctness_rows,
)}

### 5.2 Skenario Diamond (Kasus Terburuk Rekursif)

**Tabel 5.2** Waktu dan operasi pada graf diamond. `V` = jumlah node, `E` = jumlah edge, `d` = kedalaman.

{markdown_table(
    ["d", "V", "E", "Rekursif (ms)", "Ops rekursif", "Depth rek.", "Iteratif (ms)", "Ops iteratif", "Rasio waktu"],
    diamond_rows,
)}

Gambar 5.1 menunjukkan waktu berjalan kedua algoritma terhadap kedalaman `d`. Versi rekursif meledak secara eksponensial, sedangkan versi iteratif hampir datar.

![Gambar 5.1 Waktu berjalan vs kedalaman — skenario diamond](../results/plots/running_time_diamond.png)

**Gambar 5.1** Perbandingan waktu berjalan rekursif dan iteratif pada skenario diamond.

Gambar 5.2 memakai skala logaritmik (setiap langkah ke atas berarti sekitar 10 kali lipat) untuk membandingkan versi rekursif dengan kurva teoretis `O(2^d)`. Garis putus-putus adalah kurva teoretis yang digeser agar sejajar dengan data; yang penting adalah kemiringannya sama, bukan nilai mutlaknya.

![Gambar 5.2 Rekursif vs kurva teoretis 2^d (skala log)](../results/plots/log_theory_diamond.png)

**Gambar 5.2** Versi rekursif dibandingkan dengan kurva teoretis `O(2^d)` pada skala log.

Gambar 5.3 membandingkan jumlah operasi dasar kedua algoritma pada skenario diamond.

![Gambar 5.3 Jumlah operasi dasar diamond](../results/plots/ops_diamond.png)

**Gambar 5.3** Jumlah operasi dasar vs kedalaman pada skenario diamond.

### 5.3 Skenario Chain (Kasus Terbaik)

**Tabel 5.3** Waktu dan operasi pada graf rantai.

{markdown_table(
    ["n", "V", "E", "Rekursif (ms)", "Depth rek.", "Ops rek.", "Iteratif (ms)", "Ops iter."],
    chain_rows,
)}

Gambar 5.4 menunjukkan bahwa pada graf rantai kedua algoritma tumbuh kira-kira linear; versi rekursif sedikit lebih lambat karena biaya pemanggilan fungsi.

![Gambar 5.4 Waktu berjalan pada graf rantai](../results/plots/running_time_chain.png)

**Gambar 5.4** Kasus terbaik — waktu berjalan pada graf rantai.

### 5.4 Skenario Random DAG (Skala Iteratif)

**Tabel 5.4** Skala iteratif pada DAG acak. `Edge diperiksa` = banyaknya relasi dependensi yang dicek.

{markdown_table(
    ["n", "V", "E", "Iteratif (ms)", "Ops iteratif", "Edge diperiksa"],
    random_rows,
)}

Gambar 5.5 memakai skala log pada kedua sumbu; hubungan yang mendekati garis lurus menunjukkan pertumbuhan yang mendekati linear.

![Gambar 5.5 Skala iteratif pada DAG acak](../results/plots/scaling_iterative_random.png)

**Gambar 5.5** Skala iteratif pada DAG acak (sumbu log-log).

## 6. Analisis Kompleksitas dan Perbandingan

### 6.1 Penurunan Kompleksitas Teoretis

#### Versi iteratif — analisis penjumlahan

Misalkan `V = |V|` dan `E = |E|`. Setiap node dimasukkan ke `visited` paling banyak sekali. Untuk setiap node yang diproses, seluruh edge keluar diperiksa sekali. Secara sederhana: setiap paket menyumbang 1 operasi kunjungan ditambah 1 operasi untuk tiap dependensi yang dimilikinya. Jumlah operasi:

`T(V, E) = O(Σ_{{v∈V}} (1 + outdegree(v))) = O(V + E)`

Notasi `O(V + E)` berarti waktu tumbuh sebanding dengan jumlah paket ditambah jumlah dependensi. Hasil ini berlaku untuk kasus terbaik, rata-rata, dan terburuk.

Ruang yang digunakan versi iteratif: `visited` berukuran `O(V)`. Stack bisa berukuran sampai `O(E)` karena sebuah node dapat dimasukkan lebih dari sekali sebelum akhirnya diproses (implementasi ini memeriksa `visited` saat node diambil dari stack). Jika pengecekan `visited` dilakukan saat memasukkan node ke stack, ruang stack bisa ditekan menjadi `O(V)`.

#### Versi rekursif — relasi rekurens

Pada graf diamond lengkap dengan `d` transisi dan lebar 2, misalkan `T(d)` adalah jumlah pemanggilan rekursif dari root. Root dan setiap node perantara memiliki 2 anak; node daun adalah base case (titik berhenti).

- `T(0) = 1` (satu node daun, tanpa anak)
- `T(d) = 2·T(d - 1) + 1` untuk `d >= 1` (1 pemanggilan untuk node ini + 2 sub-pohon anak)

Hitung beberapa nilai untuk melihat polanya:

- `T(0) = 1`
- `T(1) = 2·1 + 1 = 3`
- `T(2) = 2·3 + 1 = 7`
- `T(3) = 2·7 + 1 = 15`

Polanya adalah `2^(d+1) - 1`. Pembuktian dengan induksi: untuk `d = 0`, `2^1 - 1 = 1` (benar). Jika `T(d-1) = 2^d - 1`, maka `T(d) = 2·(2^d - 1) + 1 = 2^(d+1) - 1` (terbukti).

Jadi `T(d) = O(2^d)`. Karena `V = 1 + 2d`, maka `d = (V - 1) / 2`, sehingga `T(V) = O(2^(V/2))` — eksponensial terhadap jumlah node pada graf diamond lengkap.

- **Terbaik:** graf rantai/pohon tanpa sharing → setiap node dikunjungi sekali → `O(V + E)`.
- **Terburuk:** graf diamond berlapis → `O(2^d)`, atau secara umum sebanding dengan jumlah jalur root-ke-node.
- **Rata-rata:** bergantung pada derajat sharing subgraf; untuk graf acak dapat berada di antara keduanya.
- **Ruang versi rekursif:** tidak ada himpunan `visited`; yang disimpan hanya `result` berisi `V` paket, `active` sepanjang satu jalur (paling banyak `d` paket), dan stack rekursi sedalam `d`. Total `O(V + d)`, di luar penyimpanan graf `O(V + E)`.

### 6.2 Perbandingan Teori dan Data Empiris

**Skenario diamond (Tabel 5.2, Gambar 5.1–5.3):**

- Jumlah operasi rekursif yang terukur **tepat** mengikuti `2^(d+1) - 1`: `d = 6` menghasilkan {ops_d6} operasi, sedangkan rumus `2^7 - 1 = {fmt_int_id(2**7 - 1)}`; `d = 22` menghasilkan {ops_d22} operasi, sesuai `2^23 - 1 = {fmt_int_id(2**23 - 1)}`. Hal ini sangat sesuai dengan penurunan relasi rekurens.
- Jumlah operasi iteratif juga tepat `V = 2d + 1`: {it_ops_d6} operasi pada `d = 6` (`V = {d6_nodes}`) dan {it_ops_d22} operasi pada `d = 22` (`V = {d22_nodes}`).
- Pada rentang `d >= 18`, penambahan kedalaman sebesar 1 meningkatkan waktu rekursif sekitar **{ratio_text}×** (mendekati faktor 2), sesuai pertumbuhan `O(2^d)`.
- Rasio waktu rekursif/iteratif membesar dari puluhan kali pada `d` kecil menjadi sekitar **{ratio_22}** pada `d = 22` ({fmt_ms(t_rec_22)} ms vs {fmt_ms(t_it_22)} ms).
- Waktu iteratif hampir datar (0,006–0,023 ms) karena jumlah node pada skenario ini hanya {d6_nodes}–{d22_nodes} node; nilainya didominasi biaya tambahan (overhead) pemanggilan Python dan ketelitian alat pengukur waktu (sekitar 0,001 ms), bukan pertumbuhan algoritmik.

**Skenario chain (Tabel 5.3, Gambar 5.4):**

- Kedua algoritma melakukan tepat `n` operasi pada rantai `n` node.
- Waktu keduanya tumbuh mendekati linear; versi rekursif sedikit lebih lambat karena biaya tambahan pemanggilan fungsi rekursif ({fmt_ms(t_rec_2000)} ms vs {fmt_ms(t_it_2000)} ms pada `n = 2 000`).
- Kedalaman rekursi maksimum sama dengan `n` (50–2 000). Ini menunjukkan risiko *stack overflow* jika rantai jauh lebih panjang daripada batas memori stack.

**Skenario random DAG (Tabel 5.4, Gambar 5.5):**

- Rentang `n` 100–100 000 (tiga orde besaran) menunjukkan waktu iteratif tumbuh dari {fmt_ms(t_rand_100)} ms ke {fmt_ms(t_rand_100000)} ms, sejalan dengan `O(V + E)`. Jumlah edge pada graf tumbuh linear terhadap `n` ({fmt_int_id(edges_rand_100)} edge pada `n = 100`; {fmt_int_id(edges_rand_100000)} edge pada `n = 100 000`).
- Pada grafik log-log (Gambar 5.5) pertumbuhan tampak hampir linear; sedikit penyimpangan dari garis lurus ideal dapat disebabkan cache memori, alokasi struktur data, dan biaya tambahan Python per node.

### 6.3 Penyebab Penyimpangan

1. **Ketelitian alat ukur pada ukuran kecil:** waktu iteratif 0,006–0,023 ms berada dekat batas ketelitian pengukuran, sehingga variasinya tidak sepenuhnya mencerminkan pertumbuhan algoritmik.
2. **Biaya tambahan Python:** versi rekursif memiliki biaya per pemanggilan lebih tinggi (membuat dan menghapus *frame* fungsi, mengubah himpunan `active`) dibanding loop iteratif. Ini menjelaskan pengali pada kurva (kurva bergeser ke atas), bukan perubahan kelas kompleksitas.
3. **Median dan noise sistem operasi:** pengukuran 5 ulangan dengan median mengurangi pengaruh noise, tetapi variasi kecil tetap ada pada nilai sub-milidetik.
4. **Memori/cache:** pada skenario random 100 000 node, waktu per node dapat sedikit meningkat karena cache dan alokasi memori; secara asimtotik tetap linear terhadap `V + E`.

### 6.4 Kapan Masing-masing Algoritma Tepat Digunakan

- **Rekursif naive tanpa memoization tidak tepat** untuk package manager nyata yang grafnya dapat memiliki banyak sharing/diamond, karena jumlah jalur dapat eksponensial terhadap jumlah paket.
- **Rekursif dengan memoization/visited** (`visited` menyimpan hasil yang sudah pernah dihitung agar tidak dihitung ulang) akan memiliki kompleksitas waktu `O(V + E)`, tetapi masih memiliki risiko *stack overflow* untuk graf yang sangat dalam (rantai panjang). Untuk ukuran graf package manager, kedalaman dapat melebihi batas stack bahasa pemrograman.
- **Iteratif dengan `visited` tepat digunakan** untuk implementasi package manager produksi: waktu linear `O(V + E)`, tidak dibatasi kedalaman rekursi, dan mudah ditambah pemangkasan pada saat node dimasukkan ke worklist untuk menghemat memori.

## 7. Kesimpulan

Dengan demikian, untuk package manager yang graf dependensinya dapat berbentuk diamond, versi iteratif dengan `visited` terbukti lebih baik daripada versi rekursif naive. Ringkasan temuan:

1. Resolusi dependensi transitif pada package manager Lingua Tungga dapat dimodelkan sebagai pencarian reachability pada graf dependensi.
2. Versi rekursif naive memiliki kompleksitas terburuk `O(2^d)` pada graf diamond, sedangkan versi iteratif dengan `visited` selalu `O(V + E)`.
3. Hasil empiris sesuai dengan teori: jumlah operasi rekursif tepat `2^(d+1) - 1` dan waktu rekursif berlipat sekitar 2 kali setiap penambahan kedalaman; versi iteratif tetap linear dan jauh lebih cepat pada graf dengan sharing.
4. Kedua versi menghasilkan keluaran identik pada seluruh pengujian kebenaran, termasuk kasus tepi dan siklus.
5. Untuk studi kasus package manager, algoritma iteratif dengan himpunan `visited` adalah pilihan yang tepat dari sisi efisiensi waktu dan keamanan kedalaman rekursi.

## 8. Referensi

1. Dokumen tugas CAK2BAB2 — *Deskripsi Tugas Besar Semester Ganjil 2026/2027*.
2. [Repositori Lingua Tungga](https://github.com/gntrees/lingua-tungga) — README dan [spesifikasi bahasa](https://github.com/gntrees/lingua-tungga/blob/main/docs/spec.md).
3. [Dokumentasi package manager Lingua Tungga](https://github.com/gntrees/lingua-tungga/blob/main/docs/package-manager.md) dan [desain import v4](https://github.com/gntrees/lingua-tungga/blob/main/docs/import-v4.md).
4. [Sumber crate lt-pkg](https://github.com/gntrees/lingua-tungga/blob/main/crates/lt-pkg/src/lib.rs) (`resolve_deep`, `prune_lock`) dan [sumber crate lt-hir](https://github.com/gntrees/lingua-tungga/blob/main/crates/lt-hir/src/check.rs) (`check_bindings`).
5. [Dokumentasi resmi Lingua Tungga](https://lingua-tungga.gntrees.com/).
6. Python Software Foundation, *The Python Standard Library — [time](https://docs.python.org/3.12/library/time.html), [random](https://docs.python.org/3.12/library/random.html), [csv](https://docs.python.org/3.12/library/csv.html)* (Python 3.12).
7. [Dokumentasi matplotlib](https://matplotlib.org/).

## 9. Lampiran

### 9.1 Kode Sumber

Kode sumber tugas tersedia daring pada repositori:

**https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency**

Berkas utama pada repositori tersebut:

- [src/graph.py](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency/blob/main/src/graph.py) — model graf dan I/O JSON
- [src/generator.py](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency/blob/main/src/generator.py) — generator pseudo-acak ber-seed
- [src/closure_recursive.py](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency/blob/main/src/closure_recursive.py) — implementasi rekursif
- [src/closure_iterative.py](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency/blob/main/src/closure_iterative.py) — implementasi iteratif
- [src/cli.py](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency/blob/main/src/cli.py) — program utama (generate, run, correctness, benchmark)
- [src/plot.py](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency/blob/main/src/plot.py) — pembuat grafik
- [tests/test_correctness.py](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency/blob/main/tests/test_correctness.py) — pengujian kebenaran
- [results/raw_measurements.csv](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency/blob/main/results/raw_measurements.csv) — data mentah pengukuran
- [report/build_report.py](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency/blob/main/report/build_report.py) — skrip pembuat laporan ini

### 9.2 Pernyataan Penggunaan Alat Bantu

Laporan dan kode sumber ini disusun dengan bantuan alat bantu AI (coding assistant). Seluruh kode, data mentah, dan analisis telah diperiksa serta dipahami oleh anggota kelompok, dan hasil pengukuran dapat direproduksi menggunakan seed dan langkah yang didokumentasikan pada README repositori kode sumber.

### 9.3 Reproduksi

Versi bahasa, pustaka, perintah pengujian kebenaran, perintah benchmark, dan pembuatan grafik didokumentasikan pada [README repositori kode sumber](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency#readme). Seluruh data uji dibangkitkan ulang secara deterministik menggunakan seed `103042580006` dan generator yang dijelaskan pada Bagian 4.2.
"""
    return md


def main() -> None:
    md = build_markdown()
    md_path = REPORT_DIR / "laporan.md"
    md_path.write_text(md, encoding="utf-8")

    try:
        import markdown  # type: ignore

        html_body = markdown.markdown(md, extensions=["tables", "fenced_code"])
        html = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<title>Laporan Tugas Besar CAK2BAB2</title>
<style>
@page {{ size: A4; margin: 18mm 16mm; }}
body {{ font-family: "DejaVu Sans", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #111; max-width: 900px; margin: 0 auto; padding: 24px; }}
h1 {{ font-size: 20pt; line-height: 1.25; border-bottom: 2px solid #222; padding-bottom: 8px; }}
h2 {{ font-size: 14pt; margin-top: 22px; border-bottom: 1px solid #bbb; padding-bottom: 4px; }}
h3 {{ font-size: 12pt; margin-top: 16px; }}
table {{ border-collapse: collapse; width: 100%; margin: 8px 0 16px; font-size: 8.8pt; }}
th, td {{ border: 1px solid #999; padding: 4px 5px; text-align: left; vertical-align: top; }}
th {{ background: #eee; }}
code, pre {{ font-family: "DejaVu Sans Mono", monospace; font-size: 8.8pt; }}
pre {{ background: #f5f5f5; border: 1px solid #ddd; padding: 8px; white-space: pre-wrap; word-break: break-word; }}
img {{ max-width: 100%; height: auto; display: block; margin: 8px auto 6px; page-break-inside: avoid; }}
p {{
}}
a {{ color: #0645ad; }}
</style>
</head>
<body>
{html_body}
</body>
</html>
"""
        (REPORT_DIR / "laporan.html").write_text(html, encoding="utf-8")
        print("wrote", md_path, "and", REPORT_DIR / "laporan.html")
    except ImportError:
        print("wrote", md_path, "(module markdown tidak tersedia; HTML dilewati)")


if __name__ == "__main__":
    main()
