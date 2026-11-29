# Day 2 · Where the data comes from

**Every plot today uses real, measured, published data.** Nothing here is
simulated. Each dataset folder also contains a `PROVENANCE.txt` with the
exact versions, checksums and processing steps.

| Plot | Dataset | What was measured |
|---|---|---|
| Stacked bars (ancestry) | 1000 Genomes Phase 3 | Genotypes of 2,504 people from 26 populations |
| Stacked bars (communities) | Artificial human guts | 16S sequencing of four gut bioreactors, sampled daily then hourly |
| Time series | Fission yeast stress | RNA-seq of two strains over 180 minutes of osmotic stress |
| Time series (lineages) | Barcoded *E. coli* | ~200,000 barcoded lineages followed over serial transfers |
| Multiple alignment | Wood mouse cytochrome *b* | 15 aligned mitochondrial DNA sequences |
| Manhattan / Q-Q | Body-mass-index GWAS | 2.5 million SNPs tested in up to 339,224 people |
| Genome stats, gene maps | Chloroplast genomes | Reference plastid genomes of *Arabidopsis*, tobacco and rice |
| Coverage *(beyond the book)* | *Pseudomonas fluorescens* SBW25 | 1.4 million Illumina reads aligned to the bacterium's own genome |

## 1000 Genomes ancestry
- **Paper:** The 1000 Genomes Project Consortium (2015). A global reference for
  human genetic variation. *Nature* 526:68–74. <https://doi.org/10.1038/nature15393>
- **Raw data:** <https://ftp.1000genomes.ebi.ac.uk/vol1/ftp/release/20130502/> (open access)
- **What we did:** chromosomes 20–22, common SNPs, LD-pruned to 16,427 SNPs;
  ancestry proportions with sNMF (R package LEA; Frichot E et al. 2014,
  *Genetics* 196:973). The components are statistical clusters, not "races".

## Artificial human guts
- **Paper:** Silverman JD, Durand HK, Bloom RJ, Mukherjee S, David LA (2018).
  Dynamic linear models guide design and analysis of microbiota studies within
  artificial human guts. *Microbiome* 6:202. <https://doi.org/10.1186/s40168-018-0584-3>
- **Distributed as:** `SilvermanAGutData` in the Bioconductor package miaTime (Artistic-2.0)

## Fission yeast stress time course (GEO GSE56761)
- **Paper:** Leong HS, Dawson K, Wirth C, et al. (2014). A global non-coding RNA
  system modulates fission yeast protein levels in response to stress.
  *Nature Communications* 5:3947. <https://doi.org/10.1038/ncomms4947>
- **Distributed as:** Bioconductor package `fission`, <https://doi.org/10.18129/B9.bioc.fission>
- **What we did:** DESeq2 likelihood-ratio test for genes whose response over time differs between strains.

## Barcoded *E. coli* lineages
- **Paper:** Jasinska W, Manhart M, Lerner J, et al. (2020). Chromosomal barcoding
  of *E. coli* populations reveals lineage diversity dynamics at high resolution.
  *Nature Ecology & Evolution* 4:437–452. <https://doi.org/10.1038/s41559-020-1103-z>
- **Raw reads:** NCBI SRA, BioProject PRJNA592529
- **What we did:** barcode counts rebuilt from the raw reads with barbac
  (<https://github.com/loukesio/barbac>), so they won't match the paper's numbers exactly.

## Wood mouse cytochrome *b*
- **Paper:** Michaux JR, Magnanou E, Paradis E, Nieberding C, Libois R (2003).
  Mitochondrial phylogeography of the woodmouse (*Apodemus sylvaticus*) in the
  Western Palearctic region. *Molecular Ecology* 12:685–697.
  <https://doi.org/10.1046/j.1365-294X.2003.01752.x>
- **Sequences:** GenBank AJ511877–AJ511987; distributed as `woodmouse` in the R package ape

## Body-mass-index GWAS (GIANT consortium)
- **Paper:** Locke AE, Kahali B, Berndt SI, et al. (2015). Genetic studies of body
  mass index yield new insights for obesity biology. *Nature* 518:197–206.
  <https://doi.org/10.1038/nature14177>
- **Summary statistics:** GWAS Catalog GCST002783,
  <https://www.ebi.ac.uk/gwas/studies/GCST002783>
- **What we did:** to keep the download small, all SNPs with p < 0.01 are kept
  plus a random 5% of the rest (this only thins the dense bottom of the plot).
  Gene names: GENCODE release 50 (<https://www.gencodegenes.org>). The nearest
  gene is a position, not proof of the causal gene.

## Chloroplast genomes (NCBI RefSeq)
- *Arabidopsis thaliana* NC_000932.1 (Sato S et al. 1999, *DNA Research* 6:283)
- *Nicotiana tabacum* NC_001879.2 (Shinozaki K et al. 1986, *EMBO J* 5:2043)
- *Oryza sativa* NC_001320.1 (Hiratsuka J et al. 1989, *Mol Gen Genet* 217:185)
- <https://www.ncbi.nlm.nih.gov/nuccore/NC_000932.1> (and likewise for the others)

## *Pseudomonas fluorescens* SBW25 read coverage *(beyond the book)*
- **Reads:** NCBI SRA run SRR5053834 (BioProject PRJNA354680), Illumina NextSeq 500,
  <https://www.ebi.ac.uk/ena/browser/view/SRR5053834>
- **Reference genome:** RefSeq GCF_000009225.2; Silby MW, Cerdeño-Tárraga AM,
  Vernikos GS, et al. (2009). Genomic and genetic analyses of diversity and plant
  interactions of *Pseudomonas fluorescens*. *Genome Biology* 10:R51.
  <https://doi.org/10.1186/gb-2009-10-5-r51>
- **What we did:** aligned the reads with bowtie2 and counted depth with samtools,
  for all reads and for uniquely placed reads (mapping quality ≥ 20); averaged in
  1-kb windows, plus every base of the first rRNA operon. 98.3% of reads aligned.
