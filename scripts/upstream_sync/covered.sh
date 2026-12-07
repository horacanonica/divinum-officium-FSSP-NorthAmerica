#!/usr/bin/env bash
# A draft is cumulative only if neither its fork base nor upstream cutoff
# has been dropped. Both sides must really be commits.
set -euo pipefail
for sha in "$@"; do
  [[ "$sha" =~ ^[0-9a-f]{40}$ ]] && git cat-file -e "$sha^{commit}" || exit 1
done
[[ $# == 4 ]]
git merge-base --is-ancestor "$1" "$3" && git merge-base --is-ancestor "$2" "$4"
