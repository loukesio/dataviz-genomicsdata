# Day 1 · Where the data comes from

**Every plot today uses real, measured, published data.** Nothing here is
simulated. Each dataset folder also contains a `PROVENANCE.txt` with the
exact versions, checksums and processing steps.

| Plot | Dataset | What was measured |
|---|---|---|
| Volcano, PCA, heatmaps, pathway plots | Airway smooth muscle RNA-seq | Four human donors' airway smooth-muscle cells, untreated vs. dexamethasone (1 µM, 18 h): 8 RNA-seq samples |
| PCA / t-SNE / UMAP of cells | PBMC 3k single-cell RNA-seq | 2,700 blood immune cells from one healthy donor (10x Genomics) |
| OncoPrint, ggcalor, waffle | TCGA lung adenocarcinoma | Mutations, amplifications and deletions in 26 Ras/Raf/MEK signalling genes across 172 tumours |
| Peaks *(beyond the book)* | ENCODE GM12878 ChIP-seq | Where the protein CTCF and the promoter mark H3K4me3 sit in the genome of a human B-cell line |

## Airway RNA-seq (GEO GSE52778)
- **Paper:** Himes BE, Jiang X, Wagner P, et al. (2014). RNA-Seq transcriptome
  profiling identifies *CRISPLD2* as a glucocorticoid responsive gene that
  modulates cytokine function in airway smooth muscle cells. *PLOS ONE* 9(6):e99625.
  <https://doi.org/10.1371/journal.pone.0099625>
- **Raw data:** <https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE52778>
- **Distributed as:** Bioconductor package `airway` 1.28.0 (LGPL),
  <https://doi.org/10.18129/B9.bioc.airway>
- **What we did:** DESeq2 differential expression (treatment, paired by donor),
  a variance-stabilising transform for heatmaps and PCA, and enrichment tests
  with clusterProfiler / Reactome. This is a re-analysis, so the numbers differ
  slightly from the paper's Cufflinks results.

## PBMC 3k single-cell RNA-seq
- **Source:** 10x Genomics, "3k PBMCs from a Healthy Donor" (Chromium v1),
  <https://www.10xgenomics.com/datasets>, licence CC BY 4.0
- **Processing:** the scanpy clustering tutorial (Wolf FA, Angerer P, Theis FJ
  2018, *Genome Biology* 19:15, <https://doi.org/10.1186/s13059-017-1382-0>):
  quality filtering, normalisation, PCA, t-SNE, UMAP. The cell-type names come
  from marker genes, not from sorting the cells.

## TCGA lung adenocarcinoma alterations
- **Source:** The Cancer Genome Atlas, Lung Adenocarcinoma (TCGA, Provisional),
  exported from cBioPortal (<https://www.cbioportal.org>). We use the copy
  shipped with the ComplexHeatmap package (Gu Z, Eils R, Schlesner M 2016,
  *Bioinformatics* 32:2847, <https://doi.org/10.1093/bioinformatics/btw313>).
- **Note:** a historical snapshot of one 26-gene pathway, not the full current
  TCGA cohort. A blank cell means "no recorded event", not "proven normal".

## ENCODE ChIP-seq in GM12878 *(beyond the book)*
- **Source:** The ENCODE Project Consortium (2020). Expanded encyclopaedias of
  DNA elements in the human and mouse genomes. *Nature* 583:699–710.
  <https://doi.org/10.1038/s41586-020-2493-4>
- **Experiments:** CTCF [ENCSR000AKB](https://www.encodeproject.org/experiments/ENCSR000AKB/)
  and H3K4me3 [ENCSR000AKA](https://www.encodeproject.org/experiments/ENCSR000AKA/)
  (Bernstein lab), GRCh38. Files ENCFF797SDL, ENCFF228GWY (peaks) and
  ENCFF734CUT, ENCFF927KAJ (fold-change signal). ENCODE data are free to use.
- **Genes:** GENCODE release 50 (<https://www.gencodegenes.org>).
- **What we did:** kept the peak calls unchanged; averaged the signal in 100-bp
  bins around every protein-coding gene start, and in 50-bp bins over one
  200-kb region around *CD19*. Full details in `PROVENANCE.txt`.
