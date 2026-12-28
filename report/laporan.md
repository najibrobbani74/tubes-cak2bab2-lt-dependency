# Analisis Kompleksitas Resolusi Dependensi Transitif pada Package Manager Lingua Tungga: DFS Rekursif Tanpa Memoization vs Worklist Iteratif

**Tugas Besar CAK2BAB2 — Analisis Kompleksitas Algoritma**
**Semester Ganjil 2026/2027**

## 1. Identitas Anggota dan Tujuan Laporan

| Nama | NIM |
|---|---|
| Muhammad Najib Robbani | 103042580006 |

Seed data uji: **103042580006** (jumlah NIM anggota kelompok).

**Tujuan laporan ini** adalah membandingkan dua cara mencari seluruh paket yang dibutuhkan oleh sebuah paket pada package manager Lingua Tungga: cara **rekursif** dan cara **iteratif**. Perbandingan dilakukan dari dua sisi: teori kompleksitas waktu dan hasil pengukuran nyata (waktu berjalan, jumlah operasi, dan kedalaman rekursi). Hasilnya dipakai untuk menentukan algoritma mana yang lebih tepat untuk kasus package manager.

Laporan disusun berurutan: masalah (Bagian 2), algoritma (Bagian 3), metode dan hasil (Bagian 4–5), analisis teori (Bagian 6), dan kesimpulan (Bagian 7).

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

Jika root-nya `app`, maka seluruh paket yang harus tersedia adalah `{app, ui, util, core}`. Bentuk *diamond* muncul ketika dua paket (misalnya `ui` dan fitur lain) sama-sama membutuhkan `util`, sehingga `util` dapat dicapai melalui lebih dari satu jalur.

**Klarifikasi metodologi:** aplikasi yang diuji pada tugas ini adalah program simulasi mandiri berbahasa Python yang memodelkan graf dependensi tersebut dengan data sintetis ber-seed. Program ini **tidak menjalankan compiler `lt` secara langsung**; repositori Lingua Tungga menjadi acuan domain, konteks nyata, dan model masalah.

### 2.2 Deskripsi masalah dengan bahasa sederhana

Bayangkan sebuah proyek membutuhkan paket **A**. Paket A sendiri membutuhkan paket **B** dan **C**. Paket B membutuhkan **D**, dan paket C juga membutuhkan **D**. Pertanyaannya: **paket apa saja yang harus tersedia agar A bisa dipakai?** Jawabannya adalah A, B, C, dan D. Kumpulan paket itulah yang disebut **transitive dependency closure**.

