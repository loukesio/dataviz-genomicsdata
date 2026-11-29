# Run from the course folder: Rscript colab/recipes/pangenome-genes.R
options(device=function(...) ragg::agg_png(tempfile(fileext=".png"),
        width=11, height=6.5, units="in", res=150))
# %% prepare
# Load packages and the book theme
library(ggplot2)
library(ComplexHeatmap)
source("scripts/shared/theme.R")

# Panaroo's gene presence/absence table: one row per gene family,
# one column per genome; 1 = the genome has a gene of that family
D <- "data/pangenome-pseudomonas/derived/"
pa <- read.delim(gzfile(paste0(D, "gene-presence-absence.Rtab.gz")),
                 row.names = 1, check.names = FALSE)
pa <- as.matrix(pa)
dim(pa)

# Short species names for the 27 genomes
genomes <- read.csv(paste0(D, "genomes.csv"))
genomes$short <- sub("^Pseudomonas ", "P. ", sub(" subsp\\..*| RE\\*.*| CHA0", "", genomes$species))
colnames(pa) <- genomes$short[match(colnames(pa), genomes$accession)]

# In how many genomes is each gene family found?
n_genomes <- rowSums(pa)

# %% classes
# Core, shell and cloud: Panaroo's usual cut-offs on that count
k <- ncol(pa)
class <- cut(n_genomes / k, breaks = c(0, 0.15, 0.95, 0.99, 1),
             labels = c("Cloud", "Shell", "Soft core", "Core"), include.lowest = TRUE)
table(class)

class_col <- c(Cloud = "#C9C5CC", Shell = theme_values$accent,
               "Soft core" = "#7FA9C9", Core = theme_values$lower)
ggplot(data.frame(n = n_genomes, class = class), aes(n, fill = class)) +
  geom_bar(width = 0.85) +
  scale_fill_manual(values = class_col, name = NULL) +
  scale_x_continuous(breaks = c(1, 5, 10, 15, 20, 25, 27)) +
  scale_y_continuous(labels = scales::label_comma()) +
  labs(x = "Number of genomes that carry the gene family (of 27)",
       y = "Gene families",
       title = "Most gene families are rare; a solid core is shared by all",
       subtitle = sprintf("%s gene families in 27 species of the Pseudomonas fluorescens group · Panaroo",
                          format(nrow(pa), big.mark = ","))) +
  theme_book(grid = "y", legend = "top")

# %% accumulation
# Add genomes one at a time, in 100 random orders: how many families
# have we seen in total (pangenome), and how many are in all of them (core)?
set.seed(2026)
curves <- do.call(rbind, lapply(1:100, function(r) {
  ord <- sample(k)
  seen <- rep(FALSE, nrow(pa)); in_all <- rep(TRUE, nrow(pa))
  do.call(rbind, lapply(seq_len(k), function(i) {
    seen <<- seen | pa[, ord[i]] == 1
    in_all <<- in_all & pa[, ord[i]] == 1
    data.frame(run = r, genomes = i, Pangenome = sum(seen), Core = sum(in_all))
  }))
}))
long <- rbind(data.frame(curves[c("run", "genomes")], set = "Pangenome", families = curves$Pangenome),
              data.frame(curves[c("run", "genomes")], set = "Core", families = curves$Core))
summ <- aggregate(families ~ genomes + set, long, function(x) c(mid = median(x), lo = min(x), hi = max(x)))
summ <- do.call(data.frame, summ)
ggplot(summ, aes(genomes, families.mid, colour = set, fill = set)) +
  geom_ribbon(aes(ymin = families.lo, ymax = families.hi), alpha = 0.2, colour = NA) +
  geom_line(linewidth = 1) +
  scale_colour_manual(values = c(Pangenome = theme_values$higher, Core = theme_values$lower), name = NULL) +
  scale_fill_manual(values = c(Pangenome = theme_values$higher, Core = theme_values$lower), name = NULL) +
  scale_y_continuous(labels = scales::label_comma()) +
  labs(x = "Genomes added", y = "Gene families",
       title = "Every new species brings new genes; the core keeps shrinking",
       subtitle = "Median and range over 100 random orders of the 27 genomes") +
  theme_book(grid = "y", legend = "top")

# %% heatmap
# Which genome has which gene? Families found in 2 to 25 genomes (not the
# core, not the single-genome cloud),
# genomes clustered by the genes they share (Jaccard distance)
shell <- pa[n_genomes >= 2 & n_genomes <= 25, ]
jac <- dist(t(shell), method = "binary")
ht <- Heatmap(t(shell), name = "Gene", col = c("0" = "white", "1" = theme_values$accent),
              cluster_rows = hclust(jac, "average"), cluster_columns = TRUE,
              clustering_distance_columns = "binary", show_column_dend = FALSE,
              show_column_names = FALSE, use_raster = TRUE, raster_quality = 2,
              row_names_gp = gpar(fontfamily = theme_values$font, fontsize = 10, fontface = "italic"),
              column_title = sprintf("%s gene families found in 2 to 25 of the 27 genomes",
                                     format(nrow(shell), big.mark = ",")),
              column_title_gp = gpar(fontfamily = theme_values$font, fontsize = 13, fontface = "bold"),
              heatmap_legend_param = list(at = 0:1, labels = c("absent", "present"),
                                          labels_gp = gpar(fontfamily = theme_values$font),
                                          title_gp = gpar(fontfamily = theme_values$font, fontface = "bold")))
draw(ht)

# %% export
# Save the presence/absence heatmap
dir.create("figures/pangenome", recursive = TRUE, showWarnings = FALSE)
ragg::agg_png("figures/pangenome/presence-absence-r.png", width = 12, height = 7,
              units = "in", res = 200, background = "white")
draw(ht, column_title = "Which species has which gene: the variable part of the Pseudomonas pangenome",
     column_title_gp = gpar(fontfamily = theme_values$font, fontsize = 15, fontface = "bold"))
invisible(dev.off())
