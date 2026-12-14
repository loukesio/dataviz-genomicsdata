"""Build colab/annotation.ipynb: g:Convert and g:GOSt for species that
g:Profiler does not include (polar cod, two-spotted cricket).

The R code lives in colab/annotation/notebook.R, split into steps by
'# %% name' lines; the text between the steps is written here.
Run: python3 colab/build_annotation_notebook.py
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
ZIP = ("https://github.com/loukesio/dataviz-genomicsdata/releases/download/"
       "r-course-2026/annotation-data.zip")
BADGE = ("https://colab.research.google.com/github/loukesio/dataviz-genomicsdata/"
         "blob/R_2026/colab/annotation.ipynb")


def md(t):
    return {"cell_type": "markdown", "metadata": {}, "source": t.strip("\n").splitlines(True)}


def code(t):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": t.strip("\n").splitlines(True)}


def steps(path):
    out, name, buf = {}, None, []
    for line in path.read_text().splitlines():
        if line.startswith("# %% "):
            if name:
                out[name] = "\n".join(buf).strip("\n")
            name, buf = line[5:].strip(), []
        else:
            buf.append(line)
    out[name] = "\n".join(buf).strip("\n")
    return out


S = steps(HERE / "annotation" / "notebook.R")
S["plot"] = S["plot"].replace(
    'ggsave("cod-chaperones-gost.png"',
    '# Save it (it appears in the folder panel on the left)\nggsave("cod-chaperones-gost.png"')

cells = [
    md(f"""
# Annotating genes of species g:Profiler doesn't know
### Polar cod (*Boreogadus saida*) and the two-spotted cricket (*Gryllus bimaculatus*)

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)]({BADGE})

On Day 1 we gave g:Profiler a list of human genes and it told us what they do.
Can we do the same for a polar cod or a cricket? **Not directly**: neither species
is among the 1,113 organisms g:Profiler knows, and Swiss-Prot, the curated part of
UniProt, has 5 polar cod proteins and 1 cricket protein.

**But yes, with one step in between.** Compare each of your proteins with every
protein in Swiss-Prot, take the best match, and hand *that* to g:Convert and
g:GOSt. This notebook shows the whole way, with real genomes:

1. why g:Convert says "no results" for your species' own IDs
2. the bridge: each gene's best Swiss-Prot match (made for every gene of both genomes)
3. g:Convert: from those matches to gene names and descriptions
4. annotate your own list of genes
5. g:GOSt enrichment through human genes, with the right background
6. the same for the cricket, through *Drosophila*
7. *optional:* run the protein search yourself, for sequences of your own

**All data are real.** Where they come from is in `annotation/PROVENANCE.txt`
(folder icon on the left, after Setup 2).

Runtime: **R** (*Runtime → Change runtime type → R*). The two setup cells take about a minute.
"""),
    md("## Setup 1 · Install g:Profiler's R package"),
    code("""
# Prebuilt Linux packages (fast) from Posit's package manager
options(repos = c(CRAN = "https://packagemanager.posit.co/cran/__linux__/noble/latest"),
        HTTPUserAgent = sprintf("R/%s R (%s)", getRversion(),
          paste(getRversion(), R.version["platform"], R.version["arch"], R.version["os"])),
        timeout = 600)
if (!requireNamespace("gprofiler2", quietly = TRUE))
  install.packages("gprofiler2", quiet = TRUE)
cat("gprofiler2", as.character(packageVersion("gprofiler2")), "ready\\n")
"""),
    md("## Setup 2 · Download the annotation tables"),
    code(f"""
# Two tables (one row per gene, about 10 MB) and 20 real proteins per species
setwd("/content")
if (!file.exists("course/annotation/PROVENANCE.txt")) {{
  download.file("{ZIP}", "annotation-data.zip", mode = "wb")
  unzip("annotation-data.zip", exdir = "course")
}}
setwd("/content/course")
options(repr.plot.width = 9, repr.plot.height = 5, repr.plot.res = 150)
list.files("annotation")
"""),

    md("""
## 1. The problem: g:Profiler does not know these species

