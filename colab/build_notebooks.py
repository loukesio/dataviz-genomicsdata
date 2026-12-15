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
              ("book/communities.qmd", ["communities/lineages", "communities/diversity"])]),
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

    def flush():
        txt = clean("\n".join(prose))
        prose.clear()
        if txt and current is not None:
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
    gh = sorted(GITHUB[p] for p in pk if p in GITHUB)
    bioc = sorted({p for p in pk if p not in GITHUB} |
                  {d for p in pk if p in GITHUB for d in GITHUB_BIOC_DEPS.get(p, [])})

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
