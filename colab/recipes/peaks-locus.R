# Run from the course folder: Rscript colab/recipes/peaks-locus.R
options(device=function(...) ragg::agg_png(tempfile(fileext=".png"),
        width=11, height=7, units="in", res=150))
# %% prepare
# Load packages and the book theme
library(ggplot2)
library(patchwork)
source("scripts/shared/theme.R")

# Signal in 50-bp bins over 200 kb around CD19, for two ChIP-seq marks
D <- "data/peaks-encode-gm12878/derived/"
signal <- read.csv(paste0(D, "locus-signal.csv.gz"))
signal$mid <- (signal$start + signal$end) / 2
locus <- range(signal$start, signal$end)

# The peaks ENCODE called in the same window
read_peaks <- function(file, mark) {
  p <- read.csv(paste0(D, file))
  p <- subset(p, chrom == "chr16" & end > locus[1] & start < locus[2])
  p$mark <- mark
  p
}
peaks <- rbind(read_peaks("ctcf-peaks.csv.gz", "CTCF"),
               read_peaks("h3k4me3-peaks.csv.gz", "H3K4me3"))
table(peaks$mark)

# Genes and exons in the window
genes <- read.csv(paste0(D, "locus-genes.csv"))

# One colour per mark, and an x axis in megabases
mark_col <- c(CTCF = theme_values$lower, H3K4me3 = theme_values$higher)
mb <- scale_x_continuous(limits = locus, expand = c(0, 0),
                         labels = function(x) sprintf("%.2f", x / 1e6))

# %% tracks
# One signal track per mark, with the called peaks as bars underneath
tracks <- ggplot(signal, aes(mid, fold_change)) +
  geom_area(aes(fill = mark), alpha = 0.85) +
  geom_rect(data = peaks, aes(xmin = start, xmax = end, fill = mark),
            ymin = -6, ymax = -2, inherit.aes = FALSE) +
  facet_grid(mark ~ ., scales = "free_y", switch = "y") +
  scale_fill_manual(values = mark_col, guide = "none") + mb +
  labs(x = NULL, y = "Fold change over input") +
  theme(strip.placement = "outside",
        strip.text.y.left = element_text(angle = 0, face = "bold"),
        axis.text.x = element_blank(), axis.ticks.x = element_blank())
tracks

# %% genes
# Genes as lines with their exons as boxes, names above
exons <- subset(genes, feature == "exon")
gene_rows <- subset(genes, feature == "gene")
gene_rows$row <- rep(c(1, 2), length.out = nrow(gene_rows))
exons$row <- gene_rows$row[match(exons$gene, gene_rows$gene)]
model <- ggplot() +
  geom_segment(data = gene_rows, aes(x = pmax(start, locus[1]),
               xend = pmin(end, locus[2]), y = row, yend = row),
               colour = theme_values$muted, linewidth = 0.5) +
  geom_rect(data = exons, aes(xmin = start, xmax = end,
            ymin = row - 0.18, ymax = row + 0.18),
            fill = theme_values$ink) +
  geom_text(data = gene_rows,
            aes(x = (pmax(start, locus[1]) + pmin(end, locus[2])) / 2,
                y = row + 0.45, label = paste(gene, ifelse(strand == "+", "→", "←"))),
            size = 3.6, colour = theme_values$ink) +
  mb + scale_y_continuous(limits = c(0.5, 2.7)) +
  labs(x = "Position on chromosome 16 (Mb, GRCh38)", y = NULL) +
  theme(axis.text.y = element_blank(), axis.ticks.y = element_blank(),
        axis.line.y = element_blank())
model

# %% export
# Stack the tracks over the genes, add a reading guide and save
n_ctcf <- sum(peaks$mark == "CTCF"); n_k4 <- sum(peaks$mark == "H3K4me3")
guide <- paste(
  "Each track is ChIP-seq signal in GM12878 B-lymphoblastoid cells (ENCODE),",
  "as fold enrichment over the input control, in 50-bp bins.",
  sprintf("Bars under a track are the peaks ENCODE called: %d CTCF, %d H3K4me3.", n_ctcf, n_k4),
  "H3K4me3 marks active promoters, so it sits on gene starts; CTCF binds",
  "short motifs, often between genes, and gives narrow, tall peaks.",
  "Each track has its own y scale. Arrows show the direction of transcription.")
fig <- tracks / model + plot_layout(heights = c(3, 1.2)) +
  plot_annotation(title = "Two marks, two patterns: promoters and insulators",
                  subtitle = "200 kb around CD19 · chr16 · GM12878 · ENCODE",
                  caption = guide)
fig
dir.create("figures/peaks", recursive = TRUE, showWarnings = FALSE)
ggsave("figures/peaks/locus-r.png", fig, width = 11, height = 7.5, dpi = 220,
       device = ragg::agg_png, bg = "white")
