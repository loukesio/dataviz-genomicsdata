# Run from the course folder: Rscript colab/recipes/peaks-profile.R
options(device=function(...) ragg::agg_png(tempfile(fileext=".png"),
        width=10, height=6, units="in", res=150))
# %% prepare
# Load packages and the book theme
library(ggplot2)
library(ComplexHeatmap)
library(GenomicRanges)
source("scripts/shared/theme.R")

# Fold change in 100-bp bins from -3 kb to +3 kb around every gene start
D <- "data/peaks-encode-gm12878/derived/"
prof <- read.csv(paste0(D, "tss-profile.csv.gz"), check.names = FALSE)
bins <- as.numeric(names(prof)[-(1:2)])
dim(prof)

# One matrix per mark, rows in the same gene order
m <- lapply(split(prof, prof$mark), function(d) {
  x <- as.matrix(d[, -(1:2)]); rownames(x) <- d$gene; x
})
mark_col <- c(CTCF = theme_values$lower, H3K4me3 = theme_values$higher)

# %% average
# The average profile: mean signal in each bin, over all genes
avg <- do.call(rbind, lapply(names(m), function(k)
  data.frame(mark = k, pos = bins, mean = colMeans(m[[k]]))))
ggplot(avg, aes(pos / 1000, mean, colour = mark)) +
  geom_vline(xintercept = 0, linetype = "dashed", colour = theme_values$muted) +
  geom_line(linewidth = 1) +
  scale_colour_manual(values = mark_col, name = NULL) +
  labs(x = "Distance from the gene start (kb; + is downstream)",
       y = "Mean fold change over input",
       title = "Both marks peak at gene starts, on average",
       subtitle = sprintf("%s protein-coding genes · GM12878 · ENCODE",
                          format(nrow(m[[1]]), big.mark = ","))) +
  theme_book(grid = "y", legend = "top")

# %% heatmap
# Every gene as a row, sorted by its H3K4me3 signal at the start
order_by <- order(rowMeans(m$H3K4me3[, abs(bins) <= 1000]), decreasing = TRUE)
labs_at <- ifelse(bins == -2950, "-3", ifelse(bins == 50, "0",
                  ifelse(bins == 2950, "+3", "")))
font <- gpar(fontfamily = theme_values$font)
heat <- function(k) {
  col <- circlize::colorRamp2(c(0, 2, 8), c("white", "#EDE6EE", mark_col[[k]]))
  Heatmap(m[[k]][order_by, ], name = k, col = col,
          cluster_rows = FALSE, cluster_columns = FALSE,
          show_row_names = FALSE, column_labels = labs_at,
          column_names_rot = 0, column_names_centered = TRUE,
          column_names_gp = gpar(fontfamily = theme_values$font, fontsize = 11),
          use_raster = TRUE, raster_quality = 2,
          column_title = k,
          column_title_gp = gpar(fontfamily = theme_values$font, fontface = "bold"),
          heatmap_legend_param = list(title = paste(k, "fold change", sep = "\n"),
                                      title_gp = gpar(fontfamily = theme_values$font, fontface = "bold"),
                                      labels_gp = font))
}
ht <- heat("H3K4me3") + heat("CTCF")
draw(ht, column_title = "One row per gene (kb from its start), sorted by H3K4me3",
     ht_gap = unit(8, "mm"),
     column_title_gp = gpar(fontfamily = theme_values$font, fontsize = 16, fontface = "bold"),
     padding = unit(c(2, 6, 2, 6), "mm"))

# %% distance
# How far is each peak from the nearest gene start?
tss <- read.csv(paste0(D, "tss-protein-coding.csv.gz"))
tss_gr <- GRanges(tss$chrom, IRanges(tss$tss, width = 1))
dist <- do.call(rbind, lapply(c(ctcf = "CTCF", h3k4me3 = "H3K4me3"), function(k) {
  p <- read.csv(paste0(D, tolower(k), "-peaks.csv.gz"))
  summit <- GRanges(p$chrom, IRanges(p$start + p$summit_offset + 1, width = 1))
  d <- mcols(distanceToNearest(summit, tss_gr))$distance
  data.frame(mark = k, distance = d)
}))
near <- tapply(dist$distance <= 1000, dist$mark, mean)
med <- round(tapply(dist$distance, dist$mark, median))
rbind(within_1kb_percent = round(100 * near, 1), median_bp = med)

dist_plot <- ggplot(dist, aes(distance + 1, fill = mark)) +
  geom_histogram(bins = 60, colour = "white", linewidth = 0.1) +
  geom_vline(xintercept = 1000, linetype = "dashed", colour = theme_values$muted) +
  facet_wrap(~ mark, ncol = 1, scales = "free_y") +
  scale_x_log10(labels = scales::label_number(scale_cut = scales::cut_short_scale())) +
  scale_fill_manual(values = mark_col, guide = "none") +
  labs(x = "Distance from the peak summit to the nearest gene start (bp, log scale)",
       y = "Peaks",
       title = "H3K4me3 peaks lie much closer to gene starts than CTCF peaks",
       subtitle = sprintf(paste("Median distance: H3K4me3 %s bp, CTCF %s bp ·",
                                "within 1 kb: %.0f%% vs %.0f%%"),
                          format(med[["H3K4me3"]], big.mark = ","),
                          format(med[["CTCF"]], big.mark = ","),
                          100 * near[["H3K4me3"]], 100 * near[["CTCF"]])) +
  theme_book(grid = "y")
dist_plot

# %% export
# Save the distance plot with a reading guide
guide <- paste(
  "Each peak is one region ENCODE called as enriched over the input control.",
  "The summit is the single base with most reads. Distance is to the start of",
  "the nearest protein-coding gene (GENCODE v50); the dashed line marks 1 kb.",
  "The x axis is logarithmic: each step to the right is ten times farther.",
  "Only protein-coding genes are counted, so peaks at non-coding RNA",
  "promoters look 'far' here.")
dir.create("figures/peaks", recursive = TRUE, showWarnings = FALSE)
ggsave("figures/peaks/distance-r.png", dist_plot + labs(caption = guide),
       width = 10, height = 7, dpi = 220, device = ragg::agg_png, bg = "white")
