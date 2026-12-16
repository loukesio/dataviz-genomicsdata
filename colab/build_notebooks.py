"""Build the three R Colab notebooks for the 2026 course from the book.

Run from the repository root:
    python colab/build_notebooks.py

Code cells are the book's own scripts (book/scripts/<chapter>/*.R), one cell per
"# %% step", unchanged. Text cells are the book's own explanations, taken from
the R section of each chapter (.qmd) in the order the book shows them.
"Beyond the book" topics come from colab/recipes/ in the same two formats.

Nothing in book/ is modified.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "book"
COLAB = ROOT / "colab"
REPO = "loukesio/dataviz-genomicsdata"
BRANCH = "R_2026"
RELEASE = "r-course-2026"

# Each topic: (title, [(chapter .qmd, [scripts to keep, in book order])]).
# A chapter path under colab/recipes/ marks a "Beyond the book" topic.
DAYS = {
    "day1": {
        "title": "Day 1 · Expression: volcanoes, dimensions, peaks, pathways, heatmaps",
        "topics": [
            ("Volcano plots", [("book/airway-volcano.qmd", ["airway/volcano", "airway/ggvolc"])]),
            ("Dimension reduction: PCA, t-SNE, UMAP",
             [("book/dimensionality.qmd", ["dimensionality/samples", "dimensionality/cells"])]),
            ("Peak visualisation", [("colab/recipes/peaks.qmd", None)]),
            ("Pathway and annotation plots", [("book/enrichment.qmd", None)]),
            ("Heatmaps, waffle plots and OncoPrints (waterfall plots)",
             [("book/heatmaps.qmd", None)]),
        ],
    },
    "day2": {
        "title": "Day 2 · Bars, time, alignments, associations and genomes",
        "topics": [
            ("Stacked bar plots",
             [("book/ancestry.qmd", None),
              ("book/communities.qmd", ["communities/composition"])]),
            ("Time series plots",
             [("book/time-courses.qmd", None),
              ("book/communities.qmd", ["communities/lineages", "communities/diversity",
                                         "communities/ordination"])]),
            ("Multiple alignments", [("book/alignments.qmd", None)]),
            ("Manhattan plots", [("book/association.qmd", None)]),
            ("Genome statistics: GC content, gene maps and coverage",
             [("book/genome-tracks.qmd", ["genome-tracks/genome", "genome-tracks/neighbourhood"]),
              ("colab/recipes/coverage.qmd", None)]),
        ],
    },
    "day3": {
        "title": "Day 3 · Trees, circles, sets, synteny, ideograms and pangenomes",
        "topics": [
            ("Phylogenetic trees", [("book/phylogenetics.qmd", None)]),
            ("Circos plots", [("book/circular-genomes.qmd", None)]),
            ("Venn diagrams and UpSet plots", [("book/sets.qmd", None)]),
            ("Synteny plots", [("book/synteny.qmd", None)]),
            ("Ideograms",
             [("book/genome-tracks.qmd", ["genome-tracks/karyoplot"]),
              ("colab/recipes/ideogram.qmd", None)]),
            ("Pangenome graphs", [("colab/recipes/pangenome.qmd", None)]),
        ],
    },
}

# Packages from GitHub (owner/repo); everything else installs with BiocManager.
GITHUB = {"ggcalor": "loukesio/ggcalor", "ggvolc": "loukesio/ggvolc",
          "gwasplot": "loukesio/gwasplot", "ggsynteny": "loukesio/ggsynteny",
          "barbac": "loukesio/barbac"}
# Bioconductor packages a GitHub package needs: install_github() does not fetch
# them, so the GitHub install fails unless they are installed first.
GITHUB_BIOC_DEPS = {"barbac": ["GenomicAlignments", "Rsamtools"]}
PREINSTALLED = {"ggplot2", "dplyr", "ragg", "scales", "systemfonts", "jsonlite",
                "grid", "stats", "utils", "tools", "methods", "graphics",
                "grDevices", "parallel", "tcltk", "splines", "stats4"}
# Packages pinned to the version the book was built and checked with, because
# the newer version on Colab breaks a book recipe. Pure-R source tarballs.
PIN = {"ComplexHeatmap": ("2.24.1",
       "https://bioconductor.org/packages/3.21/bioc/src/contrib/ComplexHeatmap_2.24.1.tar.gz")}
# Read-aloud intro before each topic: what the plot is, where it is used, what our data shows.
TOPIC_INTRO = {
    "Volcano plots":
        "A volcano plot puts every gene on one chart: how much its expression changed (log2 fold change, x) "
        "against how sure we are of that change (-log10 adjusted p-value, y). The largest, most certain changes "
        "sit in the two top corners. It is the standard first figure of almost every RNA-seq or proteomics "
        "comparison. Here: airway smooth-muscle cells from four human donors, untreated vs. treated with the "
        "asthma drug dexamethasone, and the plot shows which genes the drug turns up and which it turns down.",
    "Dimension reduction: PCA, t-SNE, UMAP":
        "PCA, t-SNE and UMAP squeeze thousands of genes into two axes, so that samples or cells with similar "
        "expression land close together. PCA is the usual check of samples (does the treatment separate them, "
        "or the batch, or an outlier?); t-SNE and UMAP are the maps of single-cell studies, where each island "
        "is a cell type. Here: the 8 airway samples, and 2,700 blood immune cells from one healthy donor "
        "(PBMC 3k), whose islands are the immune cell types.",
    "Peak visualisation":
        "Peak plots show where a protein or a histone mark sits on the genome: as signal tracks and called "
        "peaks at one locus (a genome-browser view), or averaged over all genes as profiles and heatmaps "
        "around gene starts. They are the main figures of ChIP-seq, ATAC-seq and CUT&RUN studies. Here: "
        "ENCODE ChIP-seq of CTCF and the promoter mark H3K4me3 in a human B-cell line (GM12878), first in "
        "200 kb around *CD19*, then around every protein-coding gene start.",
    "Pathway and annotation plots":
        "After a volcano plot gives hundreds of changed genes, enrichment asks which processes or pathways are "
        "over-represented among them. Dot plots, gene-term networks, maps of related terms and pathway "
        "diagrams turn those long tables into something you can read. They follow the volcano plot in nearly "
        "every omics paper. Here: the dexamethasone-responsive airway genes, tested against GO and Reactome; "
        "smooth-muscle contraction, for example, is enriched among the genes that go up.",
    "Heatmaps, waffle plots and OncoPrints (waterfall plots)":
        "A heatmap colours a table (genes x samples) so that patterns and clusters show at a glance; an "
        "OncoPrint is a heatmap of which genetic alteration each tumour carries; a waffle plot shows counts as "
        "squares. Heatmaps are used for expression across samples, OncoPrints in cancer genomics (cBioPortal "
        "draws them). Here: the most changed airway genes across the 8 samples, and mutations, amplifications "
        "and deletions in 26 Ras/Raf/MEK genes across 172 lung adenocarcinomas from TCGA.",
    "Stacked bar plots":
        "Each bar is one sample split into the shares of its parts, so every bar adds up to 100% and you "
        "compare make-up between samples. Used for ancestry (ADMIXTURE/STRUCTURE plots) and for microbiome "
        "composition (taxa per sample). Here: the ancestry shares of 2,504 people from 26 populations "
        "(1000 Genomes; the components are statistical clusters, not 'races'), and the genera in four "
        "artificial human guts, sampled daily for 19 days and then every hour.",
    "Time series plots":
        "A time series plots a measurement against time, one line per gene, strain or lineage, often as "
        "small multiples, to show how a response unfolds. Used for time-course expression, growth curves and "
        "evolution experiments. Here: fission yeast genes over 180 minutes of osmotic stress in two strains "
        "(which genes respond differently), and about 200,000 barcoded *E. coli* lineages followed for 180 "
        "generations, with and without a drug: with it, one lineage grows to 35% of the population.",
    "Multiple alignments":
        "A multiple alignment stacks sequences row by row, position by position, coloured by base, so that "
        "conserved and variable sites are visible. Used to check an alignment before building a tree, to find "
        "mutations and to design primers. Here: 15 mitochondrial cytochrome *b* sequences of wood mice from "
        "western Europe, and where along the gene they differ.",
    "Manhattan plots":
        "A Manhattan plot draws each SNP at its position on the genome, its height the strength of association "
        "(-log10 p); towers above the significance line (p = 5 x 10^-8) are loci linked to the trait. The Q-Q "
        "(quantile-quantile) plot asks whether there is more signal than chance: it sorts all p-values and plots "
        "each against the value expected if no SNP were associated. Both axes are -log10 p, so with no real "
        "association the points follow the diagonal and stay inside a grey 95% band. Points that leave the "
        "line only at the far right are a few strong loci; a curve that lifts off early, as here, is broad "
        "inflation, summed up by the genomic inflation factor lambda (1 means none). Early inflation has two "
        "possible causes, many small real effects (a polygenic trait) or confounding such as population "
        "structure, and the Q-Q plot alone cannot tell them apart. These two plots are the standard figures "
        "of every genome-wide association study (GWAS). Here: body-mass index in the GIANT consortium, 2.5 "
        "million SNPs tested in up to 339,224 people; the tallest tower is at *FTO*, and lambda is 1.11, "
        "which fits a highly polygenic trait in a very large study, though methods such as LD score "
        "regression are needed to rule out confounding.",
    "Genome statistics: GC content, gene maps and coverage":
        "These plots draw properties along a genome: GC content in windows, genes as arrows, and how many "
        "sequencing reads cover each position. Used in genome papers (bacteria, plasmids, organelles) and to "
        "check sequencing or find deletions and duplications. Here: the chloroplast genomes of *Arabidopsis*, "
        "tobacco and rice, whose GC content peaks over the inverted repeats, and Illumina reads of the "
        "bacterium *Pseudomonas fluorescens* SBW25 along its own genome.",
    "Phylogenetic trees":
        "A tree shows how sequences or species are related: branch lengths are amount of change (or time), "
        "and support values say how sure each split is. Used in evolution, taxonomy and outbreak tracing. "
        "Here: a tree of 15 wood mouse cytochrome *b* sequences with bootstrap support, the relationships of "
        "12 model organisms with their silhouettes (Open Tree of Life), and a dated tree of 363 bird species "
        "built from whole genomes.",
    "Circos plots":
        "A Circos plot wraps a genome into a circle: tracks such as genes or GC content become rings, and "
        "links across the middle join related positions. It suits circular genomes (bacteria, plasmids, "
        "chloroplasts) and genome-wide rearrangements, for example in cancer. Here: the circular chloroplast "
        "genomes of *Arabidopsis*, tobacco and rice, with their genes and GC content.",
    "Venn diagrams and UpSet plots":
        "Both show how lists overlap: which items are in one list only, in two, or in all. Venn diagrams stay "
        "readable up to three or four lists; UpSet plots scale to many, with one bar per combination. Used to "
        "compare gene lists, variant calls or conditions. Here: the genes that dexamethasone turns up in each "
        "of the four airway donors, and how many respond in all four donors rather than in one.",
    "Synteny plots":
        "A synteny plot lines up two or more genomes and connects matching genes or blocks, so you see what "
        "kept its order, what is inverted and what moved. Used in comparative genomics, to check assemblies "
        "and to study how gene order evolves. Here: the chloroplast genomes of *Arabidopsis*, tobacco and "
        "rice, compared gene by gene.",
    "Ideograms":
        "An ideogram draws chromosomes as bars, often with their staining bands, so that results such as "
        "GWAS hits, genes or peaks can be placed on the whole genome at once. Used for karyotypes, in "
        "cytogenetics and to summarise genome-wide results. Here: genome tracks for the three chloroplast "
        "genomes, and the human chromosomes (hg38) with the 88 body-mass-index loci from Day 2's GWAS and "
        "20,000 gene starts.",
    "Pangenome graphs":
        "A pangenome graph stores many genomes of a species together: shared sequence is one path, and "
        "differences between genomes form bubbles beside it. Used where one reference genome hides variation: "
        "the human pangenome, bacteria, crops. Here: 90 human haplotypes of the *C4* region on chromosome 6, "
        "where the number of gene copies differs between people, and the genes shared or missing across 27 "
        "*Pseudomonas* species.",
}
# Read-aloud intro before each plot: what it is, where it is used, what our data shows.
PLOT_INTRO = {
    # Day 1
    "The grammar in five words":
        "A box plot shows how a measurement is spread in each group: the box is the middle half of the values, "
        "the line the median, the dots the far values; adding every point shows how many cells each box rests "
        "on. It is used everywhere to compare groups. Here: expression of the gene LYZ in 2,700 blood immune "
        "cells (PBMC 3k), by cell type; LYZ is high in monocytes.",
    "Load the data":
        "First we build the volcano plot by hand in ggplot2, so every choice is visible: the cut-offs, the "
        "colours for up and down, and which genes get a name. Each point is one gene from the airway "
        "experiment: x is its log2 fold change after dexamethasone, y its -log10 adjusted p-value.",
    "Volcano plots":
        "The same volcano with ggvolc, a package that draws it in one call and adds what papers need on top: "
        "labels for the top genes, counts of up and down genes, colour-blind-safe palettes, whole gene sets "
        "highlighted, and several result tables side by side. Here: the airway results again, with two "
        "Reactome pathways highlighted (smooth muscle contraction goes up, cytosolic tRNA aminoacylation goes "
        "down), and DESeq2's estimates next to shrunken ones that pull uncertain fold changes towards zero.",
    "Samples":
        "PCA of samples: each dot is one RNA-seq sample, placed along the two directions (principal "
        "components) in which the samples differ most. It is the routine quality check of bulk RNA-seq: do "
        "replicates group, does the treatment separate the samples, is there a batch or an outlier? Here: the "
        "8 airway cultures. PC1 separates untreated from dexamethasone-treated cultures; PC2 separates the "
        "donors, D3 most of all.",
    "Cells":
        "Each dot is one cell. PCA, t-SNE and UMAP all put cells with similar expression close together, but "
        "they keep different things: PCA keeps large distances, t-SNE and UMAP keep neighbourhoods, so the "
        "sizes of clusters and the gaps between them should not be over-read. These maps are the first figure "
        "of almost every single-cell RNA-seq study. Here: the same 2,700 blood immune cells (PBMC 3k) in all "
        "three maps, coloured by cell type.",
    "A genome-browser view of one locus":
        "A genome-browser view stacks tracks along one stretch of a chromosome: the signal (how many reads), "
        "the called peaks, and the genes underneath, like IGV or the UCSC browser but drawn in R. It is used "
        "to show the evidence at one gene or region. Here: 200 kb around *CD19* in the B-cell line GM12878; "
        "almost every H3K4me3 peak sits on the start of a gene, while CTCF gives a few narrow, tall spikes, "
        "mostly between genes.",
    "Every gene at once: profiles, heatmaps and distances":
        "One locus is an anecdote. To see the genome-wide pattern, line up every gene at its start and average "
        "the signal (a profile), show every gene as one row (a heatmap), and measure how far each peak lies "
        "from the nearest gene start. These are standard figures of ChIP-seq and ATAC-seq papers (deepTools "
        "draws them). Here: CTCF and H3K4me3 in GM12878 around every protein-coding gene start.",
    "A first look across databases":
        "g:Profiler tests one gene list against many databases at once (GO, KEGG, Reactome, transcription-"
        "factor motifs and more); its overview plot shows every tested term as a dot, grouped by database, "
        "higher for smaller p-values. It is a quick first look before choosing what to show in detail. Here: "
        "the airway genes that dexamethasone changes.",
    "Fold-enrichment dot plot":
        "A dot plot of the top enriched terms: position shows the fold enrichment (how many more of the term's "
        "genes are on the list than expected), dot size the number of genes, colour the adjusted p-value. It "
        "is the most common enrichment figure in papers. Here: the GO terms enriched among the airway genes "
        "that dexamethasone changes.",
    "The genes behind a term":
        "An enriched term does not say whether the whole process moved or only a few of its genes. Gene strips "
        "show every gene of a term as a mark on the fold-change axis, so you see how many went up, how many "
        "down and how many did not move. Here: the genes of the top airway terms, placed by their change "
        "after dexamethasone.",
    "Gene set enrichment analysis":
        "GSEA needs no cut-off: it ranks all genes by their change and asks whether the genes of a set crowd "
        "at the top or the bottom of the ranking. The running-score plot shows the walk down the ranking and "
        "where the set's genes fall. It is used when the changes are small but coordinated. Here: all airway "
        "genes ranked by their response to dexamethasone, with Reactome pathways such as smooth muscle "
        "contraction (up) and cytosolic tRNA aminoacylation (down).",
    "Gene–term network":
        "A gene-term network (cnetplot) draws each term as a hub joined to its genes, the genes coloured by "
        "fold change, so you see which genes put each term on the list and which genes the terms share. Here: "
        "the top airway terms and their dexamethasone-changed genes.",
    "Map of related terms":
        "Enrichment lists are full of near-duplicate terms. The term map (emapplot) joins terms that share "
        "genes, and the tree (treeplot) clusters them, so a group of related terms reads as one finding. "
        "Here: the enriched airway GO terms, grouped into a few clusters.",
    "GO themes":
        "rrvgo groups GO terms by meaning, using the structure of GO itself, and a treemap draws each group as "
        "a rectangle sized by its significance, so a long list becomes a few themes. It is used to summarise "
        "GO results in a paper. Here: the 80 enriched airway GO terms.",
    "A pathway, gene by gene":
        "A pathway view draws the genes of one pathway as a network, each gene coloured by its fold change, "
        "to show where in the pathway the change happens. Pathway figures (Reactome, KEGG) are common in "
        "papers. Here: one Reactome pathway with the airway genes coloured by their response to "
        "dexamethasone.",
    "Basic and clustered heatmaps":
        "A heatmap shows a genes x samples table as colours; clustering reorders rows and columns so that "
        "similar ones sit together, with trees on the side. It is the everyday figure for expression across "
        "samples. Here: the 20 most variable airway genes across the 8 cultures, scaled per gene, with "
        "treatment and donor labels: do these genes share patterns?",
    "Complex annotated heatmaps":
        "ComplexHeatmap lines up extra information around the heatmap: sample annotations (treatment, donor, "
        "read depth), splits and gene trees. It is used when expression must be read against what we know "
        "about the samples. Here: ten glucocorticoid-response genes such as *FKBP5*, *TSC22D3* and *KLF15* "
        "switch with treatment, and five Y-chromosome genes are on only in donor D2.",
    "Heatmaps as a grammar of cells · ggcalor":
        "ggcalor (our own package) draws heatmaps as ordinary ggplots: clustering, splits and annotation "
        "tracks are added with `+`, so ggplot2 scales, themes and `labs()` work, and cells have a fixed size "
        "in millimetres. It also draws OncoPrints and waffles on the same grid. Here: this topic's figures, "
        "redrawn with ggcalor.",
    "Genetic alterations · OncoPrint":
        "An OncoPrint is a grid of genes x tumours in which each cell shows which alteration a tumour carries "
        "in that gene (mutation, amplification, deletion), with bars counting them per gene and per tumour. "
        "It is the standard summary figure of cancer genomics; cBioPortal draws them. Here: 26 Ras/Raf/MEK "
        "signalling genes in 172 lung adenocarcinomas from TCGA. A blank cell means no recorded event, not "
        "proven normal.",
    "Waffle plots · sample counts":
        "A waffle plot draws one square per sample, coloured by group, so exact counts are visible and add up "
        "to the whole, which is easier to read than a pie chart. It is used for the make-up of a cohort. Here: "
        "the 172 lung tumours, grouped by the alterations they carry.",
    # Day 2
    "Admixture bars":
        "An admixture (STRUCTURE) plot: one thin bar per person, split into the shares of K ancestry "
        "components estimated from their genotypes, with people grouped by population. It is the standard "
        "figure of population genetics. Here: 2,504 people from 26 populations (1000 Genomes), from 16,427 "
        "SNPs; the components are statistical clusters, not 'races'.",
    "Composition":
        "Composition bars: one bar per sample, split into the shares of the most common taxa, the rest pooled "
        "as 'Other'. It is the standard figure of 16S and metagenome studies. Here: four artificial human guts "
        "seeded with the same stool sample and sequenced daily for 19 days, showing seven genera such as "
        "*Bacteroides* and *Alistipes* and how their shares shift over time and between vessels.",
    "Lineages":
        "A lineage plot stacks every barcoded lineage as a band whose thickness is its share of the population "
        "at each time point, so you can watch lineages grow, shrink and take over. It is used in experimental "
        "evolution and lineage tracing. Here: about 200,000 barcoded *E. coli* lineages over 180 generations, "
        "with and without a drug; with the drug, one lineage grows to 35% of the population. Colab draws the "
        "20,000 largest and pools the rest.",
    "Diversity":
        "A diversity time series plots one number per sample against time: Shannon diversity is high when the "
        "reads are spread over many taxa and low when a few dominate. It is used in microbiome and evolution "
        "studies, with the replicates showing how much is noise. Here: the four artificial guts over time.",
    "Ordination":
        "An ordination (principal coordinates) places each sample so that samples with similar communities "
        "lie close together, computed from a distance between communities; it is the community version of "
        "PCA and a standard microbiome figure. Here: every sample of the four artificial guts. Do the four "
        "guts end up with the same community?",
    "Small multiples":
        "Small multiples draw one small panel per gene with the same axes, so many time courses can be "
        "compared at a glance; ribbons show the spread of the replicates. They are used for time-course "
        "expression. Here: fission yeast genes over 180 minutes of osmotic stress in two strains, chosen "
        "because their response over time differs most between the strains.",
    "Co-expression":
        "A scatter plot of one gene's expression against another's, one point per sample, with a fitted "
        "line, asks how closely two genes move together. It is used to check co-regulation. Here: two "
        "neighbouring fission yeast genes across all samples of the stress time course.",
    "Alignment tiles":
        "An alignment drawn as tiles: one row per sequence, one column per position, coloured by base, often "
        "showing only where a sequence differs from the consensus. It is used to check an alignment before "
        "building a tree and to show mutations. Here: 15 wood mouse cytochrome *b* sequences; most columns are "
        "identical, so the differences stand out.",
    "Variable sites along the gene":
        "A lollipop track marks each variable site along the gene, and bars count them by codon position. "
        "Third positions often change the DNA without changing the protein, so they vary most. Here: the 56 "
        "variable sites of the wood mouse cytochrome *b*: 42 at third positions, 9 at first and 5 at second.",
    "GWAS plots from one package · gwasplot":
        "gwasplot (our own package) draws the standard GWAS figures from one table of summary statistics, and "
        "an interactive web page to explore them. Here: the body-mass-index GWAS of the GIANT consortium, its "
        "columns renamed to what gwasplot expects.",
    "Manhattan":
        "Each SNP is a dot at its position on the chromosomes, its height -log10 p; the dashed line is "
        "genome-wide significance, p = 5 x 10^-8. Towers are associated loci, labelled with the nearest gene "
        "(a position, not proof of the causal gene). Here: body-mass index in up to 339,224 people; the "
        "tallest tower is at *FTO* on chromosome 16 (p = 2 x 10^-158), then *MC4R* and *TMEM18*.",
    "Q–Q":
        "A Q-Q plot sorts all p-values and plots each against the value expected if no SNP were associated; "
        "both axes are -log10 p. With no signal the points follow the diagonal inside the grey 95% band. "
        "Points that leave the line only at the far right are a few strong loci; a curve that lifts off early "
        "is broad inflation, summed up by the genomic inflation factor lambda (1 means none). Here: the BMI "
        "curve leaves the line from an expected value of about 1 and rises in steps at strong loci such as "
        "*FTO*; lambda is 1.11. Many small real effects or confounding such as population structure can cause "
        "this, and the Q-Q plot alone cannot tell them apart.",
    "Whole-genome tracks":
        "Several tracks share one genome coordinate: GC content in windows, genes on the two strands, and the "
        "genome's regions (the large and small single-copy regions and the two inverted repeats). It is used "
        "to describe small genomes such as organelles, bacteria and viruses. Here: the chloroplast genomes of "
        "*Arabidopsis*, tobacco and rice; GC content peaks over the inverted repeats.",
    "Gene neighbourhood":
        "A gene map of one region, each gene an arrow pointing in its direction, zoomed in until every gene "
        "can be named. It is used to show operons, gene clusters and what lies around a hit. Here: the "
        "*Arabidopsis* chloroplast genome from 100 to 111 kb, the genes under the GC peak.",
    "Coverage along a whole genome":
        "A coverage plot shows how many sequencing reads cover each position, averaged in windows along the "
        "genome. It is used to check sequencing and to find deletions (drops to zero) and duplications "
        "(raised coverage). Here: 1.4 million Illumina reads of *Pseudomonas fluorescens* SBW25 on its own "
        "genome, all reads against uniquely placed reads; the deepest drops sit on the rRNA genes and other "
        "repeated DNA, where a read cannot be placed uniquely.",
    "Zoom in to single bases":
        "The same coverage at single-base resolution over one region, with the genes underneath, like a "
        "genome browser. Here: the first rRNA operon of SBW25, all reads against uniquely placed reads, which "
        "shows why repeated genes lose their unique reads.",
    # Day 3
    "Tree with support":
        "A phylogenetic tree with bootstrap support at each split: the percentage of resampled alignments "
        "that recover that group. Values near 100 are well supported; low values should not be trusted. "
        "Here: a neighbour-joining tree of 15 wood mouse cytochrome *b* sequences; few splits are certain, "
        "and one group reappears in 99% of resamplings.",
    "Tree with evidence":
        "The tree next to its alignment, row by row, so the shared differences that support each group are "
        "visible. It is used to show the data behind a tree. Here: the wood mouse tree and its variable sites.",
    "Tree with silhouettes":
        "A tree with a silhouette at each tip, so readers recognise a mouse or a fly faster than its Latin "
        "name. It is used in talks, teaching and papers that span many species. Here: 12 model organisms, "
        "their relationships from the Open Tree of Life and their silhouettes from PhyloPic.",
    "A dated tree of birds":
        "A dated tree: branch lengths are time, so you can read when lineages split, with intervals for the "
        "uncertainty; a half-circle layout fits hundreds of tips. It is used in macroevolution. Here: 363 "
        "bird species from whole genomes (Stiller et al. 2024), compared with the asteroid impact 66 million "
        "years ago.",
    "The ring":
        "circlize builds a Circos plot track by track: sectors for the genome, rings for genes and GC content, "
        "and chords across the middle. Here: a chloroplast genome, with chords joining each gene to its copy "
        "in the other inverted repeat; the two copies carry the same 17 genes in mirror order.",
    "The linear check":
        "An arc diagram lays the genome flat and draws an arc from each gene to its copy, to check what the "
        "ring shows without the circular distortion. Here: the inverted-repeat genes; the arcs show that the "
        "copies mirror each other, and how far apart they are.",
    "The ring with ggsynteny":
        "ggsynteny (our own package) draws synteny rings in one call and returns a ggplot, so titles, themes "
        "and `ggsave()` work as usual, and it can put several genomes on one ring. Here: the same inverted "
        "repeat, then several chloroplast genomes on one ring.",
    "Venn":
        "A Venn diagram shows overlapping lists as overlapping circles, with a count in each region; it stays "
        "readable for two or three lists. It is used to compare gene lists, variant calls or conditions. Here: "
        "the genes that dexamethasone turns up in three of the four airway donors.",
    "UpSet":
        "An UpSet plot replaces the circles with bars, one per exact combination of lists, and dots underneath "
        "that say which lists are in each combination; it scales to many lists. Here: all four airway donors; "
        "173 genes respond only in donor D3, and 154 respond in all four.",
    "Collinear blocks":
        "Genomes as horizontal bars with ribbons joining collinear blocks, stretches with the same genes in "
        "the same order; a twisted ribbon is an inversion. It is the standard figure of comparative genomics. "
        "Here: the chloroplast genomes of *Arabidopsis*, tobacco and rice. Genes of the inverted repeat occur "
        "twice, so they are left out.",
    "Gene by gene":
        "Microsynteny zooms into one block gene by gene, with arrows for strand, so you see exactly which "
        "genes sit inside a rearrangement; an inversion also flips their direction. Here: the genes inside "
        "the inversion between the chloroplast genomes.",
    "Genomes, genes and links in one grammar":
        "gggenomes draws whole genomes, their genes and the links between neighbouring genomes as ggplot "
        "layers, then changes the view with verbs: `focus()` zooms to the genes you name, `flip()` turns a "
        "genome end to end. Here: the three chloroplast genomes, zoomed into the rearranged stretch.",
    "The karyotype":
        "An ideogram draws each human chromosome as a bar with its staining bands and centromere: the frame on "
        "which genome-wide results are placed. It is used in cytogenetics and to summarise results. Here: the "
        "hg38 chromosomes with their bands from UCSC.",
    "Results on the map":
        "Results placed on the ideogram: a dot above the chromosome at each result, and labelled markers for "
        "the most important ones. Here: the 88 lead SNPs of Day 2's body-mass-index GWAS, six of them labelled "
        "with the loci named in the Manhattan plot.",
    "A pangenome graph of the human C4 region":
        "A pangenome graph drawn as a 2-D layout: sequence shared by all genomes forms one path, and stretches "
        "that differ form loops and bubbles; a haplotype with two copies of a stretch walks it twice. It is "
        "used where one reference genome hides variation. Here: the *C4* complement gene region on chromosome "
        "6, from 90 haplotypes (GRCh38, CHM13 and both copies of 44 people); the number of *C4* copies differs "
        "between people.",
    "The gene view: 27 *Pseudomonas* species":
        "For bacteria a pangenome is usually described by gene families: which genome has which family (a "
        "presence/absence table), and how many families are core (in every genome), shell or cloud (in few). "
        "It is a standard figure of bacterial genomics. Here: 27 complete genomes of the *Pseudomonas "
        "fluorescens* group, including SBW25 from Day 2, clustered with Panaroo; a small core and a large "
        "cloud.",
}


# Step-by-step teaching blocks, put right after the "About this plot" box of a
# heading (from student feedback, Dec 2026). ("md", text) or ("code", R).
TEACH = {
    # ------------------------------------------------------------ Day 1
    "Samples": [("md", """### PCA, step by step

