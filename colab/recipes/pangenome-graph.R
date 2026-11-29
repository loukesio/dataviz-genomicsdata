# Run from the course folder: Rscript colab/recipes/pangenome-graph.R
options(device=function(...) ragg::agg_png(tempfile(fileext=".png"),
        width=11, height=7, units="in", res=150))
# %% prepare
# Load packages and the book theme
library(ggplot2)
source("scripts/shared/theme.R")

# A GFA file is plain text, one record per line:
#   S = a node (a piece of sequence), L = a link between two nodes,
#   P = a path: one haplotype's walk through the nodes, in order
gfa <- readLines("data/pangenome-graphs-human/source/chr6.C4.gfa")
table(substr(gfa, 1, 1))

# Nodes: id and sequence length, laid end to end in the graph's order
S <- strsplit(gfa[startsWith(gfa, "S\t")], "\t")
nodes <- data.frame(id = as.integer(sapply(S, `[`, 2)),
                    length = nchar(sapply(S, `[`, 3)))
nodes$end <- cumsum(nodes$length)
nodes$start <- nodes$end - nodes$length

# Paths: the haplotype name and the node ids it walks through
P <- strsplit(gfa[startsWith(gfa, "P\t")], "\t")
paths <- setNames(lapply(P, function(p) as.integer(gsub("[+-]", "", strsplit(p[3], ",")[[1]]))),
                  sapply(P, `[`, 2))
length(paths)
head(names(paths), 4)

# %% depth
# How many times does each haplotype pass through each node?
# 1 = once (one copy); 2 = twice (the sequence is duplicated in it)
visits <- do.call(rbind, lapply(names(paths), function(h) {
  n <- tabulate(paths[[h]], nbins = nrow(nodes))
  data.frame(path = h, id = which(n > 0), visits = n[n > 0])
}))
visits <- merge(visits, nodes, by = "id")
visits$sample <- sub("#.*", "", visits$path)
table(visits$visits)

# Order haplotypes by how much sequence they contain
size <- tapply(visits$length * visits$visits, visits$path, sum)
visits$path <- factor(visits$path, levels = names(sort(size)))
depth_col <- c("1" = "#C9C5CC", "2" = theme_values$lower, "3" = theme_values$higher,
               "4" = "#D9A23A")
ggplot(visits, aes(xmin = start / 1000, xmax = end / 1000,
                   ymin = as.integer(path) - 0.45, ymax = as.integer(path) + 0.45,
                   fill = factor(pmin(visits, 4)))) +
  geom_rect() +
  scale_fill_manual(values = depth_col, name = "Times the haplotype\npasses through") +
  scale_x_continuous(expand = c(0, 0)) +
  scale_y_continuous(expand = c(0, 0.5)) +
  labs(x = "Position along the graph's nodes (kb)", y = "90 haplotypes",
       title = "The C4 region: one graph, 90 human haplotypes",
       subtitle = "Each row is one haplotype; white = sequence it does not have") +
  theme_book(legend = "right") +
  theme(axis.text.y = element_blank(), axis.ticks.y = element_blank())

# %% copies
# Copies of the duplicated block per haplotype: the most frequent visit
# count among nodes that some haplotype passes more than once
dup_nodes <- unique(visits$id[visits$visits > 1])
copies <- sapply(split(visits, visits$path), function(d) {
  v <- d$visits[d$id %in% dup_nodes]
  if (length(v) == 0) 0 else as.integer(names(which.max(table(v))))
})
table(copies)
ggplot(data.frame(copies = factor(copies)), aes(copies)) +
  geom_bar(fill = theme_values$lower, width = 0.6) +
  geom_text(stat = "count", aes(label = after_stat(count)), vjust = -0.5) +
  labs(x = "Copies of the duplicated C4 block in the haplotype", y = "Haplotypes",
       title = "Most human haplotypes carry two copies of C4",
       subtitle = "Read directly from the graph: how often each path loops through the duplicated nodes") +
  theme_book(grid = "y")

# %% layout
# The graph in two dimensions: odgi computed a layout (x, y for both ends of
# every node); draw each node as a short line, coloured by its mean visits
lay <- read.delim("data/pangenome-graphs-human/derived/chr6.C4-layout.tsv")
lay$id <- lay$idx %/% 2 + 1
seg <- data.frame(id = lay$id[c(TRUE, FALSE)],
                  x = lay$X[c(TRUE, FALSE)], y = lay$Y[c(TRUE, FALSE)],
                  xend = lay$X[c(FALSE, TRUE)], yend = lay$Y[c(FALSE, TRUE)])
mean_visits <- tapply(visits$visits, visits$id, sum) / length(paths)
seg$mean_visits <- mean_visits[as.character(seg$id)]
graph_plot <- ggplot(seg, aes(x, y, xend = xend, yend = yend, colour = mean_visits)) +
  geom_segment(linewidth = 1.2, lineend = "round") +
  scale_colour_gradient(low = "#C9C5CC", high = theme_values$higher,
                        name = "Mean passes\nper haplotype") +
  coord_equal() +
  labs(title = "Duplications become loops",
       subtitle = "chr6 C4 pangenome graph, 1,748 nodes · 2-D layout by odgi") +
  theme_void(base_family = theme_values$font) +
  theme(plot.title = element_text(face = "bold", size = 18),
        plot.subtitle = element_text(colour = theme_values$muted),
        plot.margin = margin(15, 15, 15, 15))
graph_plot

# %% export
# Save the graph drawing
dir.create("figures/pangenome", recursive = TRUE, showWarnings = FALSE)
ggsave("figures/pangenome/c4-graph-r.png", graph_plot, width = 10, height = 7,
       dpi = 220, device = ragg::agg_png, bg = "white")
