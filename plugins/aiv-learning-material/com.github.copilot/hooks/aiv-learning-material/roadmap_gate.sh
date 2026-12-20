#!/usr/bin/env bash
# PreToolUse hook: deny writing a docs/**/*.md (draft or final) whose frontmatter
# `item` number does not exist in roadmap.instructions.md. Bash port of
# roadmap_gate.py.
#
# Best-effort only: Copilot CLI's PreToolUse payload is documented as an opaque
# tool_input, and only path-like fields (filePath/path/files/replacements) are
# confirmed present for a write, per draft_gate.sh's own precedent. This hook
# additionally tries several plausible content field names, since the underlying
# edit tool's own arguments (old_str/new_str/file_text, per github/copilot-cli
# issues on the `edit` tool) suggest tool_input may carry them too -- but that is
# NOT officially confirmed, so if no content field is found this fails open (no-op).
# validate_doc.sh's PostToolUse check is the guaranteed backstop for this same rule.
#
# Fails open on anything it cannot confidently parse, so it never blocks unrelated work.
#
# This is a Copilot CLI hook, wired from this plugin's com.github.copilot/hooks/
# hooks.json: the CLI sends camelCase `toolArgs` (a JSON-encoded string) where the
# VS Code agent hooks send snake_case `tool_input`, and CLI output keys are
# top-level with no `hookSpecificOutput` wrapper. Both input shapes are accepted.

set -u

_HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# _paths.sh is part of the shared common hook layer used by every agent in this
# configuration -- it is deliberately NOT bundled into this plugin, so resolve it
# from the shared location. Override COPILOT_COMMON_HOOKS if your config root differs.
if [ -z "${COPILOT_COMMON_HOOKS:-}" ]; then
    _bundled_common="$(cd "$(dirname "${BASH_SOURCE[0]}")/../common" 2>/dev/null && pwd)"
    if [ -n "$_bundled_common" ] && [ -r "$_bundled_common/_paths.sh" ]; then
        COPILOT_COMMON_HOOKS="$_bundled_common"
    else
        COPILOT_COMMON_HOOKS="$HOME/.copilot/agents/hooks/common"
    fi
fi
# shellcheck source=/dev/null
[ -r "$COPILOT_COMMON_HOOKS/_paths.sh" ] && source "$COPILOT_COMMON_HOOKS/_paths.sh"

source "$_HERE/_roadmap.sh"

extract_content() {
    local tool_input_json="$1"
    jq -r '
        (.file_text // .content // .new_str // .text // .fileText) //
        (.replacements[0]? | (.file_text // .content // .new_str // .text // .fileText)) //
        empty
    ' <<<"$tool_input_json" 2>/dev/null
}

main() {
    local input tool_input
    # No shared helper means no path extraction -- fail open rather than guess.
    declare -F extract_paths >/dev/null || { echo '{}'; return; }

    input="$(cat)"

    # Cheap reject before spawning jq. Every path this hook can act on contains
    # `docs/` in the payload, so a payload without it had no possible match --
    # and these hooks run on EVERY create/edit in the session, including files
    # that have nothing to do with this plugin.
    case "$input" in
        *docs*) ;;
        *) echo '{}'; return ;;
    esac
    tool_input="$(jq -c '.toolArgs // .tool_input // {}' <<<"$input" 2>/dev/null)" || { echo '{}'; return; }
    # The CLI documents toolArgs as a JSON-encoded string; the agent hooks pass
    # an object. Accept either.
    tool_input="$(jq -c 'if type == "string" then (fromjson? // {}) else . end' <<<"$tool_input" 2>/dev/null)"
    [ -n "$tool_input" ] || { echo '{}'; return; }

    local raw_path normalized matched=0
    while IFS= read -r raw_path; do
        [ -n "$raw_path" ] || continue
        normalized="${raw_path//\\//}"
        [[ "$normalized" =~ (^|/)docs/[^/]+/[^/]+\.md$ ]] && matched=1
    done < <(extract_paths "$tool_input")

    [ "$matched" -eq 1 ] || { echo '{}'; return; }

    local content item
    content="$(extract_content "$tool_input")"
    [ -n "$content" ] || { echo '{}'; return; } # content not visible pre-write on this platform -- PostToolUse is the backstop

    item="$(printf '%s\n' "$content" | grep -m1 -E '^item:[[:space:]]*[^[:space:]]+' | awk '{print $2}')"
    [ -n "$item" ] || { echo '{}'; return; }

    local valid_items
    valid_items="$(load_valid_items)"
    [ -n "$valid_items" ] || { echo '{}'; return; } # roadmap unreadable/unparseable -- fail open

    if ! printf '%s\n' "$valid_items" | grep -qxF "$item"; then
        jq -n \
            --arg item "$item" \
            '{
                permissionDecision: "deny",
                permissionDecisionReason: ("item `" + $item + "` does not exist in roadmap.instructions.md. Reclassify the topic against the roadmap before writing a document for it.")
            }'
        return
    fi

    echo '{}'
}

main
