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

# Biblical & Classical/Modern Hebrew
clone_if_missing "openscriptures/morphhb" "data/morphhb"
clone_if_missing "elazarg/hebrew_diacritized" "data/hebrew_diacritized"

# Biblical & Classical Ancient Greek
clone_if_missing "LogosBible/SBLGNT" "data/SBLGNT"
clone_if_missing "nathans/lxx-swete" "data/lxx-swete"
clone_if_missing "UniversalDependencies/UD_Ancient_Greek-Perseus" "data/ud_grc_perseus"
clone_if_missing "UniversalDependencies/UD_Ancient_Greek-PROIEL" "data/ud_grc_proiel"
clone_if_missing "PerseusDL/canonical-greekLit" "data/canonical-greekLit"

echo "All corpora ready in data/. Run:"
echo "  .venv/bin/python scripts/prepare_hebrew_data.py"
echo "  .venv/bin/python scripts/build_hebrew_font.py"
echo "  .venv/bin/python scripts/eval_hebrew_font.py"
echo "  .venv/bin/python scripts/prepare_greek_data.py"
echo "  .venv/bin/python scripts/build_greek_font.py"
echo "  .venv/bin/python scripts/eval_greek_font.py"