**1. The problem: too many numbers.** We have 8 cultures of airway cells: 4 donors (D1 to D4), each grown with and without the drug dexamethasone. For each culture we measured thousands of genes. Here we keep the 500 genes that vary most, so 8 × 500 = 4,000 numbers. Nobody can see a pattern in that.

**2. What PCA does.** PCA combines the 500 genes into a few new summary axes, the **principal components (PCs)**. Each culture gets a score on each axis, so it becomes **one dot** on a 2D plot. Dots that are close = cultures with similar expression.

**3. PC1 = the biggest difference.** PC1 is the direction in which the cultures differ the most. Here it splits **dexamethasone from untreated**. PCA was never told who got the drug: it found that split on its own.

**4. PC2 = the second-biggest difference**, unrelated to PC1. Here it separates the **donors**, D3 most of all.

> *PC1 is the biggest story in your data, PC2 the second story, and the two never overlap.*

**5. The % on each axis.** PC1 holds **49%** of all the differences, PC2 **23%**: together the map shows **72%**. The scree plot (Step 2) shows the rest: PC3 (15%) and PC4 (10%) are not small, so some structure is hidden off the page. Low % = be careful reading the map.

**6. How do we know PC1 is treatment and PC2 is donor?** PCA gives axes, not names. We name them by **colouring the dots with what we know** (treatment, donor, batch, sex...): whichever label splits the dots along an axis is what that axis "is". We can also look at which genes drive the axis (the loadings). If no known label matches an axis, something you did not record is driving it, often a **batch effect**. That is one of the most useful things PCA reveals.

