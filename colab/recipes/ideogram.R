# Run from the course folder: Rscript colab/recipes/ideogram.R
options(device=function(...) ragg::agg_png(tempfile(fileext=".png"),
        width=11, height=7, units="in", res=150))
# %% prepare
# Load karyoploteR and the book theme
library(karyoploteR)
source("scripts/shared/theme.R")

# UCSC cytogenetic bands for GRCh38: one row per band, with its stain
cyto <- read.table(gzfile("data/ideogram-hg38/source/hg38.cytoBand.txt.gz"), sep = "\t",
                   col.names = c("chr", "start", "end", "name", "gieStain"))
chroms <- paste0("chr", c(1:22, "X", "Y"))
cyto <- subset(cyto, chr %in% chroms)
head(cyto)

# The genome: each chromosome from 1 to its length
sizes <- read.table("data/ideogram-hg38/source/hg38.chrom.sizes",
                    col.names = c("chr", "length"))
sizes <- sizes[match(chroms, sizes$chr), ]
genome <- toGRanges(data.frame(chr = sizes$chr, start = 1, end = sizes$length))
bands <- toGRanges(cyto)

# The 88 lead SNPs of the BMI GWAS (Day 2), on the same genome build
leads <- read.csv("data/gwas-bmi-locke2015/derived/lead-snps.csv")
leads$chr <- paste0("chr", leads$chr)
named <- data.frame(snp = c("rs1421085", "rs6567160", "rs13021737",
                            "rs13130484", "rs543874", "rs943005"),
                    gene = c("FTO", "MC4R", "TMEM18", "GNPDA2", "SEC16B", "TFAP2B"))
named <- merge(named, leads, by = "snp")

# karyoploteR draws with base graphics. One helper draws the empty
# karyotype in the book font, with room at the top for a title
pp <- getDefaultPlotParams(plot.type = 1)
pp$topmargin <- 800
pp$data1height <- 260
draw_karyotype <- function(title, subtitle) {
  par(family = theme_values$font)
  kp <- plotKaryotype(genome = genome, cytobands = bands, chromosomes = chroms,
                      plot.type = 1, plot.params = pp, cex = 0.9)
  # Title and subtitle at fixed places on the page (ndc: 0-1 page units)
  text(grconvertX(0.03, "ndc", "user"), grconvertY(0.975, "ndc", "user"),
       title, adj = c(0, 1), font = 2, cex = 1.4, xpd = NA)
  text(grconvertX(0.03, "ndc", "user"), grconvertY(0.94, "ndc", "user"),
       subtitle, adj = c(0, 1), cex = 0.9, col = theme_values$muted, xpd = NA)
  kp
}

# %% karyotype
# Every chromosome as an ideogram: dark bands are Giemsa-positive, red is
# the centromere
kp <- draw_karyotype("The human genome, chromosome by chromosome",
                     "GRCh38 · Giemsa bands from UCSC · red = centromere")

# %% snps
# Redraw, then mark every lead SNP above its chromosome, and name six loci
kp <- draw_karyotype("88 places in the genome associated with body-mass index",
                     "Lead SNPs of the GIANT BMI GWAS (Locke et al. 2015) · GRCh38")
kpPoints(kp, chr = leads$chr, x = leads$pos, y = 0.15,
         col = theme_values$higher, pch = 16, cex = 0.8)
kpPlotMarkers(kp, chr = named$chr, x = named$pos, labels = named$gene,
              text.orientation = "horizontal", r0 = 0.25, r1 = 0.75,
              marker.parts = c(0.3, 0.55, 0.15), cex = 0.75,
              label.color = theme_values$ink, line.color = theme_values$muted)
table(factor(leads$chr, levels = chroms))

# %% density
# Gene-poor and gene-rich: count GENCODE protein-coding genes in 1-Mb windows
# (from the Day 1 peak data) and plot their density above each chromosome
tss <- read.csv("data/peaks-encode-gm12878/derived/tss-protein-coding.csv.gz")
genes <- toGRanges(data.frame(chr = tss$chrom, start = tss$tss, end = tss$tss))
kp <- draw_karyotype("Genes cluster in the light (Giemsa-negative) bands",
                     "Protein-coding genes (GENCODE v50) per 1-Mb window")
kpPlotDensity(kp, data = genes, window.size = 1e6, col = theme_values$accent,
              border = NA, r0 = 0, r1 = 0.9)

# %% export
# Save the SNP ideogram as a PNG file
ragg::agg_png("figures/ideogram-r.png", width = 11, height = 9, units = "in",
              res = 200, background = "white")
kp <- draw_karyotype("88 places in the genome associated with body-mass index",
                     "Lead SNPs of the GIANT BMI GWAS (Locke et al. 2015) · GRCh38")
kpPoints(kp, chr = leads$chr, x = leads$pos, y = 0.15,
         col = theme_values$higher, pch = 16, cex = 0.8)
kpPlotMarkers(kp, chr = named$chr, x = named$pos, labels = named$gene,
              text.orientation = "horizontal", r0 = 0.25, r1 = 0.75,
              marker.parts = c(0.3, 0.55, 0.15), cex = 0.75,
              label.color = theme_values$ink, line.color = theme_values$muted)
invisible(dev.off())