Each genome annotation gives its genes IDs of its own: `BORSAIPOL_LOCUS…` for the
polar cod, `GBIM_…` for the cricket, and protein IDs like `CAL8286981.1`. Ask
g:Convert about them, even in the closest species it has (Atlantic cod, *Drosophila*),
and it finds nothing. And most polar cod proteins have no name at all.
"""),
    code(S["problem"]),

    md("""
## 2. The bridge: each gene's best match in Swiss-Prot

**Swiss-Prot** is the reviewed part of UniProt: about 570,000 proteins, each read
and annotated by a curator. Almost none are from our two species, but many are from
human, mouse, zebrafish and *Drosophila*, where genes are well studied.

We compared every protein of both genomes with all of Swiss-Prot using **DIAMOND**
(a fast BLAST), and kept for each gene:

- `best_*`: its best match in *any* species: name, species, % identity, % of our protein covered
- `human_*`: its best **human** match, with the Ensembl gene, symbol and description from g:Convert
- `model_*`: its best match in the closest species g:Profiler has: **zebrafish** for the cod,
  ***Drosophila*** for the cricket

That took 15 minutes on a laptop for both genomes; section 7 shows how, for your own sequences.
About 6 in 10 genes find a match; the rest are too different from anything curated.
"""),
    code(S["table"]),

    md("""
## 3. g:Convert: from a Swiss-Prot match to a gene name

This is the step students asked about. g:Convert accepts **Swiss-Prot accessions**
(like `P11142`) and returns the Ensembl gene, its symbol and a description, for the
organism you name. Two things to notice:

- `mthreshold = 1` keeps one Ensembl gene per accession; without it some accessions
  also return "novel transcript" rows.
- Two of our cod genes have the **same** human match (`P11142`, HSPA8): fish often keep
  several copies of a gene that human has once. Keep that in mind when you count genes.
"""),
    code(S["gconvert"]),

    md("""
## 4. Annotate your own genes

A small function: give it your gene IDs and the species' table, and it returns one row
per gene with its match. A gene with no match stays in the table, with `NA`.

**Read the identity column.** Above ~40% identity over most of the protein (`best_qcov`),
the match very likely does a similar job. Below ~30%, treat the name as a hint only.
"""),
    code(S["annotate"]),

    md("""
## 5. Enrichment with g:GOSt, through human genes

Now a list of genes, as you would have after a differential expression test. We start
with a list whose answer we know, to check the whole route works: the polar cod genes
whose human match is a heat-shock protein or a DNAJ co-chaperone. If the route works,
g:GOSt should say "protein folding".

**The background matters.** Your polar cod list can only contain genes that found a human
match, so the background is *every human gene some polar cod gene matched*, not all
human genes (`custom_bg`, `domain_scope = "custom"`). With the default background,
everything would look more enriched than it is.
"""),
    code(S["gost"]),
    md("One dot per term: how strong the evidence is, and how many of our genes are in it."),
    code(S["plot"]),
    md("""
97 polar cod genes became 58 human genes: several fish copies share one human match,
and g:GOSt counts each human gene once.
"""),

    md("""
## 6. The cricket, through *Drosophila*

For an insect, *Drosophila* is the better reference: closer, and annotated by FlyBase.
The known answer this time: cricket genes whose fly match is a ribosomal protein.
"""),
    code(S["cricket"]),
    md("""
Use **human** when you want the most matches and the richest annotation (KEGG, Reactome,
disease); use the **model organism** when its biology is closer to yours. For the cricket,
human gives 9,121 genes and *Drosophila* 5,684; for the polar cod, human 23,180 and
zebrafish only 6,101, because few zebrafish proteins are in Swiss-Prot.
"""),

    md("""
## Your turn

Paste your own gene IDs below (`BORSAIPOL_LOCUS…` for the polar cod, `GBIM_…` for the
cricket), run, and download `my-genes-annotated.csv` from the folder panel.

For enrichment on your list, copy the cell of section 5 and replace `known` with your
genes. Use the cod table with `organism = "hsapiens"` and the `human_ensembl` column,
or the cricket table with `"dmelanogaster"` and `model_ensembl`.
"""),
    code("""
# Your genes: replace these two
my_genes <- c("BORSAIPOL_LOCUS11313", "BORSAIPOL_LOCUS13302")
my_table <- cod                      # or: cricket