**Common mistakes**
- *"PCA groups samples by treatment."* No: it finds the biggest differences. Treatment only shows up if it is the biggest.
- *"PC1 always means biology."* No: it can be batch, sequencing depth or sex.
- *"Two clusters mean two real groups."* Only if a known label explains them.
- *"PC2 is less important, ignore it."* The second-biggest difference can still be the biology you care about.
- The sign of a PC is arbitrary: a map flipped left-right means the same thing.""")],
    "Cells": [("md", """### PCA, t-SNE and UMAP: what is the difference?

All three turn thousands of genes per cell into a 2D map, one dot per cell. They differ in **what they try to keep**.

| | PCA | t-SNE | UMAP |
|---|---|---|---|
| Keeps | **real distances** along each axis | **who is next to whom** (close neighbours) | **who is next to whom**, plus a bit more of the overall layout |
| Axes mean | a weighted mix of genes, with a % of variation | nothing (no units) | nothing (no units) |
| Distance between groups | meaningful | **not** meaningful | **not** meaningful (a rough hint at most) |
| Size of a group | meaningful | **not** meaningful (t-SNE evens out density) | **not** meaningful |
| Same result every run? | yes | no (random start) | no (random start), more stable |
| Main setting | how many PCs | *perplexity* (about how many neighbours) | *n_neighbors* and *min_dist* |
| Speed on many cells | very fast | slow | fast |
| Typical use | bulk samples, QC, the first step before t-SNE/UMAP | single cells, exploring clusters | single cells, the current default |

