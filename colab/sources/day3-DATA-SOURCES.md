# Day 3 · Where the data comes from

**Every plot today uses real, measured, published data.** Nothing here is
simulated. Each dataset folder also contains a `PROVENANCE.txt` with the
exact versions, checksums and processing steps.

| Plot | Dataset | What was measured |
|---|---|---|
| Phylogenetic tree (sequences) | Wood mouse cytochrome *b* | 15 mitochondrial DNA sequences → neighbour-joining tree |
| Tree with silhouettes | Open Tree of Life | Relationships of 12 model organisms |
| Large dated tree | Bird family-level genomes | Time tree of 363 bird species from genome data |
| Circos, synteny, ideograms | Chloroplast genomes | Reference plastid genomes of *Arabidopsis*, tobacco and rice |
| Venn / UpSet | Airway RNA-seq | Genes up-regulated by dexamethasone in each of four human donors |
| Human ideograms *(beyond the book)* | UCSC hg38 bands + BMI GWAS + GENCODE | Chromosome banding, 88 BMI-associated loci, positions of 20,000 genes |
| Pangenome graph *(beyond the book)* | Human Pangenome Reference Consortium | 90 assembled haplotypes of the *C4* region on chromosome 6 |
| Pangenome genes *(beyond the book)* | 27 *Pseudomonas* genomes | Complete reference genomes of 27 species of the *P. fluorescens* group |

## Wood mouse cytochrome *b*
- **Paper:** Michaux JR, Magnanou E, Paradis E, Nieberding C, Libois R (2003).
  *Molecular Ecology* 12:685–697. <https://doi.org/10.1046/j.1365-294X.2003.01752.x>
- **Sequences:** GenBank AJ511877–AJ511987; distributed as `woodmouse` in the R package ape

## Open Tree of Life + PhyloPic
- **Tree:** Open Tree of Life synthetic tree, <https://tree.opentreeoflife.org>
  (Hinchliff CE et al. 2015, *PNAS* 112:12764, <https://doi.org/10.1073/pnas.1423041112>),
  retrieved with the R package rotl
- **Silhouettes:** <https://www.phylopic.org>, retrieved with rphylopic. 11 are
  CC0; the zebrafish (Ian Quigley) is CC BY 3.0. Credits are in `silhouettes.csv`.

## Bird family-level genomes (downloaded by the notebook)
- **Paper:** Stiller J, Feng S, Chowdhury AA, et al. (2024). Complexity of avian
  evolution revealed by family-level genomes. *Nature* 629:851–860.
  <https://doi.org/10.1038/s41586-024-07323-1>
- **Data:** <https://doi.org/10.17894/ucph.85624f66-c8e5-4b89-8e8a-fe984ca89e4a>
- The authors' archive states no licence, so this course doesn't redistribute
  it. The notebook downloads the files directly from the authors' repository.

## Chloroplast genomes (NCBI RefSeq)
- *Arabidopsis thaliana* NC_000932.1 (Sato S et al. 1999, *DNA Research* 6:283)
- *Nicotiana tabacum* NC_001879.2 (Shinozaki K et al. 1986, *EMBO J* 5:2043)
- *Oryza sativa* NC_001320.1 (Hiratsuka J et al. 1989, *Mol Gen Genet* 217:185)

## Airway RNA-seq (GEO GSE52778)
- **Paper:** Himes BE et al. (2014). *PLOS ONE* 9(6):e99625.
  <https://doi.org/10.1371/journal.pone.0099625>
- **What we did:** per-donor lists of up-regulated genes from the DESeq2
  re-analysis used on Day 1.

## Human ideograms *(beyond the book)*
- **Bands and chromosome sizes:** UCSC Genome Browser, hg38 `cytoBand` and
  `chrom.sizes` (<https://hgdownload.soe.ucsc.edu/goldenPath/hg38/>); Kent WJ et al.
  (2002). The human genome browser at UCSC. *Genome Research* 12:996–1006.
- **Lead SNPs:** the BMI GWAS of Day 2 (Locke AE et al. 2015, *Nature* 518:197–206,
  <https://doi.org/10.1038/nature14177>).
- **Genes:** GENCODE release 50, protein-coding gene starts (<https://www.gencodegenes.org>).

## Human pangenome graph of *C4* *(beyond the book)*
- **Assemblies:** Liao WW, Asri M, Ebler J, et al. (2023). A draft human pangenome
  reference. *Nature* 617:312–324. <https://doi.org/10.1038/s41586-023-05896-x>
- **Graphs:** from the test data of odgi (Guarracino A et al. 2022, *Bioinformatics*
  38:3319–3326, <https://doi.org/10.1093/bioinformatics/btac308>), built with pggb
  (Garrison E et al. 2024, *Nature Methods* 21:2008–2012). Also included: HLA-DRB1
  (12 haplotypes) and LPA (13 haplotypes) graphs.
- **What we did:** computed a 2-D layout of the *C4* graph with odgi 0.9.4.
