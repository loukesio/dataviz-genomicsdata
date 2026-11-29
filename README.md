# 🧬 Genomics Data Visualisation with R — 2026

A hands-on, three-day course on drawing clear, honest, publication-quality
figures of genomic and biological data in **R**, with ggplot2 and Bioconductor.
Every plot uses **real, published data**, and every dataset comes with its
source and citation.

| | |
|---|---|
| **Dates** | Monday 14 – Wednesday 16 December 2026 |
| **Time** | 13:00–18:00, Berlin time |
| **Where you work** | Google Colab, in your browser. Nothing to install on your computer |
| **You need** | A Google account and a laptop with a recent browser |
| **Course book** | *Biological Data, Visualised*. The notebooks follow its chapters |

---

## 🎯 Who this is for

Biologists and bioinformaticians who already use R a little and want figures
that are easy to read, look good, and hold up in review. You don't need any
ggplot2 experience: every plot is built step by step.

By the end of the course you will be able to:

- pick the right chart for a genomic question: volcano, Manhattan, heatmap, tree, circos, UpSet, ideogram, and more;
- build it layer by layer in ggplot2 and the Bioconductor plotting packages;
- make the main finding stand out, with highlight-and-mute colour, direct labels and titles that state the result;
- spot figures that hide or distort their data;
- reproduce every figure from the raw data, knowing where that data came from.

---

## 🚀 Open the notebooks

