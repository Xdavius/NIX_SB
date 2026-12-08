#!/usr/bin/env bash
# Prepare les artefacts publics et leur descripteur Nix, sans aucun secret.
set -euo pipefail
: "${GITHUB_REPOSITORY:?}"
(cd dist/signed && sha256sum --check SHA256SUMS)
commit=$(jq -r .commit dist/signed/release.json)
branch=$(jq -r .branch dist/signed/release.json)
profile=$(jq -r .profile dist/signed/release.json)
variant=$(jq -r '.kernelVariant // "default"' dist/signed/release.json)
# Les deux channels déterminent ensemble le tag de la release.
ci_root=$(cd "$(dirname "$0")/.." && pwd)
suffix=$(PYTHONPATH="$ci_root" python3 -c 'from ci.release_bundle import asset_suffix; import sys; print(asset_suffix(*sys.argv[1:]))' "$profile" "$variant")
tag=$(PYTHONPATH="$ci_root" python3 -m ci.release_tag "$branch" "$commit" dist/signed/flake.lock)
mkdir -p dist/release
cp dist/signed/release.json dist/release/build-"$suffix".json
hash=$(nix hash path dist/signed)
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
  -C dist/signed -czf dist/release/glf-secureboot-"$suffix".tar.gz .
archive_hash=$(nix hash file dist/release/glf-secureboot-"$suffix".tar.gz)
jq -n --arg url "https://github.com/$GITHUB_REPOSITORY/releases/download/$tag/glf-secureboot-$suffix.tar.gz" \
  --arg kernelVariant "$variant" --arg archiveHash "$archive_hash" --arg profile "$profile" --arg hash "$hash" --arg commit "$commit" --arg branch "$branch" \
  '{version:2,kernelVariant:$kernelVariant,archiveHash:$archiveHash,profile:$profile,url:$url,hash:$hash,commit:$commit,branch:$branch}' > dist/release/release-"$suffix".json