**How to say it:**
- **PCA** is a *photograph from the best angle*: nothing is bent, but similar groups may overlap.
- **t-SNE** and **UMAP** are *maps of neighbourhoods*: they pull each cell type into its own island, so groups are easy to see, but the sea between islands, the island sizes and the axes cannot be measured.
- **UMAP vs t-SNE:** both give islands. UMAP is faster, scales to millions of cells and keeps a little more of the big picture (which islands are near each other), so it became the default. t-SNE focuses only on local neighbours. Neither should be used to measure distances.

**In our data** (PBMC 3k, 2,638 blood cells): all three maps agree on the big picture: CD4 T, CD8 T and NK cells sit together, apart from monocytes and B cells. In Step 4 a new random start changes little, but 50 neighbours instead of 10 rearranges the UMAP: where islands sit depends on the settings, so only trust *which cells group together*.""")],
    # ------------------------------------------------------------ Day 2
    "Lineages": [("md", """### How to read it

- **Time runs across**, in generations (0 to 180). At every time point the bands add up to **100%** of the population.
- **Every band is one barcode**: the descendants of one founding cell. There are about **200,000** of them, with no cut-off.
- **Thickness = share of the population.** A band that widens is a lineage taking over.
- **Colour only names a barcode** (the same barcode has the same colour in both panels). It says nothing about size or treatment.
- The small ticks under the axis are the passages that were actually sequenced; between them the bands are straight lines.

**What we see.** *With chloramphenicol* (left): up to generation 60 no barcode has more than 2%. Then a dark green lineage widens to 15%, and an orange one grows to **35%** of the whole population by generation 180. *Without the drug* (right): nothing stands out until generation 100, then dozens widen together and the largest reaches only **13%**. The drug lets a few lineages win.

**The steps below**: 1 read the counts and turn them into frequencies → 2 give each barcode one colour → 3 stack the frequencies into polygons (one per barcode) → 4 draw all bands → 5 add ticks at the sequenced passages → 6 title from the numbers, and export. Run them in order: each step uses the objects of the step before.""")],
    "Diversity": [("md", """### What is a diversity index? Step by step

A gut sample has thousands of reads spread over many bacteria (ASVs). A **diversity index** squeezes that into **one number per sample**.

**Shannon diversity** asks: *if I pick one read at random, how hard is it to guess which bacterium it came from?*
- Reads spread **evenly over many** bacteria → hard to guess → **high** Shannon.
- **A few** bacteria take most reads → easy to guess → **low** Shannon.

It depends on two things: **richness** (how many kinds) and **evenness** (how equal their shares are). Run the small example below: same four bacteria, different evenness."""),
        ("code", """# Shannon diversity by hand: four bacteria, two communities