| Day | Theme | Notebook |
|-----|-------|----------|
| 1 | Expression: volcanoes, dimensions, peaks, pathways, heatmaps | [![Open Day 1 in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/loukesio/dataviz-genomicsdata/blob/R_2026/colab/day1.ipynb) |
| 2 | Bars, time, alignments, associations and genomes | [![Open Day 2 in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/loukesio/dataviz-genomicsdata/blob/R_2026/colab/day2.ipynb) |
| 3 | Trees, circles, sets, synteny, ideograms and pangenomes | [![Open Day 3 in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/loukesio/dataviz-genomicsdata/blob/R_2026/colab/day3.ipynb) |

### How to start each day

1. Open the day's notebook with its badge above and sign in with your Google account.
2. Check that the runtime is **R**: *Runtime → Change runtime type → R*.
3. Choose *File → Save a copy in Drive*, so your changes are kept.
4. Run the first cell, **Install packages**. It takes about **5 minutes** and is needed once per day, so start it a few minutes before the session begins.
5. Run the second cell, **Get the data**. It downloads the day's data kit and shows where every dataset comes from.
6. Work through the notebook from top to bottom. Each plot is built in small steps, with the explanation between them.

> **Tip:** Colab forgets everything once a runtime has been idle for a while.
> If a cell suddenly fails with "object not found", run the two setup cells again.

---

## 🗓 What we cover

### Day 1: Expression
- **Volcano plots**: differential expression after dexamethasone, with ggplot2 and ggvolc
- **Dimension reduction**: PCA of samples; PCA, t-SNE and UMAP of single cells
- **Peaks** *(beyond the book)*: ChIP-seq signal around a gene, plus profiles and heatmaps around transcription start sites
- **Pathway and annotation plots**: enrichment dot plots, networks, term maps, KEGG pathways
- **Heatmaps, waffle plots and OncoPrints**: ComplexHeatmap, ggcalor

### Day 2: Bars, time and genomes
- **Stacked bar plots**: human ancestry proportions, gut microbial communities
- **Time series**: gene expression over a stress time course, barcoded lineages
- **Multiple alignments**: ggmsa, sequence logos
- **Manhattan and Q-Q plots**: a genome-wide association study of body-mass index
- **Genome statistics**: GC content and gene maps, plus read coverage *(beyond the book)*

### Day 3: Comparative genomics
- **Phylogenetic trees**: ggtree, dated trees, silhouettes
- **Circos plots**: circlize and ggsynteny on chloroplast genomes
- **Venn diagrams and UpSet plots**
- **Synteny plots**
- **Ideograms** *(partly beyond the book)*: karyoploteR, human chromosomes with GWAS hits
- **Pangenomes** *(beyond the book)*: a human pangenome graph, and core, shell and cloud genes in 27 *Pseudomonas* species

Sections marked "beyond the book" were written for this course and are not
yet chapters of the course book.

### 🛠 Still to come

More material will be added to this branch before and after the course. For example:

- **Writing a skills file**: how to write down your figure style (theme, colours,
  title and label rules) as a `SKILL.md` that an AI coding assistant follows, so
  every figure it helps you make matches your house style. The course book's
  own figures are made this way.

---

## 🔬 All data is real

Nothing in the notebooks is simulated. Each day's data kit contains a
`DATA-SOURCES.md` (papers, accessions, licences) and a `PROVENANCE.txt` for each
dataset (versions, checksums, processing steps).

| Day | Datasets |
|-----|----------|
| 1 | Airway smooth-muscle RNA-seq (GEO GSE52778) · PBMC 3k single cells (10x Genomics) · TCGA lung adenocarcinoma alterations · ENCODE GM12878 ChIP-seq |
| 2 | 1000 Genomes Phase 3 · artificial human gut bioreactors · fission yeast stress time course · barcoded *E. coli* lineages · wood mouse cytochrome *b* · BMI GWAS (Locke et al. 2015) · chloroplast genomes · *P. fluorescens* SBW25 reads |
| 3 | Wood mouse cytochrome *b* · Open Tree of Life · bird family-level genomes (Stiller et al. 2024) · chloroplast genomes · airway gene sets · UCSC hg38 bands · Human Pangenome Reference Consortium · 27 *Pseudomonas* genomes |

Full citation lists: [Day 1](colab/sources/day1-DATA-SOURCES.md) ·
[Day 2](colab/sources/day2-DATA-SOURCES.md) · [Day 3](colab/sources/day3-DATA-SOURCES.md).
The data kits themselves are attached to the
[`r-course-2026` release](https://github.com/loukesio/dataviz-genomicsdata/releases/tag/r-course-2026)
(about 42, 13 and 2 MB). The notebooks download them for you.

---

## 📦 Main packages

| Day | Packages |
|-----|----------|
| All | ggplot2, patchwork, ggtext, ggrepel, ComplexHeatmap |
| 1 | DESeq2, ggvolc, clusterProfiler, enrichplot, ReactomePA, rrvgo, ggkegg, ggcalor, GenomicRanges |
| 2 | ggmsa, Biostrings, gwasplot, gggenes, vegan, barbac |
| 3 | ggtree, ggtreeExtra, treeio, ape, phangorn, rphylopic, circlize, ggsynteny, gggenomes, ComplexUpset, ggVennDiagram, karyoploteR |

ggvolc, ggcalor, gwasplot, ggsynteny and barbac are developed by the instructor
and install from GitHub. The first cell of each notebook installs everything.

---

## 🗂 What is in this branch

```
colab/
├── day1.ipynb  day2.ipynb  day3.ipynb   # the course notebooks (generated; do not edit by hand)
├── build_notebooks.py                   # builds the notebooks from the course book's chapters
├── build_data_kits.py                   # builds the per-day data zips for the release
├── recipes/                             # "beyond the book" sections: R scripts + text
├── prepare/                             # how the new datasets were prepared
├── sources/                             # DATA-SOURCES.md for each day
└── data/*/PROVENANCE.txt                # provenance of the new datasets (the data is in the release)
```

The notebooks reuse the code and explanations of the course book step by step.
Where Colab needs something different from the book, such as a newer package
version or a graphics device, the change is made in one labelled table in
`build_notebooks.py` and marked "Colab:".

---

## 🔗 Other editions

| Branch | Language | Year |
|--------|----------|------|
| `R_2024` | R / ggplot2 | 2024 |
| `R_2025` | R / ggplot2 | 2025 |
| `Python_2026` | Python / matplotlib | 2026 |
| `R_2026` | R / ggplot2 + Bioconductor, on Colab | **2026 ← you are here** |

---

## 👨‍🏫 Instructor

**Dr. Loukas Theodosiou**
Senior Data Scientist · Population Genomics & AI/ML
[GitHub](https://github.com/loukesio)

---

**Licence:** teaching materials are provided for educational purposes. Each
dataset keeps its own licence; see the `DATA-SOURCES.md` files.
