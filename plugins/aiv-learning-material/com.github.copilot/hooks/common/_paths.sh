#!/usr/bin/env bash
# Shared hook helper: pull the file paths a tool call is about to touch out of its
# tool_input JSON. Bash port of _paths.py -- kept in sync so the AIV doc validator
# and the generic Markdown validator cannot drift apart on it.
#
# Meant to be sourced, not executed directly.

# extract_paths <tool_input-json>
# Prints every file path referenced by the tool_input JSON, one per line, in call
# order. Unknown/missing shapes simply yield nothing (jq's `// empty` and
# `select(type == "string")` drop anything that doesn't look like a path) --
# hooks fail open, so an unrecognised shape must never become a fatal error.
extract_paths() {
    local tool_input_json="$1"
    jq -r '
        ( [.filePath, .path][]? ),
        ( .files // [] | .[]? ),
        ( .replacements // [] | .[]?.filePath? )
        | select(type == "string")
    ' <<<"$tool_input_json" 2>/dev/null
}
