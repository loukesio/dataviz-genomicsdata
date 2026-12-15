# %% problem
library(gprofiler2)

# The two species' own gene and protein IDs: g:Profiler does not know them
gconvert(c("BORSAIPOL_LOCUS11313", "CAL8286981.1"), organism = "gmorhua")
gconvert(c("GBIM_03515", "GLG92246.1"), organism = "dmelanogaster")

# And the genome annotation gives most proteins no name at all
head(grep(">", readLines("annotation/cod-demo-proteins.faa"), value = TRUE), 3)

# %% table
# The bridge, made once for every gene: each protein compared with all of
# Swiss-Prot (DIAMOND), keeping its best hit overall, in human, and in the
# closest model organism (zebrafish for the cod, Drosophila for the cricket)
cod     <- read.csv("annotation/cod-swissprot-annotation.csv", na.strings = "")
cricket <- read.csv("annotation/cricket-swissprot-annotation.csv", na.strings = "")
names(cod)

# How many genes found a match?
cover <- function(a) c(genes = nrow(a),
                       any_hit = sum(!is.na(a$best_uniprot)),
                       human = sum(!is.na(a$human_ensembl)),
                       model = sum(!is.na(a$model_ensembl)))
rbind(polar_cod = cover(cod), cricket = cover(cricket))

# %% gconvert
# g:Convert itself: Swiss-Prot accessions in, Ensembl genes, symbols and
# descriptions out. Here the human matches of four polar cod genes
genes <- c("BORSAIPOL_LOCUS11313", "BORSAIPOL_LOCUS13302",
           "BORSAIPOL_LOCUS14048", "BORSAIPOL_LOCUS11316")
acc <- cod$human_uniprot[match(genes, cod$gene_id)]
acc
# mthreshold = 1: one Ensembl gene per accession; filter_na: drop empty matches
gconvert(acc, organism = "hsapiens", target = "ENSG",
         mthreshold = 1, filter_na = TRUE)[, c("input", "target", "name", "description")]

# The same for cricket genes, through their Drosophila matches
acc <- cricket$model_uniprot[match(c("GBIM_03515", "GBIM_04419", "GBIM_06140"),
                                   cricket$gene_id)]
gconvert(acc, organism = "dmelanogaster", target = "ENSG",
         mthreshold = 1, filter_na = TRUE)[, c("input", "target", "name", "description")]

# %% annotate
# Annotate any list of your genes: one row per gene, with the match and how
# good it is (identity %, share of your protein covered)
annotate_genes <- function(my_genes, table) {
  cols <- c("gene_id", "best_name", "best_species", "best_pident", "best_qcov",
            "human_symbol", "human_description", "model_symbol")
  out <- table[match(my_genes, table$gene_id), cols]
  out$gene_id <- my_genes            # genes not in the table stay, with NA
  out
}
annotate_genes(c("BORSAIPOL_LOCUS11313", "BORSAIPOL_LOCUS00001", "BORSAIPOL_LOCUS13302"), cod)

# %% gost
# Enrichment with g:GOSt, through the human genes. A test we know the answer
# to: polar cod genes whose best human match is a heat-shock protein or a
# DNAJ co-chaperone should come back as protein folding.
known <- cod$gene_id[grepl("^(HSP|DNAJ)", cod$human_symbol)]
length(known)
query <- unique(na.omit(cod$human_ensembl[cod$gene_id %in% known]))

# Background: every human gene that some polar cod gene matched. Genes with
# no match could never appear in your list, so they must not count.
background <- unique(na.omit(cod$human_ensembl))

res <- gost(query, organism = "hsapiens", custom_bg = background,
            domain_scope = "custom", sources = c("GO:BP", "GO:MF", "KEGG", "REAC"))
head(res$result[order(res$result$p_value), c("source", "term_name", "intersection_size", "p_value")], 8)

# %% plot
library(ggplot2)
top <- res$result[order(res$result$p_value), ][1:12, ]
top$term_name <- factor(top$term_name, rev(top$term_name))
p <- ggplot(top, aes(-log10(p_value), term_name, colour = source)) +
  geom_segment(aes(x = 0, xend = -log10(p_value), yend = term_name), linewidth = 0.6) +
  geom_point(aes(size = intersection_size)) +
  scale_size_area(max_size = 6, name = "Genes") +
  labs(x = "-log10 adjusted p (g:SCS)", y = NULL, colour = "Source",
       title = "Polar cod chaperones, through their human matches",
       subtitle = paste(length(query), "human genes against a background of",
                        format(length(background), big.mark = ","))) +
  theme_minimal(base_size = 12) +
  theme(plot.title.position = "plot")   # title starts at the left edge
p
ggsave("cod-chaperones-gost.png", p, width = 9, height = 5, dpi = 150, bg = "white")

# %% cricket
# The cricket through Drosophila: genes whose fly match is a ribosomal protein
known <- cricket$gene_id[grepl("^Rp[LS][0-9]", cricket$model_symbol)]
query <- unique(na.omit(cricket$model_ensembl[cricket$gene_id %in% known]))
background <- unique(na.omit(cricket$model_ensembl))
res_fly <- gost(query, organism = "dmelanogaster", custom_bg = background,
                domain_scope = "custom", sources = c("GO:BP", "GO:CC", "KEGG", "REAC"))
head(res_fly$result[order(res_fly$result$p_value), c("source", "term_name", "intersection_size", "p_value")], 8)
