"""Prepare the ENCODE GM12878 peak data for the course (run once, on the Mac).

    python3 colab/prepare/peaks.py /Volumes/Untitled/biological-data-visualised

Writes colab/data/peaks-encode-gm12878/derived/:
  ctcf-peaks.csv.gz, h3k4me3-peaks.csv.gz   the ENCODE narrowPeak calls, unchanged
                                            except for column names
  tss-protein-coding.csv.gz                 one TSS per GENCODE v50 basic
                                            protein-coding gene
  tss-profile.csv.gz                        fold change in 100 bp bins, -3..+3 kb
                                            around every TSS, both marks
  locus-signal.csv.gz                       fold change in 50 bp bins over one
                                            locus (LOCUS below), both marks
  locus-genes.csv                           GENCODE genes and exons in that locus
"""
from __future__ import annotations

import csv
import gzip
import re
import sys
from pathlib import Path

import numpy as np
import pyBigWig

RAW = Path(sys.argv[1])
P = RAW / "peaks-encode-gm12878"
A = RAW / "annotation-hg38"
OUT = Path(__file__).resolve().parents[1] / "data" / "peaks-encode-gm12878" / "derived"
OUT.mkdir(parents=True, exist_ok=True)

BW = {"CTCF": P / "CTCF_GM12878_foldchange_ENCFF734CUT.bigWig",
      "H3K4me3": P / "H3K4me3_GM12878_foldchange_ENCFF927KAJ.bigWig"}
PEAKS = {"ctcf": P / "CTCF_GM12878_IDRpeaks_ENCFF797SDL.bed.gz",
         "h3k4me3": P / "H3K4me3_GM12878_peaks_ENCFF228GWY.bed.gz"}
CHROMS = [f"chr{c}" for c in list(range(1, 23)) + ["X"]]
LOCUS = ("chr16", 28_850_000, 29_050_000)   # CD19, a B-cell gene active in GM12878
FLANK, BIN = 3000, 100

# 1. Peaks: narrowPeak -> CSV with names
cols = ["chrom", "start", "end", "name", "score", "strand",
        "signal", "p", "q", "summit"]
for name, path in PEAKS.items():
    with gzip.open(path, "rt") as f, gzip.open(OUT / f"{name}-peaks.csv.gz", "wt") as o:
        w = csv.writer(o)
        w.writerow(["chrom", "start", "end", "signal_value", "neg_log10_p",
                    "neg_log10_q", "summit_offset"])
        for line in f:
            x = line.rstrip("\n").split("\t")
            if x[0] in CHROMS:
                w.writerow([x[0], x[1], x[2], x[6], x[7], x[8], x[9]])

# 2. TSS of protein-coding genes, and all genes/exons in the locus
tss, locus = [], []
attr = lambda s, k: (re.search(f'{k} "([^"]+)"', s) or [None, ""])[1]
with gzip.open(A / "gencode.v50.basic.annotation.gtf.gz", "rt") as f:
    for line in f:
        if line.startswith("#"):
            continue
        x = line.split("\t")
        if x[2] not in ("gene", "exon"):
            continue
        chrom, s, e, strand, a = x[0], int(x[3]), int(x[4]), x[6], x[8]
        gtype = attr(a, "gene_type")
        if x[2] == "gene" and gtype == "protein_coding" and chrom in CHROMS:
            tss.append((attr(a, "gene_name"), chrom, s if strand == "+" else e, strand))
        if chrom == LOCUS[0] and e > LOCUS[1] and s < LOCUS[2] and gtype == "protein_coding":
            if x[2] == "gene" or 'tag "Ensembl_canonical"' in a:
                locus.append((x[2], attr(a, "gene_name"), s, e, strand))

with gzip.open(OUT / "tss-protein-coding.csv.gz", "wt") as o:
    w = csv.writer(o)
    w.writerow(["gene", "chrom", "tss", "strand"])
    w.writerows(tss)
with open(OUT / "locus-genes.csv", "w") as o:
    w = csv.writer(o)
    w.writerow(["feature", "gene", "start", "end", "strand"])
    w.writerows(locus)

# 3. TSS profiles: mean fold change per 100 bp bin, oriented 5'->3'
nb = 2 * FLANK // BIN
with gzip.open(OUT / "tss-profile.csv.gz", "wt") as o:
    w = csv.writer(o)
    w.writerow(["gene", "mark"] + [str(-FLANK + i * BIN + BIN // 2) for i in range(nb)])
    for mark, path in BW.items():
        bw = pyBigWig.open(str(path))
        size = bw.chroms()
        for gene, chrom, pos, strand in tss:
            lo, hi = pos - FLANK, pos + FLANK
            if lo < 0 or hi > size[chrom]:
                continue
            v = np.array(bw.stats(chrom, lo, hi, nBins=nb, type="mean"), dtype=float)
            v = np.nan_to_num(v)
            if strand == "-":
                v = v[::-1]
            w.writerow([gene, mark] + [f"{z:.2f}" for z in v])
        bw.close()

# 4. One locus at 50 bp resolution
chrom, lo, hi = LOCUS
nb = (hi - lo) // 50
with gzip.open(OUT / "locus-signal.csv.gz", "wt") as o:
    w = csv.writer(o)
    w.writerow(["mark", "chrom", "start", "end", "fold_change"])
    for mark, path in BW.items():
        bw = pyBigWig.open(str(path))
        v = np.nan_to_num(np.array(bw.stats(chrom, lo, hi, nBins=nb, type="mean"), float))
        for i, z in enumerate(v):
            w.writerow([mark, chrom, lo + i * 50, lo + (i + 1) * 50, f"{z:.2f}"])
        bw.close()

for f in sorted(OUT.iterdir()):
    print(f"{f.name:28s} {f.stat().st_size / 1e6:6.2f} MB")