Package manager Lingua Tungga melakukan pekerjaan ini ketika pengguna menjalankan `lt add`, `lt update`, atau `lt vendor`. Hal ini terdokumentasi pada [dokumentasi package manager](https://github.com/gntrees/lingua-tungga/blob/main/docs/package-manager.md) dan [desain import v4](https://github.com/gntrees/lingua-tungga/blob/main/docs/import-v4.md), serta diimplementasikan pada [sumber lt-pkg](https://github.com/gntrees/lingua-tungga/blob/main/crates/lt-pkg/src/lib.rs) (fungsi `resolve_deep` dan `prune_lock`).

Secara formal, masalah dimodelkan sebagai **graf berarah** `G = (V, E)`:

- **node** `v ∈ V` menyatakan sebuah paket;
- **edge** berarah `(u, v) ∈ E` menyatakan bahwa paket `u` bergantung pada paket `v`;
- **masukan** adalah graf dependensi dan himpunan paket root `R` (paket awal yang ditanyakan);
- **keluaran** adalah daftar paket yang dapat dijangkau dari `R` (istilah Inggrisnya *reachable*), diurutkan abjad agar hasil kedua algoritma bisa dibandingkan langsung.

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
2. Graf dependensi nyata dapat berbentuk **diamond** (banyak paket memakai dependensi yang sama), sehingga perbedaan cara mencatat paket yang sudah dikunjungi sangat terasa.
3. Tidak termasuk daftar studi kasus terlarang (Fibonacci, faktorial, Menara Hanoi, binary search murni, perpangkatan, atau pengurutan umum tanpa konteks). Pengecekan daftar pengajuan daring pada 28 Desember 2026 tidak menunjukkan topik serupa.

## 3. Deskripsi Algoritma

Kedua algoritma menerima masukan graf dependensi dan daftar root, lalu menghasilkan himpunan paket yang dapat dijangkau yang sama. Keluaran diurutkan abjad sebelum dibandingkan/dicetak.

### 3.1 Versi Rekursif (DFS / Depth-First Search sederhana, tanpa memoization)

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
| `active` | Himpunan paket pada jalur saat ini; hanya untuk mencegah siklus, bukan untuk melewati paket yang sudah pernah dikunjungi. |

Untuk versi iteratif: `roots` adalah daftar paket awal, `visited` adalah himpunan paket yang sudah selesai diproses, dan `stack` adalah daftar tunggu (tumpukan, LIFO) paket yang akan diproses.

Versi ini **tidak** memakai himpunan `visited` global. Akibatnya, paket yang dapat dicapai melalui banyak jalur akan dieksplorasi ulang melalui setiap jalur. Baris `active.remove(v)` penting: setelah selesai menelusuri satu cabang, `v` dihapus dari jalur aktif agar cabang lain tidak salah mengira terjadi siklus.

### 3.2 Versi Iteratif (daftar tunggu + `visited`)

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

Versi ini memproses setiap node paling banyak sekali dan memeriksa setiap edge dari node yang diproses sekali. Karena tidak ada pemanggilan fungsi ke diri sendiri, versi ini tidak bergantung pada batas kedalaman rekursi Python.

### 3.3 Contoh penelusuran graf kecil

Misalkan A membutuhkan B dan C, lalu B dan C sama-sama membutuhkan D (`A → B, A → C, B → D, C → D`).

- **Rekursif:** A memanggil B, B memanggil D (D dicatat), kembali ke A, lalu A memanggil C, C memanggil D lagi. D dikunjungi **dua kali**, sehingga total pemanggilan fungsi = 5 (A, B, D, C, D) untuk 4 paket.
- **Iteratif:** A diproses dan memasukkan B, C; B diproses dan memasukkan D; C diproses dan D sudah ada di `visited`/tidak diproses ulang; D diproses sekali. Total node diproses = **4** (A, B, C, D).

Perbedaan utamanya adalah: jika beberapa paket memakai dependensi yang sama, versi rekursif mengerjakannya berulang kali, sedangkan versi iteratif hanya sekali.

### 3.4 Alasan pemilihan algoritma

Kedua versi dipilih karena dependensi bisa bercabang lalu menyatu lagi (diamond). Pada bentuk itu, mencatat paket yang sudah dikunjungi atau tidak sangat memengaruhi lama penelusuran. Versi rekursif adalah cara paling langsung dan mudah dipahami, sedangkan versi iteratif dengan `visited` adalah cara yang biasa dipakai package manager sungguhan.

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
- Setiap ukuran menggunakan seed turunan `random.Random(f"{seed}:{scenario}:{ukuran}")`, sehingga data dapat direproduksi secara independen.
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

> **Catatan format angka:** pada laporan ini koma (`,`) adalah pemisah desimal dan spasi adalah pemisah ribuan. Contoh: `0,048` berarti nol koma nol empat delapan; `2 047` berarti dua ribu empat puluh tujuh. Nilai pada tabel adalah median 5 ulangan.

### 5.1 Pengujian Kebenaran

Seluruh 13 kasus uji (termasuk graf kosong, node tunggal, siklus, siklus dengan ekor, diamond, multi-root, disconnected, chain, dan DAG acak) menghasilkan keluaran identik antara versi rekursif, versi iteratif, dan **pembanding BFS** (lihat glosarium; hasilnya dianggap benar). Pada seluruh 260 baris benchmark, hash keluaran versi rekursif dan iteratif juga identik untuk setiap ukuran. Pada baris `diamond_small`, paket D dikunjungi dua kali oleh versi rekursif sehingga operasinya 5, bukan 4.

**Tabel 5.1** Hasil pengujian kebenaran. Kolom `Ops rek.` = jumlah pemanggilan fungsi rekursif; `Ops iter.` = jumlah node diproses; `Depth rek.` = kedalaman rekursi maksimum.

| Kasus | V | E | Hasil | Ops rek. | Ops iter. | Depth rek. | Cocok |
| --- | --- | --- | --- | --- | --- | --- | --- |
| empty | 0 | 0 | 0 | 0 | 0 | 0 | Ya |
| single_node | 1 | 0 | 1 | 1 | 1 | 1 | Ya |
| single_self_loop | 1 | 1 | 1 | 2 | 1 | 2 | Ya |
| two_node_cycle | 2 | 2 | 2 | 3 | 2 | 3 | Ya |
| cycle_with_tail | 4 | 3 | 4 | 4 | 4 | 4 | Ya |
| diamond_small | 4 | 4 | 4 | 5 | 4 | 3 | Ya |
| multi_root_overlap | 4 | 3 | 4 | 5 | 4 | 3 | Ya |
| disconnected | 4 | 2 | 2 | 2 | 2 | 2 | Ya |
| chain_12 | 12 | 11 | 12 | 12 | 12 | 12 | Ya |
| diamond_7 | 15 | 25 | 15 | 223 | 15 | 8 | Ya |
| random_20 | 20 | 34 | 20 | 48 | 20 | 4 | Ya |
| random_50 | 50 | 92 | 50 | 144 | 50 | 4 | Ya |
| random_100 | 100 | 188 | 100 | 280 | 100 | 4 | Ya |

### 5.2 Skenario Diamond (Kasus Terburuk Rekursif)

**Tabel 5.2** Waktu dan operasi pada graf diamond. `V` = jumlah node, `E` = jumlah edge, `d` = kedalaman.

| d | V | E | Rekursif (ms) | Ops rekursif | Depth rek. | Iteratif (ms) | Ops iteratif | Rasio waktu |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | 13 | 22 | 0,048 | 127 | 7 | 0,006 | 13 | 8,2 kali |
| 8 | 17 | 30 | 0,207 | 511 | 9 | 0,008 | 17 | 27,2 kali |
| 10 | 21 | 38 | 1,07 | 2 047 | 11 | 0,013 | 21 | 84,8 kali |
| 12 | 25 | 46 | 3,73 | 8 191 | 13 | 0,010 | 25 | 365 kali |
| 14 | 29 | 54 | 14,77 | 32 767 | 15 | 0,012 | 29 | 1 268 kali |
| 16 | 33 | 62 | 58,93 | 131 071 | 17 | 0,014 | 33 | 4 300 kali |
| 18 | 37 | 70 | 242,4 | 524 287 | 19 | 0,015 | 37 | 16 361 kali |
| 19 | 39 | 74 | 477,3 | 1 048 575 | 20 | 0,016 | 39 | 29 684 kali |
| 20 | 41 | 78 | 986,5 | 2 097 151 | 21 | 0,017 | 41 | 57 956 kali |
| 21 | 43 | 82 | 2 200,6 | 4 194 303 | 22 | 0,023 | 43 | 96 720 kali |
| 22 | 45 | 86 | 4 530,6 | 8 388 607 | 23 | 0,019 | 45 | 238 266 kali |

Gambar 5.1 menunjukkan waktu berjalan kedua algoritma terhadap kedalaman `d`. Versi rekursif meningkat sangat cepat secara eksponensial, sedangkan versi iteratif hampir datar.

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

| n | V | E | Rekursif (ms) | Depth rek. | Ops rek. | Iteratif (ms) | Ops iter. |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 50 | 50 | 49 | 0,025 | 50 | 50 | 0,020 | 50 |
| 100 | 100 | 99 | 0,075 | 100 | 100 | 0,042 | 100 |
| 200 | 200 | 199 | 0,164 | 200 | 200 | 0,077 | 200 |
| 300 | 300 | 299 | 0,213 | 300 | 300 | 0,109 | 300 |
| 500 | 500 | 499 | 0,424 | 500 | 500 | 0,189 | 500 |
| 700 | 700 | 699 | 0,688 | 700 | 700 | 0,305 | 700 |
| 1 000 | 1 000 | 999 | 0,922 | 1000 | 1 000 | 0,420 | 1 000 |
| 1 300 | 1 300 | 1 299 | 1,36 | 1300 | 1 300 | 0,578 | 1 300 |
| 1 600 | 1 600 | 1 599 | 1,48 | 1600 | 1 600 | 0,637 | 1 600 |
| 2 000 | 2 000 | 1 999 | 1,76 | 2000 | 2 000 | 1,10 | 2 000 |

Gambar 5.4 menunjukkan bahwa pada graf rantai kedua algoritma tumbuh kira-kira linear; versi rekursif sedikit lebih lambat karena biaya pemanggilan fungsi.

![Gambar 5.4 Waktu berjalan pada graf rantai](../results/plots/running_time_chain.png)

**Gambar 5.4** Kasus terbaik — waktu berjalan pada graf rantai.

### 5.4 Skenario Random DAG (Skala Iteratif)

**Tabel 5.4** Skala iteratif pada DAG acak. `Edge diperiksa` = banyaknya relasi dependensi yang dicek.

| n | V | E | Iteratif (ms) | Ops iteratif | Edge diperiksa |
| --- | --- | --- | --- | --- | --- |
| 100 | 100 | 188 | 0,067 | 100 | 188 |
| 200 | 200 | 348 | 0,139 | 200 | 348 |
| 500 | 500 | 888 | 0,327 | 500 | 888 |
| 1 000 | 1 000 | 1 734 | 0,561 | 1 000 | 1 734 |
| 2 000 | 2 000 | 3 496 | 1,03 | 2 000 | 3 496 |
| 5 000 | 5 000 | 8 827 | 2,67 | 5 000 | 8 827 |
| 10 000 | 10 000 | 17 515 | 5,93 | 10 000 | 17 515 |
| 20 000 | 20 000 | 35 023 | 16,30 | 20 000 | 35 023 |
| 50 000 | 50 000 | 87 715 | 94,59 | 50 000 | 87 715 |
| 100 000 | 100 000 | 176 055 | 138,1 | 100 000 | 176 055 |

Gambar 5.5 memakai skala log pada kedua sumbu; hubungan yang mendekati garis lurus menunjukkan pertumbuhan yang mendekati linear.

![Gambar 5.5 Skala iteratif pada DAG acak](../results/plots/scaling_iterative_random.png)

**Gambar 5.5** Skala iteratif pada DAG acak (sumbu log-log).

## 6. Analisis Kompleksitas dan Perbandingan

### 6.1 Penurunan Kompleksitas Teoretis

#### Versi iteratif — analisis penjumlahan

Misalkan `V = |V|` dan `E = |E|`. Setiap node dimasukkan ke `visited` paling banyak sekali. Untuk setiap node yang diproses, seluruh edge keluar diperiksa sekali. Secara sederhana: setiap paket menyumbang 1 operasi kunjungan ditambah 1 operasi untuk tiap dependensi yang dimilikinya. Jumlah operasi:

`T(V, E) = O(Σ_{v∈V} (1 + outdegree(v))) = O(V + E)`

Notasi `O(V + E)` berarti waktu tumbuh sebanding dengan jumlah paket ditambah jumlah dependensi. Hasil ini berlaku untuk kasus terbaik, rata-rata, dan terburuk.

Ruang yang digunakan versi iteratif: `visited` berukuran `O(V)`. Stack bisa berukuran sampai `O(E)` karena sebuah node dapat dimasukkan lebih dari sekali sebelum akhirnya diproses (implementasi ini memeriksa `visited` saat node diambil dari stack). Jika pengecekan `visited` dilakukan saat memasukkan node ke stack, ruang stack bisa ditekan menjadi `O(V)`.

#### Versi rekursif — relasi rekurens

Pada graf diamond lengkap dengan `d` transisi dan lebar 2, misalkan `T(d)` adalah jumlah pemanggilan rekursif dari root. Root dan setiap node perantara memiliki 2 anak; node daun adalah kasus dasar (base case), yaitu titik berhenti.

- `T(0) = 1` (satu node daun, tanpa anak)
- `T(d) = 2·T(d - 1) + 1` untuk `d >= 1` (1 pemanggilan untuk node ini + 2 sub-pohon anak)

Hitung beberapa nilai untuk melihat polanya:

- `T(0) = 1`
- `T(1) = 2·1 + 1 = 3`
- `T(2) = 2·3 + 1 = 7`
- `T(3) = 2·7 + 1 = 15`

Polanya adalah `2^(d+1) - 1`. Pembuktian dengan induksi: untuk `d = 0`, `2^1 - 1 = 1` (benar). Jika `T(d-1) = 2^d - 1`, maka `T(d) = 2·(2^d - 1) + 1 = 2^(d+1) - 1` (terbukti).

Jadi `T(d) = O(2^d)`. Karena `V = 1 + 2d`, maka `d = (V - 1) / 2`, sehingga `T(V) = O(2^(V/2))` — eksponensial terhadap jumlah node pada graf diamond lengkap.

- **Terbaik:** graf rantai atau pohon tanpa dependensi yang dipakai bersama → setiap node dikunjungi sekali → `O(V + E)`.
- **Terburuk:** graf diamond berlapis → `O(2^d)`, atau secara umum sebanding dengan jumlah jalur root-ke-node.
- **Rata-rata:** tergantung seberapa banyak dependensi dipakai bersama. Untuk graf acak, waktunya bisa berada di antara dua kasus di atas.
- **Ruang versi rekursif:** tidak ada himpunan `visited`; yang disimpan hanya `result` berisi `V` paket, `active` sepanjang satu jalur (paling banyak `d` paket), dan stack rekursi sedalam `d`. Total `O(V + d)`, di luar penyimpanan graf `O(V + E)`.

### 6.2 Perbandingan Teori dan Data Empiris

Pada skenario diamond (Tabel 5.2, Gambar 5.1–5.3), jumlah operasi rekursif mengikuti `2^(d+1) - 1`: `d = 6` menghasilkan 127 operasi, sedangkan `2^7 - 1 = 127`; `d = 22` menghasilkan 8388607 operasi, sesuai `2^23 - 1 = 8 388 607`. Hasil ini sesuai dengan penurunan relasi rekurens. Jumlah operasi iteratif juga sama dengan `V = 2d + 1`: 13 operasi pada `d = 6` (`V = 13`) dan 45 operasi pada `d = 22` (`V = 45`).

Untuk `d >= 18`, setiap kenaikan `d` sebesar 1 membuat waktu rekursif naik sekitar 2 kali lipat (data: 1,97–2,23 kali), sesuai pertumbuhan `O(2^d)`. Rasio waktu rekursif terhadap iteratif meningkat dari puluhan kali pada `d` kecil menjadi sekitar 238 266 kali pada `d = 22` (4 530,6 ms vs 0,019 ms). Waktu iteratif hampir tidak berubah (0,006–0,023 ms) karena grafnya hanya berisi 13–45 node; nilai ini lebih dipengaruhi biaya pemanggilan Python dan ketelitian alat ukur (sekitar 0,001 ms).

Pada skenario chain (Tabel 5.3, Gambar 5.4), kedua algoritma melakukan tepat `n` operasi pada rantai `n` node. Waktu keduanya tumbuh mendekati linear; versi rekursif sedikit lebih lambat karena biaya tambahan pemanggilan fungsi rekursif (1,76 ms vs 1,10 ms pada `n = 2 000`). Kedalaman rekursi maksimum sama dengan `n` (50–2 000), sehingga rantai yang jauh lebih panjang dapat terkena *stack overflow*.

Pada skenario random DAG (Tabel 5.4, Gambar 5.5), rentang `n` 100–100 000 (tiga orde besaran) menunjukkan waktu iteratif tumbuh dari 0,067 ms ke 138,1 ms, sejalan dengan `O(V + E)`. Jumlah edge pada graf tumbuh linear terhadap `n` (188 edge pada `n = 100`; 176 055 edge pada `n = 100 000`). Pada grafik log-log (Gambar 5.5), pertumbuhannya hampir lurus. Sedikit penyimpangan bisa berasal dari cache memori, alokasi struktur data, dan biaya tambahan Python per node.

### 6.3 Penyebab Penyimpangan

1. **Ketelitian alat ukur pada ukuran kecil:** waktu iteratif 0,006–0,023 ms berada dekat batas ketelitian pengukuran, sehingga variasinya tidak sepenuhnya mencerminkan pertumbuhan algoritmik.
2. **Biaya tambahan Python:** versi rekursif memiliki biaya per pemanggilan lebih tinggi (membuat dan menghapus kerangka fungsi atau *frame*, mengubah himpunan `active`) dibanding loop iteratif. Ini menjelaskan pengali pada kurva (kurva bergeser ke atas), bukan perubahan kelas kompleksitas.
3. **Median dan gangguan sistem operasi (noise):** pengukuran 5 ulangan dengan median mengurangi pengaruh gangguan, tetapi variasi kecil tetap ada pada nilai sub-milidetik.
4. **Memori/cache:** pada skenario random 100 000 node, waktu per node dapat sedikit meningkat karena cache dan alokasi memori; secara asimtotik tetap linear terhadap `V + E`.

### 6.4 Kapan Masing-masing Algoritma Tepat Digunakan

- **Rekursif tanpa memoization kurang cocok** untuk package manager nyata yang grafnya dapat memiliki banyak dependensi yang dipakai bersama, karena jumlah jalur dapat tumbuh eksponensial terhadap jumlah paket.
- **Rekursif dengan memoization** (hasil yang sudah dihitung disimpan) juga memiliki kompleksitas waktu `O(V + E)`, tetapi masih bisa terkena *stack overflow* jika rantainya sangat dalam. Untuk ukuran graf package manager, kedalaman dapat melebihi batas stack bahasa pemrograman.
- **Iteratif dengan `visited` lebih cocok** untuk package manager produksi pada model pengujian ini: waktu linear `O(V + E)`, selama memori stack cukup, tidak dibatasi kedalaman rekursi, dan mudah ditambah pemangkasan saat node dimasukkan ke daftar tunggu untuk menghemat memori.

## 7. Kesimpulan

Dengan demikian, pada model pengujian ini, untuk package manager yang graf dependensinya dapat berbentuk diamond, versi iteratif dengan `visited` lebih baik daripada versi rekursif tanpa memoization. Ringkasan temuan:

1. Resolusi dependensi transitif pada package manager Lingua Tungga dapat dimodelkan sebagai pencarian reachability pada graf dependensi.
2. Versi rekursif tanpa memoization memiliki kompleksitas terburuk `O(2^d)` pada graf diamond, sedangkan versi iteratif dengan `visited` berada di kelas `O(V + E)` untuk semua kasus.
3. Hasil empiris sesuai dengan teori: jumlah operasi rekursif mengikuti `2^(d+1) - 1` dan waktu rekursif berlipat sekitar 2 kali setiap penambahan kedalaman; versi iteratif tetap linear dan lebih cepat pada graf dengan dependensi yang dipakai bersama.
4. Kedua versi menghasilkan keluaran identik pada seluruh pengujian kebenaran, termasuk kasus tepi dan siklus.
5. Untuk studi kasus package manager pada pengujian ini, algoritma iteratif dengan himpunan `visited` lebih tepat dari sisi efisiensi waktu dan keamanan kedalaman rekursi.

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

Laporan dan kode sumber ini disusun dengan bantuan alat bantu AI (coding assistant). Seluruh kode, data mentah, dan analisis telah diperiksa dan dipahami oleh penulis, dan hasil pengukuran dapat direproduksi menggunakan seed dan langkah yang didokumentasikan pada README repositori kode sumber.

### 9.3 Reproduksi

Versi bahasa, pustaka, perintah pengujian kebenaran, perintah benchmark, dan pembuatan grafik didokumentasikan pada [README repositori kode sumber](https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency#readme). Seluruh data uji dapat dibangkitkan ulang secara deterministik menggunakan generator yang dijelaskan pada Bagian 4.2.
