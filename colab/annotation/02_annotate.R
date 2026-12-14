# From DIAMOND hits against Swiss-Prot to an annotation table per species.
# For every gene: its best Swiss-Prot hit in any species, its best hit in
# human, and its best hit in the closest model organism in g:Profiler
# (zebrafish for polar cod, Drosophila for the cricket); then g:Convert turns
# those UniProt accessions into Ensembl gene IDs, symbols and descriptions.
suppressPackageStartupMessages({ library(gprofiler2) })
W   <- "/Volumes/Untitled/gconvert-nonmodel"
out <- file.path(W, "kit")
dir.create(out, showWarnings = FALSE)

species <- list(
  cod     = list(latin = "Boreogadus saida", model = "drerio", model_tax = 7955,
                 model_name = "zebrafish"),
  cricket = list(latin = "Gryllus bimaculatus", model = "dmelanogaster", model_tax = 7227,
                 model_name = "Drosophila"))

# protein -> gene (locus tag) and the submitter's product name, from the GFF
read_cds <- function(sp) {
  gff <- list.files(file.path(W, "downloads", sp), "genomic.gff$", recursive = TRUE, full.names = TRUE)
  x <- system2("awk", c("-F'\\t'", shQuote('$3=="CDS"{print $9}'), gff), stdout = TRUE)
  get <- function(key) sub(paste0(".*(^|;)", key, "=([^;]*).*"), "\\2",
                           ifelse(grepl(paste0("(^|;)", key, "="), x), x, NA))
  d <- unique(data.frame(protein_id = get("protein_id"), gene_id = get("locus_tag"),
                         product = utils::URLdecode(get("product"))))
  d$product[d$product == d$protein_id] <- NA   # polar cod: no names submitted
  d[!duplicated(d$protein_id), ]
}

read_hits <- function(sp) {
  h <- read.delim(file.path(W, "out", paste0(sp, ".sprot.tsv")), header = FALSE,
                  col.names = c("protein_id", "sseqid", "pident", "length", "qlen",
                                "slen", "evalue", "bitscore", "stitle"))
  h$uniprot    <- sub("^sp\\|([^|]+)\\|.*", "\\1", h$sseqid)
  h$taxon      <- as.integer(sub(".* OX=([0-9]+).*", "\\1", h$stitle))
  h$hit_symbol <- ifelse(grepl(" GN=", h$stitle), sub(".* GN=(\\S+).*", "\\1", h$stitle), NA)
  h$hit_name   <- sub("^\\S+ (.*?) OS=.*", "\\1", h$stitle)
  h$hit_species <- sub(".* OS=(.*?) OX=.*", "\\1", h$stitle)
  h$qcov <- round(100 * h$length / h$qlen)
  h[order(h$protein_id, -h$bitscore), ]
}

best_per_gene <- function(h, cds, keep = NULL) {
  if (!is.null(keep)) h <- h[h$taxon %in% keep, ]
  h <- merge(h, cds[, c("protein_id", "gene_id")], by = "protein_id")
  h <- h[order(h$gene_id, -h$bitscore), ]
  h[!duplicated(h$gene_id), ]
}

convert <- function(acc, org) {
  acc <- unique(acc[!is.na(acc)])
  chunks <- split(acc, ceiling(seq_along(acc) / 2000))
  res <- do.call(rbind, lapply(chunks, function(a)
    gconvert(a, organism = org, target = "ENSG", mthreshold = 1, filter_na = TRUE)))
  res <- res[!duplicated(res$input), c("input", "target", "name", "description")]
  res$description <- sub(" \\[Source:.*$", "", res$description)
  res
}

for (sp in names(species)) {
  s   <- species[[sp]]
  cds <- read_cds(sp)
  h   <- read_hits(sp)
  genes <- unique(cds[, c("gene_id")])
  any   <- best_per_gene(h, cds)
  hum   <- best_per_gene(h, cds, keep = 9606)
  mod   <- best_per_gene(h, cds, keep = s$model_tax)

  hc <- convert(hum$uniprot, "hsapiens")
  mc <- convert(mod$uniprot, s$model)

  ann <- data.frame(gene_id = genes)
  first_prot <- cds[!duplicated(cds$gene_id), c("gene_id", "protein_id", "product")]
  ann <- merge(ann, first_prot, by = "gene_id", all.x = TRUE)
  a1 <- any[, c("gene_id", "uniprot", "hit_name", "hit_species", "pident", "qcov", "evalue")]
  names(a1)[-1] <- c("best_uniprot", "best_name", "best_species", "best_pident", "best_qcov", "best_evalue")
  ann <- merge(ann, a1, by = "gene_id", all.x = TRUE)

  h1 <- merge(hum[, c("gene_id", "uniprot", "pident", "evalue")], hc,
              by.x = "uniprot", by.y = "input", all.x = TRUE)
  names(h1) <- c("human_uniprot", "gene_id", "human_pident", "human_evalue",
                 "human_ensembl", "human_symbol", "human_description")
  ann <- merge(ann, h1, by = "gene_id", all.x = TRUE)

  m1 <- merge(mod[, c("gene_id", "uniprot", "pident", "evalue")], mc,
              by.x = "uniprot", by.y = "input", all.x = TRUE)
  names(m1) <- c("model_uniprot", "gene_id", "model_pident", "model_evalue",
                 "model_ensembl", "model_symbol", "model_description")
  ann <- merge(ann, m1, by = "gene_id", all.x = TRUE)

  ann <- ann[order(ann$gene_id), ]
  write.csv(ann, file.path(out, paste0(sp, "-swissprot-annotation.csv")), row.names = FALSE, na = "")
  cat(sprintf("%s (%s): %d genes | any Swiss-Prot hit %d | human hit %d -> Ensembl %d | %s hit %d -> Ensembl %d\n",
              sp, s$latin, nrow(ann), sum(!is.na(ann$best_uniprot)),
              sum(!is.na(ann$human_uniprot)), sum(!is.na(ann$human_ensembl)),
              s$model_name, sum(!is.na(ann$model_uniprot)), sum(!is.na(ann$model_ensembl))))
}