ann <- annotate_genes(my_genes, my_table)
ann
write.csv(ann, "my-genes-annotated.csv", row.names = FALSE)
"""),

    md("""
## 7. *Optional:* make the bridge yourself

If your genes come from **your own assembly** (Trinity transcripts, another genome
version), the tables above don't have them. Then run the search yourself: proteins
in FASTA in, best Swiss-Prot match out. Here with the 20 real polar cod proteins in
`annotation/cod-demo-proteins.faa`; for yours, drag your FASTA into the folder panel
and change the file name.

This downloads DIAMOND and Swiss-Prot (90 MB) and takes about 3 minutes in all. Colab's
2 processors manage a few hundred proteins; for a whole genome use a laptop or a
cluster (`annotation/scripts/01_diamond.sh` is the script we used).
"""),
    code("""
# DIAMOND (one program file) and Swiss-Prot, once per session
if (!file.exists("/content/diamond")) {
  download.file("https://github.com/bbuchfink/diamond/releases/download/v2.2.9/diamond-linux64.tar.gz",
                "/content/diamond.tar.gz", mode = "wb")
  untar("/content/diamond.tar.gz", exdir = "/content")
}
if (!file.exists("/content/sprot.dmnd")) {
  download.file("https://ftp.uniprot.org/pub/databases/uniprot/current_release/knowledgebase/complete/uniprot_sprot.fasta.gz",
                "/content/uniprot_sprot.fasta.gz", mode = "wb")
  system("/content/diamond makedb --in /content/uniprot_sprot.fasta.gz -d /content/sprot --quiet")
}

# Compare your proteins with Swiss-Prot: up to 50 matches each, e-value 1e-5
my_fasta <- "annotation/cod-demo-proteins.faa"
system(paste("/content/diamond blastp -q", my_fasta, "-d /content/sprot -o my-hits.tsv",
             "-k 50 --evalue 1e-5 --quiet",
             "--outfmt 6 qseqid sseqid pident length qlen evalue bitscore stitle"))
"""),
    code("""
# Read the matches: DIAMOND lists each protein's best match first
hits <- read.delim("my-hits.tsv", header = FALSE, quote = "",
                   col.names = c("protein_id", "sseqid", "pident", "length",
                                 "qlen", "evalue", "bitscore", "stitle"))
hits$uniprot <- sub("^sp\\\\|([^|]+)\\\\|.*", "\\\\1", hits$sseqid)
hits$name    <- sub("^\\\\S+ (.*?) OS=.*", "\\\\1", hits$stitle)
hits$species <- sub(".* OS=(.*?) OX=.*", "\\\\1", hits$stitle)

best <- hits[!duplicated(hits$protein_id), c("protein_id", "uniprot", "name", "species", "pident")]
best

# Best human match of each protein, then g:Convert, as in section 3
human <- hits[grepl(" OX=9606 ", hits$stitle), ]
human <- human[!duplicated(human$protein_id), ]
gconvert(human$uniprot, organism = "hsapiens", target = "ENSG",
         mthreshold = 1, filter_na = TRUE)[, c("input", "name", "description")]
"""),
    md("""
## What to keep in mind

- **A best match is a similar protein, not proof of the same function.** Read it as
  "this gene probably does something like…". Check identity and coverage.
- **About 4 in 10 genes find no match.** They are left out of the enrichment; new or
  fast-evolving genes are invisible this way.
- **Several genes can share one match** (fish and insects have gene copies human lacks);
  g:GOSt counts the human gene once.
- **Background = genes that could have been found**: every gene of your species that has
  a match, translated the same way.
- **Swiss-Prot only** (reviewed proteins): fewer matches than all of UniProt, but every
  annotation was checked by a curator.
"""),
]

nb = {"cells": cells, "metadata": {"kernelspec": {"name": "ir", "display_name": "R", "language": "R"},
                                   "language_info": {"name": "R"},
                                   "colab": {"provenance": [], "toc_visible": True}},
      "nbformat": 4, "nbformat_minor": 5}
out = HERE / "annotation.ipynb"
out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
print(f"{out.name}: {len(cells)} cells ({sum(c['cell_type'] == 'code' for c in cells)} code)")
