"""Build the three daily data kits for the R Colab notebooks.

Run from the repository root:
    python colab/build_data_kits.py

Writes colab/dist/day1-data.zip, day2-data.zip and day3-data.zip. Each kit
mirrors the book's folder layout (data/, scripts/shared/, theme/, assets/fonts/)
so the book's R code runs unchanged once the zip is unpacked in /content.

Only real, published data goes in. The book's simulated teaching files
(drought-teaching.csv, expression-matrix.csv, admixture-simulated/) are
never copied. The Stiller et al. 2024 bird tree is not rehosted, because its
archive states no licence: the Day-3 notebook downloads it from the authors'
repository instead.
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "book"
OUT = ROOT / "colab" / "dist"
SOURCES = ROOT / "colab" / "sources"

# Files every kit needs: the book theme, its layout helpers and its fonts.
SHARED = [
    "scripts/shared/theme.R",
    "scripts/shared/complex-layout.R",
    "scripts/shared/heatmap-layout.R",
    "theme/book.json",
    "assets/fonts",
]

# Per day: book paths (files or folders) to copy. PROVENANCE files are
# added automatically for every dataset folder touched.
KITS = {
    "day1": [
        "data/airway-GSE52778/derived",
        "data/airway-GSE52778/source/samples.csv",
        "data/airway-GSE52778/source/counts.csv.gz",
        "data/pbmc3k/derived",
        "data/tcga-luad-oncoprint/derived",
        "data/peaks-encode-gm12878",            # beyond the book (colab/data)
    ],
    "day2": [
        "data/ancestry-1000genomes/derived",
        "data/gut-silverman2018/derived",
        "data/barcodes-jasinska2020/source",
        "data/fission-timecourse/derived",
        "data/woodmouse-cytb",
        "data/gwas-bmi-locke2015/derived",
        "data/chloroplast-genomes",
        "data/coverage-sbw25",                  # beyond the book (colab/data)
    ],
    "day3": [
        "data/woodmouse-cytb",
        "data/tree-of-life",
        "data/chloroplast-genomes",
        "data/airway-GSE52778/derived/sets",
        "data/ideogram-hg38",                   # beyond the book (colab/data)
        "data/gwas-bmi-locke2015/derived/lead-snps.csv",
        "data/peaks-encode-gm12878/derived/tss-protein-coding.csv.gz",
        "data/pangenome-graphs-human",          # beyond the book (colab/data)
        "data/pangenome-pseudomonas",           # beyond the book (colab/data)
    ],
}

COLAB_DATA = ROOT / "colab"


def locate(p: str) -> tuple[Path, Path]:
    """A kit path lives in book/ or, for the new datasets, in colab/."""
    for base in (BOOK, COLAB_DATA):
        if (base / p).exists():
            return base, base / p
    raise SystemExit(f"missing in book/ and colab/: {p}")


SIMULATED = ("drought-teaching", "expression-matrix", "expression-meta",
             "admixture-simulated", "plant-growth")


def provenance_files(paths: list[str]) -> set[str]:
    """Every PROVENANCE*.txt in each dataset folder the kit draws from."""
    found = set()
    for p in paths:
        parts = Path(p).parts
        if len(parts) >= 2 and parts[0] == "data":
            base, ds = locate("/".join(parts[:2]))
            for f in ds.glob("*PROVENANCE*.txt"):
                found.add(str(f.relative_to(base)))
    return found


def build(day: str, paths: list[str]) -> Path:
    files = set(SHARED) | set(paths) | provenance_files(paths)
    for p in files:
        if any(s in p for s in SIMULATED):
            raise SystemExit(f"refusing simulated data in {day}: {p}")
    OUT.mkdir(parents=True, exist_ok=True)
    zpath = OUT / f"{day}-data.zip"
    written: set[Path] = set()
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):
            base, src = locate(p)
            items = [src] if src.is_file() else sorted(
                f for f in src.rglob("*") if f.is_file())
            for f in items:
                if (f.name.startswith(".") or "__pycache__" in f.parts
                        or f in written):
                    continue
                written.add(f)
                z.write(f, f.relative_to(base))
        sheet = SOURCES / f"{day}-DATA-SOURCES.md"
        z.write(sheet, "DATA-SOURCES.md")
    return zpath


if __name__ == "__main__":
    for day, paths in KITS.items():
        z = build(day, paths)
        with zipfile.ZipFile(z) as zz:
            n = len(zz.namelist())
        print(f"{z.relative_to(ROOT)}  {z.stat().st_size / 1e6:.1f} MB  {n} files")
