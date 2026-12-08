#!/usr/bin/env bash
set -euo pipefail
: "${GITHUB_REPOSITORY:?}"
# Refuser la publication si une archive manque ou si les pins différent.
tag=$(python3 -m ci.release_bundle dist/release "$GITHUB_REPOSITORY")
commit=$(jq -r .commit dist/release/release-default.json)
assets=$(python3 -c 'from ci.release_bundle import REQUIRED_ASSETS; print(*["dist/release/" + name for name in REQUIRED_ASSETS], sep="\n")')
mapfile -t files <<< "$assets"
gh release create "$tag" --repo "$GITHUB_REPOSITORY" --target "$commit" \
  --title "Secure Boot GLF stable et testing ${commit:0:12}" \
  --notes 'Quatre archives signées GLF : default et latest pour les canaux stable et testing. Les fichiers testing portent le préfixe de variante testing-. Chaque archive a son descripteur Nix et son manifeste. Initrd local.' \
  --draft --latest=false "${files[@]}"
gh release edit "$tag" --repo "$GITHUB_REPOSITORY" --draft=false --latest
python3 "$(dirname "$0")/prune_releases.py" "$tag"