library(vegan)
even   <- c(25, 25, 25, 25)   # four bacteria, equal shares
uneven <- c(97, 1, 1, 1)      # the same four, one dominates
eight  <- rep(12.5, 8)        # eight bacteria, equal shares
# one community at a time (rbind() would recycle the shorter vectors)
round(sapply(list(even = even, uneven = uneven, eight = eight), diversity, index = "shannon"), 2)
# even = 1.39, uneven = 0.17, eight = 2.08:
# more kinds -> higher; one dominant kind -> much lower"""),
        ("md", """**How to read the plot below**
- One panel per vessel (four artificial guts seeded with the same stool).
- **y** = Shannon diversity of one sample; **x** = day.
- **Dots** = daily samples. **Thin line** = hourly samples (days 20 to 27). **Dashed line** = the moment *Bacteroides ovatus* was added.
- **Pink column at day 28** = *one* sample sequenced 17 to 20 times. They differ only by measurement noise, so their spread is our **noise yardstick**.

**What we see.** Diversity falls from **3.3 to 2.7** in the first week: the guts lose the bacteria that cannot live in a vessel. The pink repeats spread by about **0.07 to 0.10** (SD); the hourly line moves by about as much (0.08 to 0.13), so **most hour-to-hour zigzag is noise**. Bigger moves, like vessel 2's dip to 2.0 around day 19, are real.

Shannon values depend on sequencing depth and on how ASVs were called: compare within one study, not across studies.""")],
    "Ordination": [("md", """### How to read it

- **Every dot is one sample.** Two dots are **close when their communities are similar** (the same bacteria in similar shares).
- Similarity is measured with the **Bray–Curtis distance**: 0 = identical shares, 1 = nothing in common. PCoA places the dots so that distances on the page match those numbers as well as two axes can.
- **The axes have no biological meaning.** Together they show **35%** of the variation (20% across, 15% up). Dots far apart really differ; dots that look close may still differ in directions the map cannot show.
- All four panels show **the same map**: everything in grey, one vessel on top in colour (light blue = daily, dark blue = hourly, pink = the day-28 repeats).

**Read vessel 1 by its numbered badges:**
1. **The daily path jumps** across the map: in the first 19 days the community changes a lot from day to day.
2. **The hourly samples form one tight cloud**: the gut has settled. Compare panels: **each vessel's cloud sits somewhere else**. Same stool, four identical vessels, four different communities.
3. **The repeats measure the noise**: they lie **0.09** apart on average, while samples from different vessels on day 28 lie **0.30** apart, **3 times** more. So the differences between the guts are real.""")],
    "Q–Q": [("md", """### The Q–Q plot, step by step

**Step 1 · What would "nothing" look like?** If no SNP had anything to do with BMI, the p-values would be pure chance, spread evenly between 0 and 1. So we know what to expect: 1 SNP in 10 below 0.1, 1 in 100 below 0.01, 1 in 1,000 below 0.001.

**Step 2 · Expected p-values.** Sort the SNPs from the smallest p-value to the largest. With 10 SNPs and no signal, the smallest should be about 1/10, the second about 2/10, and so on. With **2.5 million** SNPs the smallest expected p is about 1 / 2,500,000 = 4 × 10⁻⁷. These are the **expected** p-values: what chance alone gives at each rank.

**Step 3 · Observed p-values.** The p-values our GWAS actually produced, sorted the same way.

**Step 4 · Plot one against the other.** Each dot is one SNP: **x = expected** p for its rank, **y = observed** p. Both on the −log10 scale, so **higher = smaller p** (2 = 0.01, 8 = 10⁻⁸).

| Rank | Expected p | Observed p | x = −log10 expected | y = −log10 observed |
|---|---|---|---|---|
| 1st smallest of 1,000 | 0.001 | 0.000001 | 3 | 6 |
| 10th | 0.01 | 0.008 | 2 | 2.1 |
| 100th | 0.1 | 0.1 | 1 | 1 |

**Step 5 · The diagonal.** Observed = expected → the dot sits on the 45° line → that SNP is no stronger than chance. The **grey band** is how far chance alone can wander from the line (95%).

**Step 6 · Look at the start of the curve, not the end.** The end shoots up whenever a study finds something. The question is whether the *bulk* of the SNPs, bottom left, sits on the line. Run the next cell: four simulated studies, from good to bad."""),
        ("code", """# Four simulated GWAS of 200,000 SNPs each: good, intermediate and bad Q-Q plots
library(ggplot2)
set.seed(7); n <- 2e5
hits <- function(chi) { i <- sample(n, 20); chi[i] <- rchisq(20, 1, ncp = runif(20, 30, 80)); chi }
cases <- list(
  "1. Nothing associated (correct)"         = rchisq(n, 1),
  "2. A few real hits (ideal)"              = hits(rchisq(n, 1)),
  "3. Many small effects (like BMI)"        = hits(rchisq(n, 1) * 1.11),
  "4. Something is wrong (confounding)"     = hits(rchisq(n, 1) * 1.40))
qq_sim <- do.call(rbind, lapply(names(cases), function(nm) {
  chi <- cases[[nm]]
  p <- pchisq(chi, 1, lower.tail = FALSE)
  data.frame(study = nm,
             lambda = median(chi) / qchisq(0.5, 1),       # λ, see below
             expected = -log10(ppoints(n)),
             observed = -log10(sort(p)))
}))
qq_sim$study <- sprintf("%s\\nλ = %.2f", qq_sim$study, qq_sim$lambda)
qq_sim$study <- factor(qq_sim$study, levels = unique(qq_sim$study))
qq_cases <- ggplot(qq_sim, aes(expected, pmin(observed, 10))) +
  geom_abline(colour = "grey50") +
  geom_point(size = 0.5) +
  facet_wrap(~ study, nrow = 1) +
  coord_equal(xlim = c(0, 10), ylim = c(0, 10)) +   # same scale on both axes: the line is at 45°
  labs(x = "Expected −log10 p (chance alone)", y = "Observed −log10 p (cut at 10)") +
  theme_minimal(base_size = 11)
show_plot("qq_cases", width = 13, height = 4.2)"""),
        ("md", """**How to read the four panels**

| Panel | Shape | Meaning | Verdict |
|---|---|---|---|
| 1 | On the line all the way | No SNP associated | Correct, but nothing found |
| 2 | On the line, then a sudden rise at the far right | Most SNPs do nothing, a few have strong effects | **The textbook good GWAS** |
| 3 | A little above the line from early on, then the rise | Many tiny real effects, or a little bias | **Normal for a huge study of a polygenic trait** (our BMI) |
| 4 | Clearly above the line from the start | Population structure, relatives, batch or a broken test inflate everything | **Fix the analysis before trusting any hit** |

Dots *below* the line are also wrong: p-values too large, usually over-correction.

### What λ (lambda) means

λ asks one question: **is the typical SNP stronger than chance?**
1. Each SNP's test gives a chi-square statistic (bigger = stronger evidence; the p-value is this number converted).
2. Take the **median**, the SNP right in the middle.
3. Divide by the median chance alone gives, **0.455**.

So **λ = 1** means the middle SNP looks exactly like chance (its p is 0.50). Our BMI **λ = 1.11**: the middle SNP's statistic is 11% bigger than chance, its p is about 0.48 instead of 0.50. Small, but it is the middle of 2.5 million SNPs: the whole cloud has moved a little.

**Why the median?** So the real hits do not count. *FTO* (p = 10⁻¹⁵⁸) is one SNP among millions and does not move the median. λ only judges the boring majority.

| λ | Usually means |
|---|---|
| about 1.00 to 1.05 | clean |
| 1.05 to 1.15 | fine for a very large study of a polygenic trait (BMI, height) |
| above about 1.2 | look for a problem: ancestry, relatives, batch |
| below 1 | over-corrected or a broken test |

λ grows with sample size even when nothing is wrong (more people detect more tiny real effects), so 1.11 in 339,224 people is less worrying than 1.11 in 2,000. The Q–Q plot and λ **cannot tell** many small real effects from confounding; LD score regression does that.

**Now the real BMI data.** The steps below draw the same plot for the 2.5 million BMI SNPs. Step 3 zooms to −log10 p ≤ 10 with equal axes, so you can compare it with panel 3 above.""")],
    "Whole-genome tracks": [("md", """### The chloroplast genome, region by region

The chloroplast has its own small, circular genome (here *Arabidopsis*, **154,478 bp**, about 130 genes). Almost all land plants have the same four-part layout:

| Region | What it is | Arabidopsis |
|---|---|---|
| **LSC** (large single-copy) | the longest stretch, present **once**; mostly photosynthesis and housekeeping genes | 84,170 bp |
| **IRb** (inverted repeat b) | a stretch present **twice** in the genome | 26,264 bp |
| **SSC** (small single-copy) | a short stretch present **once**, between the two repeats | 17,780 bp |
| **IRa** (inverted repeat a) | the **same DNA as IRb, in reverse orientation** | 26,264 bp |

**"Inverted repeat"**: the same 26 kb appear twice, facing each other, like a word and its mirror image on the two sides of the SSC. They hold the **ribosomal RNA genes** (rrn16, rrn23, rrn4.5, rrn5) and several tRNAs, which are rich in G and C.

**How to read the figure**: three tracks share one x axis (position in kb), so read straight down.
- **Top**: GC content in 1-kb windows; dashed line = genome average (36.3%). Two plateaus reach about **56%**.
- **Middle**: genes; above the line = + strand, below = − strand; colour = the gene's job.
- **Bottom**: the four regions.

**The finding**: both GC plateaus sit inside the inverted repeats, over the rRNA and tRNA genes. There are two because IRa is IRb again, reversed. The amber band marks the stretch that *Gene neighbourhood* zooms into.

**Arabidopsis vs rice (Day 3, Ideograms)**: on Day 3 the same plot is drawn for Arabidopsis, tobacco and rice side by side. The comparison asks *is this pattern special to Arabidopsis?* Answer: no. Rice is shorter (**134,525 bp**) with shorter repeats (**20,799 bp**), but the layout is the same, and **every window above 50% GC in all three genomes lies in an inverted repeat**. One visible difference: the ATP-synthase genes (atpA, atpF, atpH, atpI) sit at 10–15 kb on the − strand in Arabidopsis and tobacco, but at 30–35 kb on the + strand in rice: that part of the rice LSC is rearranged.""")],
}
TEACH_USED = set()


def add_teach(cells):
    """Insert TEACH blocks after the cell holding the first heading of that name."""
    out, used = [], set()
    for c in cells:
        out.append(c)
        if c["cell_type"] != "markdown":
            continue
        for line in "".join(c["source"]).split("\n"):
            m = re.match(r"#{2,4} (.+)$", line)
            t = m.group(1).strip() if m else None
            if t in TEACH and t not in used:
                used.add(t)
                for kind, text in TEACH[t]:
                    out.append(md(text) if kind == "md" else code(text))
    TEACH_USED.update(used)
    return out


def add_plot_intros(day, cells):
    """Put PLOT_INTRO under the first heading of that name in this day's notebook."""
    used = set()
    for c in cells:
        if c["cell_type"] != "markdown":
            continue
        out = []
        for line in "".join(c["source"]).split("\n"):
            out.append(line)
            m = re.match(r"#{2,4} (.+)$", line)
            if m and m.group(1).strip() in PLOT_INTRO and m.group(1).strip() not in used:
                used.add(m.group(1).strip())
                out += ["", f"> **About this plot.** {PLOT_INTRO[m.group(1).strip()]}", ""]
        c["source"] = "\n".join(out).splitlines(True)
    INTRO_USED.update(used)


INTRO_USED = set()


SHARED = ["scripts/shared/theme.R", "scripts/shared/complex-layout.R",
          "scripts/shared/heatmap-layout.R"]

# karyoploteR steps keep drawing on one device opened in "prepare"; Colab
# starts a new device for every cell, so switch back to it explicitly.
KP_SET = "# Colab: keep drawing on the same plot as the step before\ninvisible(dev.set(kp_dev))\n\n"
PREPEND = {("genome-tracks/karyoplot", s): KP_SET
           for s in ("ideograms", "regions", "gc", "genes", "export")}
APPEND = {("genome-tracks/karyoplot", "prepare"):
          "\n\n# Colab: remember this drawing device for the next steps\nkp_dev <- dev.cur()",
          # Colab is about three times slower than a laptop: 200,000 bands take
          # four minutes to draw. Keep the 20,000 largest, pool the rest
          ("communities/lineages", "prepare"): """

# Colab: drawing all 200,000 bands takes about four minutes here. Keep the
# 20,000 barcodes that reach the largest share at any passage as their own
# bands, and pool the rest into one grey band. The shares above were taken
# from all barcodes, so every time point still adds up to 100%
peak <- do.call(c, unname(lapply(freq, function(f) apply(f, 1, max))))
peak <- tapply(peak, names(peak), max)
keep <- names(sort(peak, decreasing = TRUE))[1:20000]
n_pooled <- length(peak) - length(keep)
freq <- lapply(freq, function(f) {
  own <- f[rownames(f) %in% keep, , drop = FALSE]
  rbind(own, other = 1 - colSums(own))
})
sapply(freq, nrow)""",
          ("communities/lineages", "colour"):
          "\n\n# Colab: the pooled band is grey\nbarcode_col[\"other\"] <- \"#D9D9D9\""}

