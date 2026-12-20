#!/usr/bin/env bash
# Shared roadmap parsing for AIV learning-material hooks. Bash port of _roadmap.py.
#
# Parses this plugin's rules/aiv-learning-material/roadmap.instructions.md directly (rather
# than duplicating its item list into a hardcoded map), so a hook's notion of "valid
# item" can never drift out of sync with the roadmap the model itself reads to
# classify topics.
#
# Roadmap shape relied on: each Concept is a `### <track>.<concept> <Name>` heading,
# followed eventually by a numbered list (`1. Item Name`, `2. ...`) of its items,
# ending at the next `##` heading.
#
# Meant to be sourced, not executed directly.

_ROADMAP_SH_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROADMAP_PATH="$_ROADMAP_SH_DIR/../../rules/aiv-learning-material/roadmap.instructions.md"

# load_valid_items [roadmap_path]
# Prints every valid '<track>.<concept>.<item>' string, one per line. Prints
# nothing (and returns non-zero) if the roadmap file can't be read or has no
# recognisable sections -- callers should treat empty output as "fail open."
load_valid_items() {
    local roadmap_path="${1:-$ROADMAP_PATH}"
    [ -r "$roadmap_path" ] || return 1

    awk '
        /^### [0-9]+\.[0-9]+ / {
            split($2, tc, ".")
            track = tc[1]
            concept = tc[2]
            in_section = 1
            next
        }
        /^## / {
            in_section = 0
        }
        in_section && /^[0-9]+\. / {
            split($1, num, ".")
            print track "." concept "." num[1]
        }
    ' "$roadmap_path"
}
