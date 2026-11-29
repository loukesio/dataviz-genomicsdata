# Run from the course folder: Rscript colab/recipes/coverage.R
options(device=function(...) ragg::agg_png(tempfile(fileext=".png"),
        width=11, height=6, units="in", res=150))
# %% prepare
# Load packages and the book theme
library(ggplot2)
library(patchwork)
library(gggenes)
source("scripts/shared/theme.R")

# Mean read depth in 1-kb windows along the whole SBW25 genome:
# all reads, and only reads placed uniquely (mapping quality >= 20)
D <- "data/coverage-sbw25/derived/"
cov <- read.csv(paste0(D, "coverage-1kb.csv"))
cov$mid <- (cov$start + cov$end) / 2
summary(cov$mean_depth)

# The annotated genes, and where the rRNA genes are
features <- read.csv(paste0(D, "features.csv"))
rrna <- subset(features, type == "rRNA")
genome_length <- max(cov$end)

# %% genome
# Depth along the genome, with a smooth trend
genome <- ggplot(cov, aes(mid / 1e6, mean_depth)) +
  geom_point(size = 0.5, alpha = 0.35, colour = theme_values$other) +
  geom_smooth(method = "loess", span = 0.3, se = FALSE,
              colour = theme_values$lower, linewidth = 1.1) +
  geom_rug(data = rrna, aes(x = start / 1e6), inherit.aes = FALSE,
           sides = "b", colour = theme_values$higher, length = unit(3, "mm")) +
  annotate("text", x = 0.1, y = 52, label = "origin (dnaA)", hjust = 0,
           colour = theme_values$muted) +
  annotate("text", x = genome_length / 2e6, y = 52, label = "terminus side",
           colour = theme_values$muted) +
  scale_x_continuous(breaks = 0:7, expand = c(0.01, 0)) +
  coord_cartesian(ylim = c(0, 55)) +
  labs(x = "Position on the chromosome (Mb)", y = "Mean read depth (1-kb windows)",
       title = "More DNA near the origin of replication",
       subtitle = "Pseudomonas fluorescens SBW25 · Illumina resequencing · SRR5053834") +
  theme_book(grid = "y")
genome

# %% unique
# Compare all reads with uniquely placed reads, window by window
dips <- subset(cov, unique_depth < 0.5 * mean_depth)
nrow(dips)
genome +
  geom_point(data = dips, aes(y = unique_depth), colour = theme_values$higher,
             size = 1.6) +
  labs(title = "Where unique reads vanish: repeated DNA, such as the rRNA operons",
       subtitle = paste("Magenta: windows where uniquely mapped depth is below half the total;",
                        "ticks: annotated rRNA genes"))

# %% zoom
# Zoom in on the first rRNA operon, base by base
zoom <- read.csv(paste0(D, "zoom-rrn1-per-base.csv"))
long <- rbind(data.frame(pos = zoom$position, depth = zoom$depth, reads = "All reads"),
              data.frame(pos = zoom$position, depth = zoom$unique_depth,
                         reads = "Uniquely placed reads"))
depth <- ggplot(long, aes(pos / 1000, depth, fill = reads)) +
  geom_area(position = "identity", alpha = 0.8) +
  scale_fill_manual(values = c("All reads" = "#D6D3D8",
                               "Uniquely placed reads" = theme_values$lower),
                    name = NULL) +
  scale_x_continuous(limits = c(110, 135), expand = c(0, 0)) +
  labs(x = NULL, y = "Read depth") +
  theme_book(grid = "y", legend = "top") +
  theme(axis.text.x = element_blank(), axis.ticks.x = element_blank())

# Genes in the same window, rRNA genes in magenta
win <- subset(features, end > 110000 & start < 135000 & type %in% c("CDS", "rRNA", "tRNA"))
win$label <- ifelse(win$type == "rRNA", sub(" ribosomal RNA", "", win$product), "")
win$kind <- ifelse(win$type == "rRNA", "rRNA", ifelse(win$type == "tRNA", "tRNA", "protein-coding"))
genes <- ggplot(win, aes(xmin = start / 1000, xmax = end / 1000, y = "genes",
                         forward = strand == "+", fill = kind)) +
  geom_gene_arrow(arrowhead_height = unit(4, "mm"), arrow_body_height = unit(3, "mm"),
                  colour = "white", linewidth = 0.2) +
  geom_text(aes(x = (start + end) / 2000, label = label), y = 1.5, size = 3.6,
            check_overlap = TRUE) +
  scale_fill_manual(values = c("rRNA" = theme_values$higher, "tRNA" = theme_values$accent,
                               "protein-coding" = theme_values$other), name = NULL) +
  scale_x_continuous(limits = c(110, 135), expand = c(0, 0)) +
  labs(x = "Position (kb)", y = NULL) +
  theme(axis.text.y = element_blank(), axis.ticks.y = element_blank(),
        axis.line.y = element_blank(), legend.position = "bottom")
depth / genes + plot_layout(heights = c(3, 1))

# %% export
# Save the zoom with a reading guide
guide <- paste(
  "Reads from one Illumina run aligned to the SBW25 reference with bowtie2.",
  "Grey: depth from all reads. Blue: only reads with mapping quality 20 or more,",
  "i.e. placed in one place with confidence. Over the rRNA operon the grey",
  "stays normal but the blue drops to zero: SBW25 has five near-identical copies",
  "of this operon, so a read from it fits all five equally well.",
  "Zero unique coverage here does not mean the DNA is missing.")
fig <- depth / genes + plot_layout(heights = c(3, 1)) +
  plot_annotation(title = "Repeats hide from unique reads",
                  subtitle = "First rRNA operon (16S-23S-5S) · 110-135 kb · SBW25",
                  caption = guide)
dir.create("figures/coverage", recursive = TRUE, showWarnings = FALSE)
ggsave("figures/coverage/rrn-zoom-r.png", fig, width = 11, height = 7,
       dpi = 220, device = ragg::agg_png, bg = "white")
fig