# Colab has newer package versions than the book was built with. Where a
# book line no longer runs there, the notebook changes only that line and
# says so. (script, step) -> [(old text, new text)]
REPLACE = {
    # Students misread the zoomed Q-Q plot: with unequal axes the null line is
    # not at 45 degrees and every departure looks dramatic. Equal axes here.
    ("association/qq", "zoom"): [(
        "coord_cartesian(xlim=c(0, 6.6), ylim=c(0, 10), expand=FALSE)",
        "coord_fixed(xlim=c(0, 10), ylim=c(0, 10), expand=FALSE)  # equal axes: the null line is at 45°")],
    ("heatmaps/complex", "annotate"): [(
        "  Treatment = meta$condition, Donor = meta$donor,\n"
        "  `Fragments (M)` = anno_barplot(",
        "  Treatment = meta$condition, Donor = meta$donor,\n"
        "  # Colab: on R 4.6 a name with brackets breaks the drawing; the label\n"
        "  # below keeps the book's \"Fragments (M)\" on the figure\n"
        "  Fragments = anno_barplot("), (
        "    axis_param = list(gp = gpar(fontsize = 10))),\n"
        "  col = list(Treatment = unlist(heat$treatment),",
        "    axis_param = list(gp = gpar(fontsize = 10))),\n"
        "  annotation_label = c(\"Treatment\", \"Donor\", \"Fragments (M)\"),\n"
        "  col = list(Treatment = unlist(heat$treatment),")],
    ("enrichment/termmap", "tree"): [(
        "tree <- treeplot(lower, showCategory = 30, nCluster = 5,\n"
        "                 cluster.params = list(label_words_n = 3))",
        "# Colab: enrichplot 2.0 names the clusters itself; the book's\n"
        "# cluster.params argument (enrichplot 1.x) was removed\n"
        "tree <- treeplot(lower, showCategory = 30, nCluster = 5)")],
    ("association/gwasplot", "interactive"): [(
        "  selfcontained = TRUE)\n\n"
        "# saveWidget() leaves a folder of helper files; the page does not need it\n"
        "unlink(\"figures/association/gwasplot-web_files\", recursive = TRUE)",
        "  selfcontained = FALSE)\n\n"
        "# Colab: packing the page into one file (selfcontained = TRUE) runs out\n"
        "# of memory here. The page works as it is, with its helper folder\n"
        "# gwasplot-web_files/ next to it: keep the two together")],
    # Colab: 20,000 bands plus one pooled band (see APPEND above)
    ("communities/lineages", "stack"): [(
        "  f <- f[order(rownames(f)), ]",
        "  # Colab: the pooled band goes at the bottom of the stack\n"
        "  f <- f[order(rownames(f) != \"other\", rownames(f)), ]")],
    ("communities/lineages", "export"): [(
        "sort(f[, ncol(f)], decreasing",
        "sort(f[rownames(f) != \"other\", ncol(f)], decreasing"), (
        '  "Every one of the about 200,000 barcodes is its own band; there is no",\n'
        '  "cutoff and no pooled remainder. Band thickness',
        '  "The 20,000 barcodes that reach the largest share are each their own",\n'
        '  "band; the other %s are pooled in the grey band at the bottom.",\n'
        '  "Band thickness'), (
        '  format(alive[["Chloramphenicol"]], big.mark = ","),',
        '  format(n_pooled, big.mark = ","),\n'
        '  format(alive[["Chloramphenicol"]], big.mark = ","),')],
}

# Prose that must follow a Colab change to the code: old text -> new text
MD_FOUND: dict[str, int] = {}
MD_REPLACE = {
    "The recipe below draws the same picture by building the stacked polygons "
    "itself, which takes under a minute.":
    "The recipe below draws the same picture by building the stacked polygons "
    "itself. **In Colab** it keeps the 20,000 barcodes that reach the largest "
    "share as their own bands and pools the rest into one grey band; drawing "
    "all 200,000 takes about four minutes here, this takes under a minute.",
}

# Scripts that draw with base/grid graphics into files instead of on screen:
# after these steps, show the image the step just saved.
def _show(*files):
    lines = "\n".join(f'IRdisplay::display_png(file = "{f}")' for f in files)
    return "\n\n# Colab: show the image this step saved\n" + lines


KP = "figures/genome-tracks/karyoplot-{}-r.png"
RING = "figures/circular-genomes/ring-{}-r.png"
SHOW_AFTER = {
    ("genome-tracks/karyoplot", "ideograms"): _show(KP.format("ideograms")),
    ("genome-tracks/karyoplot", "regions"): _show(KP.format("regions")),
    ("genome-tracks/karyoplot", "gc"): _show(KP.format("gc")),
    ("genome-tracks/karyoplot", "export"): _show(KP.format("whole")),
    ("genome-tracks/karyoplot", "zoom"): _show(KP.format("zoom")),
    ("circular-genomes/ring", "sectors"): _show(RING.format("sectors")),
    ("circular-genomes/ring", "genes"): _show(RING.format("genes")),
    ("circular-genomes/ring", "signal"): _show(RING.format("gc")),
    ("circular-genomes/ring", "links"): _show(RING.format("links")),
    ("circular-genomes/ring", "export"): _show("figures/circular-genomes/ring-r.png"),
    ("enrichment/reduce", "quick"): _show("figures/enrichment/reduce-rrvgo-r.png"),
}


# Every step that builds or changes a plot shows it (the book scripts only
# save figures to files). Sized like the figure the script saves.
ASSIGN = re.compile(r"^([A-Za-z.][A-Za-z0-9._]*)\s*(?:<-|=)\s", re.M)


def script_size(text: str) -> tuple[float, float] | None:
    """Size of the last ggsave() in the text that names one (the main figure)."""
    for m in reversed(list(re.finditer(r"ggsave\(", text))):
        call = text[m.end():m.end() + 400]
        w = re.search(r"width\s*=\s*([\d.]+)", call)
        h = re.search(r"height\s*=\s*([\d.]+)", call)
        if w and h:
            return float(w.group(1)), min(float(h.group(1)), 11.0)
    return None


# Assignments that clearly make data, not a plot: their names are not passed
DATA_RHS = re.compile(r"""^\s*(["'0-9(\[-]|c\(|list\(|function\(|(read\.\w+|readRDS|subset|paste0?|"""
                      r"""data\.frame|as\.[\w.]+|do\.call|unlist|setNames|sum|mean|strsplit|rbind|cbind|"""
                      r"""tapply|aggregate|[ls]?apply|merge|head|table|sprintf|names|t|hclust|split|sort|"""
                      r"""is\.\w+|prcomp|order|ifelse|length|colorRampPalette|colSums|rowSums|"""
                      r"""jsonlite::\w+|toGRanges|which|unique|nrow|ncol|seq\w*|rep|max|min|range|"""
                      r"""round|log\w*|matrix|factor|levels|sub|gsub|grepl?|match|rev|cut|scale_\w+|"""
                      r"""theme)\()""")


def show_plots(src: str, size: tuple[float, float]) -> str:
    """The show_plot() call for a step: the names it assigns that may be plots."""
    names = [n for n, rhs in re.findall(r"^([A-Za-z.][A-Za-z0-9._]*)\s*(?:<-|=)\s*(.*)$", src, re.M)
             if not DATA_RHS.match(rhs)]
    names = list(dict.fromkeys(names))
    # a step that already prints or draws its plot shows it without help
    if re.search(r"^(print\(|(grid\.)?draw\(|plot\(|[A-Za-z.][A-Za-z0-9._]*\s*$)", src, re.M):
        return ""
    if not names:
        return ""
    w, h = script_size(src) or size or (9.0, 6.0)
    args = json.dumps(names[0]) if len(names) == 1 else "c(" + ", ".join(json.dumps(n) for n in names) + ")"
    return (f"\n\n# Colab: show the plot this step built or changed\n"
            f"show_plot({args}, width = {w:g}, height = {h:g})")


# ---------------------------------------------------------------- notebook cells
def md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(True)}


def code(text: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "outputs": [], "source": text.strip("\n").splitlines(True)}


# ---------------------------------------------------------------- scripts
def script_path(name: str) -> Path:
    for base in (BOOK / "scripts", COLAB / "recipes"):
        p = base / f"{name}.R"
        if p.exists():
            return p
    raise SystemExit(f"script not found: {name}")


def script_steps(path: Path) -> dict[str, str]:
    lines = path.read_text().splitlines()
    idx = [i for i, l in enumerate(lines) if l.startswith("# %% ")]
    steps = {}
    for j, i in enumerate(idx):
        end = idx[j + 1] if j + 1 < len(idx) else len(lines)
        steps[lines[i][5:].strip()] = "\n".join(lines[i + 1:end]).strip("\n")
    return steps


def packages(text: str) -> set[str]:
    text = re.sub(r"#.*", "", text)
    found = set(re.findall(r"library\(([A-Za-z0-9.]+)\)", text))
    found |= set(re.findall(r"([A-Za-z][A-Za-z0-9.]*):::?", text))
    return found


# ---------------------------------------------------------------- chapter text
EVOLVE = re.compile(r'evolve\("(?:scripts|colab/recipes)/([^"]+)\.R",\s*"([^"]+)"\)')


def clean(text: str) -> str:
    text = re.sub(r"\s*\[@[^\]]+\]", "", text)                 # citations
    text = re.sub(r"@fig-[\w-]+", "the figure", text)
    text = re.sub(r"@sec-[\w-]+", "that section", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)(\{[^}]*\})?", "", text)  # images
    text = re.sub(r"\[([^\]]+)\]\((?!https?:)[^)]*\)", r"\1", text)  # local links
    return text.strip()


def heading(line: str) -> tuple[int, str]:
    m = re.match(r"^(#{2,6})\s+(.*?)\s*(\{[^}]*\})?\s*$", line)
    return len(m.group(1)), m.group(2)


