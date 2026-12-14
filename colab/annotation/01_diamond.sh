#!/bin/bash
# Compare every protein of polar cod and of the two-spotted cricket with all
# of Swiss-Prot (reviewed UniProt), keeping up to 50 hits per protein so that
# the best hit in human, zebrafish and Drosophila can be picked later.
set -euo pipefail
W=/Volumes/Untitled/gconvert-nonmodel
D=$W/downloads
mkdir -p $W/out

[ -f $W/out/sprot.dmnd ] || diamond makedb --in $D/sprot/uniprot_sprot.fasta.gz -d $W/out/sprot --quiet

for sp in cod cricket; do
  q=$(find $D/$sp -name protein.faa | head -1)
  out=$W/out/$sp.sprot.tsv
  [ -s "$out" ] && continue
  echo "$(date +%T) $sp: $(grep -c '>' "$q") proteins"
  diamond blastp -q "$q" -d $W/out/sprot -o "$out.part" \
    --sensitive -k 50 --evalue 1e-5 --threads 8 --quiet \
    --outfmt 6 qseqid sseqid pident length qlen slen evalue bitscore stitle
  mv "$out.part" "$out"   # only a finished search gets the final name
  echo "$(date +%T) $sp done: $(cut -f1 "$out" | sort -u | wc -l) proteins with a hit"
done
