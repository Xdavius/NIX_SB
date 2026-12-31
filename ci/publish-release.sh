#!/usr/bin/env bash
set -euo pipefail
: "${GITHUB_REPOSITORY:?}"
# No signed output: leave Latest untouched; failed jobs remain red.
if ! compgen -G 'dist/release/*' > /dev/null; then
  echo 'Aucune nouvelle publication complete.'
  exit 0
fi
tag=$(python3 -m ci.release_bundle dist/release "$GITHUB_REPOSITORY")
commit=$(jq -r .commit dist/release/release-default.json)
assets=$(python3 -c 'from ci.release_bundle import REQUIRED_ASSETS; print(*["dist/release/" + name for name in REQUIRED_ASSETS], sep="\n")')
mapfile -t files <<< "$assets"
notes=(--notes 'Quatre archives signees GLF, avec leurs propres sources et pins. Initrd local.')
if [[ -f dist/release/publication.json ]]; then
  commit=${GITHUB_SHA:?}
  files+=(dist/release/publication.json)
  notes=(--notes-file dist/release-notes.md)
  # A retry with the same four archives must not mutate an existing release.
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  gh api --paginate --slurp "repos/$GITHUB_REPOSITORY/releases?per_page=100" > "$work/releases.json"
  if python3 - "$work/releases.json" "$tag" <<'PY'
import json
from pathlib import Path
import sys
from ci.release_bundle import REQUIRED_ASSETS
for page in json.loads(Path(sys.argv[1]).read_text()):
    for release in page:
        if release['tag_name'] == sys.argv[2] and not release['draft']:
            if not set(REQUIRED_ASSETS + ('publication.json',)) <= {a['name'] for a in release['assets']}:
                raise ValueError('Publication existante incomplete')
            sys.exit(0)
sys.exit(3)
PY
  then
    echo "Les memes archives sont deja publiees : $tag"
    exit 0
  else
    status=$?
    [[ $status == 3 ]] || exit "$status"
  fi
fi
gh release create "$tag" --repo "$GITHUB_REPOSITORY" --target "$commit" \
  --title "Secure Boot GLF stable et testing ${commit:0:12}" \
  "${notes[@]}" \
  --draft --latest=false "${files[@]}"
gh release edit "$tag" --repo "$GITHUB_REPOSITORY" --draft=false --latest
python3 "$(dirname "$0")/prune_releases.py" "$tag"