def chapter_cells(qmd: Path, keep: list[str] | None, shown: set[str]):
    """Walk the R section of a chapter; yield cells in book order."""
    lines = qmd.read_text().splitlines()
    cells, prose, in_r, skip_level, in_chunk, chunk, div_skip = [], [], False, None, False, [], 0
    current = None          # script currently being shown
    pending_head = []       # headings seen since last emitted cell
    # With a keep list, a ### section of the R part is kept whole or dropped
    # whole: kept only if it shows a kept script (else its prose and headings
    # leaked in without their code, e.g. Lineages under Stacked bar plots)
    sec = {"start": 0, "kept": False}

    def end_section(lvl):
        if keep is not None and not sec["kept"]:
            del cells[sec["start"]:]
            prose.clear()
            # a dropped method (####) keeps its section's own heading
            pending_head[:] = [h for h in pending_head
                               if lvl <= 3 or len(h) - len(h.lstrip("#")) <= 4]
        sec["start"], sec["kept"] = len(cells), False

    def flush():
        txt = clean("\n".join(prose))
        prose.clear()
        if not re.sub(r"```\w*", "", txt).strip():
            txt = ""
        if txt and (current is not None or keep is not None):
            cells.append(md("\n\n".join(pending_head + [txt])))
            pending_head.clear()

    for line in lines:
        if in_chunk:
            if line.startswith("```"):
                in_chunk = False
                body = "\n".join(chunk)
                for name, step in EVOLVE.findall(body):
                    if keep is not None and name not in keep:
                        continue
                    if not in_r:
                        continue
                    flush()
                    current = name
                    steps = script_steps(script_path(name))
                    if step not in steps:
                        raise SystemExit(f"{qmd.name}: no step {step} in {name}")
                    if pending_head:
                        cells.append(md("\n\n".join(pending_head)))
                        pending_head.clear()
                    src = steps[step]
                    key = (name, step)
                    for old, new in REPLACE.get(key, []):
                        if old not in src:
                            raise SystemExit(f"REPLACE text not found in {key}")
                        src = src.replace(old, new)
                    src = PREPEND.get(key, "") + src + APPEND.get(key, "")
                    if key not in SHOW_AFTER:
                        src += show_plots(src, script_size(script_path(name).read_text()))
                    cells.append(code(src + SHOW_AFTER.get(key, "")))
                    shown.add(name)
                    sec["kept"] = True
            else:
                chunk.append(line)
            continue
        if line.startswith("```{"):
            in_chunk, chunk = True, []
            continue
        if line.startswith("```"):          # plain code fence in prose: keep
            prose.append(line)
            continue
        if re.match(r"^#{2,6}\s", line):
            lvl, title = heading(line)
            if lvl <= 4 and in_r:
                flush()
                end_section(lvl)
            if lvl == 2:
                flush()
                in_r = title.strip() == "R"
                skip_level = None
                current = None if not in_r else current
                continue
            if not in_r:
                continue
            if skip_level is not None and lvl > skip_level:
                continue
            skip_level = None
            if "Python" in title or "complete script" in title.lower():
                flush()
                skip_level = lvl
                continue
            flush()
            pending_head.append("#" * min(lvl + 1, 6) + " " + title)
            continue
        if not in_r or skip_level is not None:
            continue
        if line.startswith(":::"):
            if re.match(r"^:::\s*\{\.(evolve-note|figure|callout-tip)", line):
                div_skip += 1
            elif line.strip() == ":::" and div_skip:
                div_skip -= 1
            continue
        if div_skip:
            continue
        if ("downloads/" in line or "BUILDING.txt" in line or line.startswith("<iframe")
                or line.startswith("**Downloads:**") or "web edition" in line):
            continue
        prose.append(line)
    flush()
    if in_r:
        end_section(2)
    # headings with no code after them (e.g. filtered scripts) are dropped
    return [c for c in cells]


def topic_cells(chapters) -> tuple[list[dict], set[str]]:
    cells, shown = [], set()
    for qmd, keep in chapters:
        path = ROOT / qmd
        before = len(shown)
        part = chapter_cells(path, keep, shown)
        if "colab/recipes" in qmd:
            part.insert(0, md("> **Beyond the book.** This section is new for the course and "
                              "is not (yet) a chapter of the book. The data are real; see "
                              "`DATA-SOURCES.md`."))
        cells += trim_dangling(part)
    return cells, shown


def trim_dangling(cells):
    """Drop heading-only markdown cells that are not followed by code."""
    out = []
    for i, c in enumerate(cells):
        if c["cell_type"] == "markdown" and all(l.startswith("#") or not l.strip()
                                                for l in c["source"]):
            nxt = next((d for d in cells[i + 1:] if d["cell_type"] == "code"
                        or not all(l.startswith("#") or not l.strip() for l in d["source"])), None)
            if nxt is None:
                continue
        out.append(c)
    return out


# ---------------------------------------------------------------- notebook
# ---------------------------------------------------------------- day 1, section 0
# ggplot2 from zero: the same six steps as the intro deck, on the PBMC 3k cells.
# Not from the book (the book assumes ggplot2); written for this course.
BASICS = [
    ("md", """## The grammar in five words

Every plot this week is built from the same layers: **data**, **aesthetics** (`aes()`, which column goes where), a **geom** (how each row is drawn), **scales** (how values become positions and colours) and a **theme** (everything that is not data). Each `+` adds one layer.

**The data.** PBMC 3k from 10x Genomics: 2,638 blood cells from one healthy donor, sorted into eight cell types, with the expression of ten marker genes (log-normalised). Each row is one cell."""),
    ("code", """# Load ggplot2
library(ggplot2)

# One row per cell: its cell type and ten marker genes
cells <- read.csv("data/pbmc3k/derived/marker-expression.csv")
head(cells)
table(cells$cell_type)"""),
    ("md", "#### Step 1 · Data and aesthetics: an empty canvas\n\n`ggplot()` takes the table; `aes()` says which column goes on which axis. Nothing is drawn yet: we have said *what*, not *how*."),
    ("code", """ggplot(cells, aes(x = LYZ, y = cell_type))"""),
    ("md", "#### Step 2 · A geom draws the data\n\nThe box is the middle half of the cells, the thick line the median; dots are cells far from the box."),
    ("code", """ggplot(cells, aes(x = LYZ, y = cell_type)) +
  geom_boxplot()"""),
    ("md", "#### Step 3 · Show every cell, not only the box\n\n`geom_jitter()` draws every cell, shaken a little so they do not hide each other. `outlier.shape = NA` stops the box drawing those cells twice. Look at the megakaryocytes and dendritic cells: their boxes rest on only 15 and 37 cells."),
    ("code", """ggplot(cells, aes(x = LYZ, y = cell_type)) +
  geom_boxplot(outlier.shape = NA) +
  geom_jitter(height = 0.2, size = 0.6, alpha = 0.3)"""),
    ("md", "#### Step 4 · Colour: map it, then choose the scale\n\nInside `aes()`, colour comes **from a column**. The `scale_` chooses the colours: viridis stays readable in grey and for colour-blind readers. Here colour repeats the rows, which is fine for learning the step; later each colour gets one job."),
    ("code", """ggplot(cells, aes(x = LYZ, y = cell_type)) +
  geom_boxplot(outlier.shape = NA) +
  geom_jitter(aes(colour = cell_type),
              height = 0.2, size = 0.6, alpha = 0.4) +
  scale_colour_viridis_d(end = 0.9, guide = "none")"""),
    ("md", "#### Step 5 · Words: a title that says the finding\n\n`labs()` writes every word on the plot: the title states the result, the axis the unit, the caption the source. `y = NULL` removes a label the cell names already make clear."),
    ("code", """ggplot(cells, aes(x = LYZ, y = cell_type)) +
  geom_boxplot(outlier.shape = NA) +
  geom_jitter(aes(colour = cell_type),
              height = 0.2, size = 0.6, alpha = 0.4) +
  scale_colour_viridis_d(end = 0.9, guide = "none") +
  labs(title = "LYZ marks monocytes and dendritic cells",
       x = "LYZ expression (log-normalised)", y = NULL,
       caption = "PBMC 3k · 10x Genomics · 2,638 cells")"""),
    ("md", "#### Step 6 · A theme for everything that is not data\n\n`theme_minimal()` is a starting look; `theme()` changes single parts. Save the plot in a variable so you can add to it or save it."),
    ("code", """p <- ggplot(cells, aes(x = LYZ, y = cell_type)) +
  geom_boxplot(outlier.shape = NA) +
  geom_jitter(aes(colour = cell_type),
              height = 0.2, size = 0.6, alpha = 0.4) +
  scale_colour_viridis_d(end = 0.9, guide = "none") +
  labs(title = "LYZ marks monocytes and dendritic cells",
       x = "LYZ expression (log-normalised)", y = NULL,
       caption = "PBMC 3k · 10x Genomics · 2,638 cells") +
  theme_minimal(base_size = 14) +
  theme(panel.grid.major.y = element_blank(),
        plot.title = element_text(face = "bold"))
p

# Save it as a file (it appears in the Files panel on the left)
ggsave("lyz-by-cell-type.png", p, width = 7, height = 5, dpi = 200, bg = "white")"""),
    ("md", "#### Same data, another geom\n\nKeep the data and `aes()`; change the geom and you get a different plot."),
    ("code", """# One number: how is LYZ spread over all cells?
ggplot(cells, aes(x = LYZ)) +
  geom_histogram(bins = 30)

# Two numbers: does LYZ go with CST3, another monocyte marker?
ggplot(cells, aes(x = CST3, y = LYZ)) +
  geom_point(size = 0.6, alpha = 0.3)

# A count per group: how many cells of each type?
ggplot(cells, aes(y = cell_type)) +
  geom_bar()"""),
    ("md", """#### Your turn

1. Copy the Step 6 code into the empty cell below and change `LYZ` to `MS4A1`. Which cells light up? (MS4A1 codes for CD20, the protein targeted by the cancer drug rituximab.)
2. Change the title so it says what you see.
3. Swap `geom_boxplot()` for `geom_violin()`.
4. The other markers: `GNLY`, `NKG7`, `CST3`, `CD79A`, `CD3E`, `IL7R`, `S100A8`, `FCGR3A`. Pick one and find its cell type."""),
    ("code", """# Your plot here
"""),
]


def basics_cells() -> list[dict]:
    return [md(t) if kind == "md" else code(t) for kind, t in BASICS]


