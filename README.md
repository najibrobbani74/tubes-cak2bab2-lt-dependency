# Tugas Besar CAK2BAB2 — Transitive Dependency Closure Lingua Tungga

Repositori: https://github.com/najibrobbani74/tubes-cak2bab2-lt-dependency

## Studi kasus

Penentuan seluruh paket yang reachable (transitive dependency closure) dari
paket root pada package manager **Lingua Tungga** (`lt add`, `lt update`,
`lt vendor`). Model graf:

- node = paket;
- edge berarah `(u, v)` = paket `u` bergantung pada paket `v`;
- input = graf dependensi + daftar root;
- output = daftar terurut kanonik paket yang reachable dari root.

Dua versi algoritma:

| Versi | Ide | Kompleksitas |
|---|---|---|
| Rekursif naive | DFS rekursif tanpa memoization global; hanya mencegah siklus lewat himpunan jalur aktif | Terburuk `O(2^d)` / sebanding jumlah jalur; terbaik `O(V+E)` |
| Iteratif | Worklist stack + himpunan `visited` | Semua kasus `O(V+E)` |

Keluaran kedua versi dijamin sama dan diuji pada `src/correctness.py`.

## Identitas dan seed

- Anggota: **Muhammad Najib Robbani — 103042580006**
- Seed data uji: **103042580006** (jumlah NIM anggota; perbarui jika ada anggota lain)
- Lingkungan pengukuran: Python 3.12.3, matplotlib 3.11.0, Linux x86_64
  (Ubuntu, kernel 6.8.0-51-generic), AMD Ryzen 3 3250U, RAM ±13 GiB.

## Struktur

```
src/
  graph.py              model graf, load/save JSON, oracle BFS
  generator.py          generator pseudo-acak ber-seed (diamond, chain, random)
  closure_recursive.py  versi rekursif + penghitung operasi/kedalaman
  closure_iterative.py  versi iteratif + penghitung operasi
  correctness.py        kasus uji kebenaran
  cli.py                antarmuka generate / run / correctness / benchmark
  plot.py               pembuat grafik dari CSV mentah
tests/
  test_correctness.py
results/
  raw_measurements.csv  (dihasilkan benchmark)
  correctness.csv       (dihasilkan correctness)
  plots/
report/
  laporan.md / laporan.html / laporan.pdf
  figures/*.dot         (sumber diagram Graphviz)
  figures/*.svg         (hasil render Graphviz)
```

## Cara menjalankan

Jalankan dari folder `tubes-lt-dependency`:

```sh
cd tubes-lt-dependency

# 1. Uji kebenaran
python3 -m unittest discover -s tests -v
python3 -m src.cli correctness --seed 103042580006 --out results/correctness.csv

# 2. Generate satu graf ke berkas JSON (opsional)
python3 -m src.cli generate --scenario diamond --depth 8 --seed 103042580006 --out /tmp/graph.json

# 3. Jalankan satu algoritma pada berkas
python3 -m src.cli run --input /tmp/graph.json --algorithm iterative

# 4. Benchmark penuh (≥10 ukuran, 5 ulangan) -> CSV mentah
python3 -m src.cli benchmark --seed 103042580006 --repeats 5 --out results/raw_measurements.csv

# 5. Smoke test cepat (bukan data laporan)
python3 -m src.cli benchmark --quick --out /tmp/quick.csv

# 6. Buat grafik dari CSV
python3 -m src.plot --csv results/raw_measurements.csv --outdir results/plots
```

## Generator data

Semua generator deterministik untuk `(seed, skenario, ukuran)`. Seed turunan
memakai `random.Random(f"{seed}:{scenario}:{ukuran}")`.

1. **diamond** — graf berlapis: 1 root, `depth` transisi, lebar 2 node per layer.
   Jumlah jalur root→leaf = `2^depth` (default `noise=0`). Label node dan urutan
   adjacency dibangkitkan pseudo-acak memakai seed. Opsi `--noise` dapat menghapus
   sebagian edge bila diperlukan untuk uji variasi tambahan. Ini skenario terburuk
   untuk rekursif dan dijalankan untuk kedua algoritma.
2. **chain** — rantai `n` node, kasus terbaik kedua algoritma.
3. **random** — DAG berlapis acak `n` node (4 layer, out-degree 1–3, setiap node
   layer berikut dijamin punya incoming edge). Dipakai sebagai pelengkap skala
   iteratif pada rentang 100–100.000 node (≥2 orde besaran).

Untuk algoritma eksponensial, ukuran `diamond` dibatasi agar tiap percobaan
≤ 60 detik sesuai ketentuan tugas; ukuran `d` default: 6, 8, 10, 12, 14, 16, 18,
19, 20, 21, 22. Rentang skala besar (≥2 orde besaran) ditunjukkan oleh skenario
iteratif `random`.

## Kolom CSV mentah

`timestamp, scenario, algorithm, n_nodes, n_edges, param_d, param_w, seed,
repetition, time_ms, op_count, edge_checks, max_recursion_depth, result_size,
output_hash`

- `time_ms`: waktu dinding satu eksekusi (`time.perf_counter`).
- `op_count`: rekursif = jumlah pemanggilan fungsi; iteratif = jumlah node diproses.
- `edge_checks`: jumlah edge yang diperiksa.
- `max_recursion_depth`: kedalaman rekursi maksimum (0 untuk iteratif).
- `output_hash`: SHA-256 16 hex dari daftar hasil terurut (verifikasi keluaran sama).

## Catatan metodologis

- Implementasi rekursif naive sengaja tidak memakai `visited` global; ini kontras
  utama terhadap worklist iteratif. Implementasi nyata di repo Lingua Tungga
  (`crates/lt-pkg/src/lib.rs::resolve_deep`) sudah memakai `seen`, sehingga
  linear — perbedaan ini dijelaskan di laporan.
- Pengukuran dijalankan satu proses, tanpa paralelisme, dengan warm-up kecil.
- Data mentah disimpan lengkap; grafik dibuat dari median per ukuran.
