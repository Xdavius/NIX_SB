#!/usr/bin/env bash
set -euo pipefail
# Exécuté uniquement sous le verrou global secureboot-publication.
python3 -m ci.publish_index
