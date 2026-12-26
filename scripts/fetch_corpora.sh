#!/usr/bin/env bash
set -euo pipefail

mkdir -p data

clone_if_missing() {
  local repo="$1"
  local dest="$2"
  if [ ! -d "$dest" ]; then
    echo "Cloning $repo -> $dest"
    git clone --depth=1 "https://github.com/${repo}.git" "$dest"
  else
    echo "Already present: $dest"
  fi
}

# At a fixed commit; of a large repository only the paths named after it
clone_at() {
  local repo="$1" dest="$2" commit="$3"
  shift 3
  if [ -d "$dest" ]; then
    echo "Already present: $dest"
    return
  fi
  echo "Cloning $repo at $commit -> $dest"
  git init -q "$dest.part"
  git -C "$dest.part" remote add origin "https://github.com/${repo}.git"
  if [ $# -gt 0 ]; then
    git -C "$dest.part" sparse-checkout set --no-cone "$@"
    git -C "$dest.part" fetch -q --depth=1 --filter=blob:none origin "$commit"
  else
    git -C "$dest.part" fetch -q --depth=1 origin "$commit"
  fi
  git -C "$dest.part" checkout -q FETCH_HEAD
  mv "$dest.part" "$dest"
}

# Biblical & Classical/Modern Hebrew
clone_if_missing "openscriptures/morphhb" "data/morphhb"
clone_if_missing "elazarg/hebrew_diacritized" "data/hebrew_diacritized"
clone_at "projectbenyehuda/public_domain_dump" "data/pby" 5e4277fead7b565f32cc4b352abd3565023a77d8 \
  /pseudocatalogue.csv /README.md /txt/

# Texts of CrispFolio at a pinned commit: those whose path matches a pattern, named "<author or book>_<edition or work>"
SOURCES=8e8c39816eb9d2313b17e2af9f448aaf472d17e8
fetch_sources() {
  local dir="$1" pattern="$2" rename="$3" hub="https://huggingface.co"
  if [ -d "$dir" ]; then
    echo "Already present: $dir"
    return
  fi
  echo "Downloading $pattern of cstr/crispfolio-sources at $SOURCES -> $dir"
  mkdir -p "$dir.part"
  curl -sSfL "$hub/api/datasets/cstr/crispfolio-sources/revision/$SOURCES" \
    | python3 -c 'import json, sys
for f in json.load(sys.stdin)["siblings"]: print(f["rfilename"])' \
    | grep -E "$pattern" \
    | while read -r file; do
        curl -sSfL --retry 4 "$hub/datasets/cstr/crispfolio-sources/resolve/$SOURCES/$file" \
          -o "$dir.part/$(echo "$file" | sed -E "$rename")"
      done
  echo "$SOURCES" > "$dir.part/REVISION"
  mv "$dir.part" "$dir"
}

# Rabbinic Hebrew without points, from Sefaria: Tosefta, Midrashim, minor tractates, codes and philosophy
fetch_sources data/sefaria '/sefaria-' 's#^authors/([^/]+)/works/([^/]+)/.*#\1_\2.json#'
# Five editions of the Greek New Testament without accents
fetch_sources data/greek-nt-editions '^authors/new-testament/.*/grc-unaccented-text\.txt$' \
  's#^authors/new-testament/works/([^/]+)/byztxt-([^/]+)/.*#\2_\1.txt#'

# Biblical & Classical Ancient Greek
clone_if_missing "LogosBible/SBLGNT" "data/SBLGNT"
clone_if_missing "nathans/lxx-swete" "data/lxx-swete"
clone_if_missing "UniversalDependencies/UD_Ancient_Greek-Perseus" "data/ud_grc_perseus"
clone_if_missing "UniversalDependencies/UD_Ancient_Greek-PROIEL" "data/ud_grc_proiel"
clone_if_missing "PerseusDL/canonical-greekLit" "data/canonical-greekLit"
clone_at "byztxt/byzantine-majority-text" "data/byztxt" ec71074459e13b7ef9c3831fcc804d5e364f2dfc
# Clement of Alexandria in the Patrologia Graeca (CC BY 4.0), of a repository with many gigabytes of scans
FATHERS=https://raw.githubusercontent.com/clement315/Patrologiae-Graecae-Patris-Migne/7f6462d77cbb67756fee7e4bb5bbf5ea41ce65c5/texts
if [ ! -d data/patrologia-graeca ]; then
  echo "Downloading volume 9 of the Patrologia Graeca -> data/patrologia-graeca"
  mkdir -p data/patrologia-graeca.part
  curl -sSfL --retry 4 "$FATHERS/PG009/PG009_Greek_Text_CCBY4.zip" -o data/patrologia-graeca.part/PG009.zip
  python3 -m zipfile -e data/patrologia-graeca.part/PG009.zip data/patrologia-graeca.part/PG009
  mv data/patrologia-graeca.part data/patrologia-graeca
fi

echo "All corpora ready in data/. Run:"
echo "  .venv/bin/python scripts/prepare_hebrew_data.py"
echo "  .venv/bin/python scripts/build_hebrew_font.py"
echo "  .venv/bin/python scripts/eval_hebrew_font.py"
echo "  .venv/bin/python scripts/prepare_greek_data.py"
echo "  .venv/bin/python scripts/build_greek_font.py"
echo "  .venv/bin/python scripts/eval_greek_font.py"