def build(day: str, spec: dict) -> Path:
    body, all_scripts = [], set()
    if day == "day1":
        body.append(md("# 0. ggplot2 from zero"))
        body += basics_cells()
    for k, (title, chapters) in enumerate(spec["topics"], 1):
        cells, shown = topic_cells(chapters)
        if not any(c["cell_type"] == "code" for c in cells):
            raise SystemExit(f"{day}: topic '{title}' has no code")
        body.append(md(f"# {k}. {title}"))
        if title not in TOPIC_INTRO:
            raise SystemExit(f"{day}: no TOPIC_INTRO for '{title}'")
        body.append(md(f"> **About this plot.** {TOPIC_INTRO[title]}"))
        body += cells
        all_scripts |= shown

    figdirs = set()
    for s in sorted(all_scripts):
        figdirs |= set(re.findall(r"figures/([\w-]+)/", script_path(s).read_text()))
    pk = set()
    for s in sorted(all_scripts):
        pk |= packages(script_path(s).read_text())
    for s in SHARED:
        pk |= packages((BOOK / s).read_text())
    pk -= PREINSTALLED
    # Every day installs all of the course's own packages, used today or not
    gh = sorted(GITHUB.values())
    bioc = sorted({p for p in pk if p not in GITHUB} |
                  {d for p in GITHUB for d in GITHUB_BIOC_DEPS.get(p, [])})

    pins = "".join(
        f"\n# The book was made with {p} {v}; the newer version on Colab breaks one recipe\n"
        f"if (packageVersion(\"{p}\") != \"{v}\")\n"
        f"  install.packages(\"{u}\", repos = NULL, type = \"source\", quiet = TRUE)\n"
        for p, (v, u) in PIN.items() if p in pk)
    colab_url = f"https://colab.research.google.com/github/{REPO}/blob/{BRANCH}/colab/{day}.ipynb"
    zip_url = f"https://github.com/{REPO}/releases/download/{RELEASE}/{day}-data.zip"
    head = [
        md(f"""# {spec['title']}

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)]({colab_url})

The R companion to the course book *Biological Data, Visualised*. Every code cell
below is the book's own code, step by step; the text between them is the book's
explanation.

**All data are real, measured and published.** Nothing is simulated. Where each
dataset comes from, who produced it and what we did to it is in
`DATA-SOURCES.md` (it opens in the file browser on the left after step 2), and in
the `PROVENANCE.txt` file inside each dataset folder.

**How to use this notebook**

1. Check that the runtime is **R**: *Runtime → Change runtime type → R*.
2. Run the two setup cells below once (about 5 minutes). They install the
   packages and download today's data.
3. Then run the cells in order. Each step builds on the one before it."""),
        md("## Setup 1 · Install the packages"),
        code(f"""# Prebuilt Linux packages (fast) from Posit's package manager
options(repos = c(CRAN = "https://packagemanager.posit.co/cran/__linux__/noble/latest"),
        BioC_mirror = "https://packagemanager.posit.co/bioconductor/__linux__/noble/latest",
        HTTPUserAgent = sprintf("R/%s R (%s)", getRversion(),
          paste(getRversion(), R.version["platform"], R.version["arch"], R.version["os"])),
        Ncpus = 2)

# Two system libraries some packages need (igraph, magick)
system("apt-get install -y -qq libglpk40 'libmagick++-6.q16-9t64' > /dev/null 2>&1")

install.packages(c("BiocManager", "remotes"), quiet = TRUE)

# BH (Boost headers) 1.93, released 14 Dec 2026, breaks the build of BiocParallel,
# which DESeq2, Rsamtools and karyoploteR need. Take BH from the 10 Dec snapshot
install.packages("BH", repos = "https://packagemanager.posit.co/cran/__linux__/noble/2026-12-10", quiet = TRUE)

pkgs <- c({", ".join(json.dumps(p) for p in bioc)})
BiocManager::install(pkgs, update = FALSE, ask = FALSE, quiet = TRUE)
remotes::install_github(c({", ".join(json.dumps(g) for g in gh)}), upgrade = "never", quiet = TRUE)
# ltc colour palettes (from the slides): the GitHub version has scale_colour_ltc()
remotes::install_github("loukesio/ltc-color-palettes", upgrade = "never", quiet = TRUE)
{pins}
# Check: every package should load
ok <- sapply(c(pkgs, {", ".join(json.dumps(g.split('/')[1]) for g in gh)}, "ltc"), requireNamespace, quietly = TRUE)
if (all(ok)) cat("All", length(ok), "packages ready\\n") else cat("NOT INSTALLED:", names(ok)[!ok], "\\n")"""),
        md("## Setup 2 · Download today's data"),
        code(f"""# The data kit: real datasets, the book theme and its fonts
setwd("/content")
if (!file.exists("course/DATA-SOURCES.md")) {{
  download.file("{zip_url}", "{day}-data.zip", mode = "wb")
  unzip("{day}-data.zip", exdir = "course")
}}
setwd("/content/course")

# Make the book fonts available to every plotting device
system("mkdir -p ~/.fonts && cp assets/fonts/*.ttf ~/.fonts/ && fc-cache -f")
options(repr.plot.width = 9, repr.plot.height = 6, repr.plot.res = 150)

# Show plots on screen, at the size the book saves them. Takes the names
# of the objects a step made: ggplots and ComplexHeatmap heatmaps are drawn,
# anything else is skipped.
show_plot <- function(names, width = 9, height = 6) {{
  for (v in names) {{
    x <- get0(v, envir = globalenv())
    draw_it <- if (inherits(x, c("ggplot", "ggplot2::ggplot", "patchwork", "aplot", "gglist")))
      function() print(x)
    else if (methods::is(x, "Heatmap") || methods::is(x, "HeatmapList"))
      function() ComplexHeatmap::draw(x)
    if (is.null(draw_it)) next
    f <- tempfile(fileext = ".png")
    ragg::agg_png(f, width = width, height = height, units = "in", res = 100,
                  background = "white")
    tryCatch(draw_it(), finally = dev.off())
    IRdisplay::display_png(file = f)
  }}
}}

# Some packages measure text on an invisible PDF device, which only knows
# standard fonts: give the book fonts standard metrics there (no warnings).
# Only once per session: R refuses to register a font name twice
if (!"Asap" %in% names(pdfFonts())) {{
  pdfFonts(`Roboto Condensed` = pdfFonts()$Helvetica, `Roboto Mono` = pdfFonts()$Courier,
           Asap = pdfFonts()$Helvetica)
  postscriptFonts(`Roboto Condensed` = postscriptFonts()$Helvetica,
                  `Roboto Mono` = postscriptFonts()$Courier, Asap = postscriptFonts()$Helvetica)
}}
# The book saves each figure into a folder per chapter
for (d in c({", ".join(json.dumps("figures/" + d) for d in sorted(figdirs))}))
  dir.create(d, recursive = TRUE, showWarnings = FALSE)
cat(readLines("DATA-SOURCES.md", n = 12), sep = "\\n")"""),
    ]
    # Where the data lives, and how to add your own (after Setup 2, every day)
    head.append(md(f"""## Where your data lives

Setup 2 unzipped today's data into the folder `/content/course`, and every cell below reads from there. Open it in the **folder icon** on the left.

- `data/<dataset>/`: one folder per dataset, each with a `PROVENANCE.txt` that says exactly where the files came from. `derived/` holds the tables the plots read; some datasets also keep a `source/` folder with what we downloaded.
- `DATA-SOURCES.md`: the paper, the accession and what we did, for every dataset.

**Your own data.** Drag a file (CSV, TSV) onto the folder panel; it lands in `/content`, so read it with its full path, e.g. `read.csv("/content/my-data.csv")`. Colab deletes uploaded files when the session ends: keep your copy.

**Take it home.** The same folder as one zip: [{day}-data.zip]({zip_url}). Unzip it and set that folder as your working directory in RStudio (skip the Colab-only `setwd()` lines): the data paths in this notebook then work unchanged."""))
    head.append(code("""# Today's datasets: one folder each
list.files("data")

# Inside one of them
list.files(file.path("data", list.files("data")[1]), recursive = TRUE)"""))
    if day == "day3":
        head.append(md("Download the bird tree directly from the authors' archive "
                       "(it is not redistributed by this course; see `DATA-SOURCES.md`)."))
        head.append(code(BIRDS))
    for old, new in MD_REPLACE.items():
        hit = [c for c in body if c["cell_type"] == "markdown" and old in "".join(c["source"])]
        for c in hit:
            c["source"] = "".join(c["source"]).replace(old, new).splitlines(True)
        MD_FOUND[old] = MD_FOUND.get(old, 0) + len(hit)
    add_plot_intros(day, body)
    body = add_teach(body)
    nb = {"cells": head + body,
          "metadata": {"kernelspec": {"name": "ir", "display_name": "R", "language": "R"},
                       "language_info": {"name": "R"},
                       "colab": {"provenance": [], "toc_visible": True}},
          "nbformat": 4, "nbformat_minor": 0}
    out = COLAB / f"{day}.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
    n_code = sum(c["cell_type"] == "code" for c in nb["cells"])
    print(f"{out.relative_to(ROOT)}: {len(nb['cells'])} cells ({n_code} code), "
          f"{len(bioc)} BiocManager + {len(gh)} GitHub packages")
    return out


BIRDS = """# Stiller et al. 2024, Nature: four files from the authors' data repository
base <- "https://sid.erda.dk/share_redirect/ENhZODU9YE"
dest <- "data/tree-of-life-birds/source"
dir.create(dest, recursive = TRUE, showWarnings = FALSE)
files <- c("04_timetree/main_alternative_mod.tre",
           "07_scripts_figures/Fig1/annotations.txt",
           "07_scripts_figures/Fig1/collapsed.tre",
           "07_scripts_figures/Fig1/fossil_list.txt")
for (f in files) {
  to <- file.path(dest, basename(f))
  if (!file.exists(to)) download.file(paste0(base, "/", f), to, mode = "wb", quiet = TRUE)
}
list.files(dest)"""


if __name__ == "__main__":
    for day, spec in DAYS.items():
        build(day, spec)
    missing = [old for old in MD_REPLACE if not MD_FOUND.get(old)]
    if missing:
        raise SystemExit(f"MD_REPLACE text not found: {missing}")
    if set(TEACH) - TEACH_USED:
        raise SystemExit(f"TEACH headings not found: {sorted(set(TEACH) - TEACH_USED)}")
    unused = sorted(set(PLOT_INTRO) - INTRO_USED)
    if unused:
        raise SystemExit(f"PLOT_INTRO headings not found: {unused}")
