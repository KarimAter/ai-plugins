#!/usr/bin/env bash
# PreToolUse hook: deny patching a file this plugin generates. A generated
# artifact is replaced whole -- deleted, then written in one pass -- never edited
# section by section.
#
# Patching a 2500-word document is dozens of tool calls where one would do, and
# every one of them re-runs every hook registered for create|edit. It also leaves
# stale fragments wherever a patch misses a section the regeneration changed.
#
# Denies when all three hold:
#
#   1. The tool is an edit-family call, not a create.
#   2. The target is a generated artifact (see GENERATED_ERE below).
#   3. That file already exists on disk.
#
# A `.draft.md` is deliberately exempt. It is the one file a human works in, and
# review feedback revises it in place; a preToolUse hook cannot tell a
# regeneration from a one-line correction, so the "delete and rewrite the draft
# on a fresh run" half of the rule lives in the skills instead.
#
# This is a Copilot CLI hook, wired from this plugin's com.github.copilot/hooks/
# hooks.json, NOT one of the VS Code custom-agent hooks in ~/.copilot/agents/hooks/.
# The two mechanisms differ in payload and output shape: the CLI sends camelCase
# `toolArgs` (a JSON-encoded string) where the agent hooks receive snake_case
# `tool_input`, and CLI output keys are top-level with no `hookSpecificOutput`
# wrapper. Both input shapes are accepted below so the script is testable either way.
#
# Fails open (allow) on anything it cannot confidently parse, so it never blocks
# unrelated work.

set -u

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

# A final study document, or a v2 story file.
GENERATED_ERE='((^|/)docs/[^/]+/[^/]+\.md|\.stories-v2\.md)$'

# Anything that modifies an existing file in place. `create` and `write` are
# excluded on purpose -- replacing the whole file is exactly what this hook wants.
EDIT_ERE='(edit|patch|replace|insert|append|apply)'

main() {
    local input tool_input tool_name cwd
    # No shared helper means no path extraction -- fail open rather than guess.
    declare -F extract_paths >/dev/null || { echo '{}'; return; }

    input="$(cat)"

    # Cheap reject before spawning jq. Every path this hook can act on contains
    # `docs` or `stor` in the payload, so a payload without either had no
    # possible match -- and this hook runs on EVERY create/edit in the session,
    # including files that have nothing to do with this plugin.
    case "$input" in
        *docs*|*stor*) ;;
        *) echo '{}'; return ;;
    esac

    tool_name="$(jq -r '.toolName // .tool_name // empty' <<<"$input" 2>/dev/null)"
    # No tool name means the edit/create distinction cannot be made -- allow,
    # rather than denying a create that only looked like an edit.
    [ -n "$tool_name" ] || { echo '{}'; return; }
    [[ "$(tr '[:upper:]' '[:lower:]' <<<"$tool_name")" =~ $EDIT_ERE ]] || { echo '{}'; return; }

    tool_input="$(jq -c '.toolArgs // .tool_input // {}' <<<"$input" 2>/dev/null)" || { echo '{}'; return; }
    # The CLI documents toolArgs as a JSON-encoded string; the agent hooks pass
    # an object. Accept either.
    tool_input="$(jq -c 'if type == "string" then (fromjson? // {}) else . end' <<<"$tool_input" 2>/dev/null)"
    [ -n "$tool_input" ] || { echo '{}'; return; }

    cwd="$(jq -r '.cwd // empty' <<<"$input" 2>/dev/null)"
    [ -n "$cwd" ] || cwd="$(pwd)"

    local raw_path normalized abs_path kind

    while IFS= read -r raw_path; do
        [ -n "$raw_path" ] || continue
        normalized="${raw_path//\\//}"

        [[ "$normalized" =~ $GENERATED_ERE ]] || continue
        [[ "$normalized" == *.draft.md ]] && continue # the reviewer's working file

        if [[ "$raw_path" = /* ]]; then
            abs_path="$raw_path"
        else
            abs_path="$cwd/$raw_path"
        fi
        # Nothing there yet means this is not a patch.
        [ -f "$abs_path" ] || continue

        case "$normalized" in
            */docs/*) kind="study document" ;;
            *) kind="story file" ;;
        esac

        jq -n \
            --arg reason "Patching $raw_path is not allowed: a generated $kind is replaced whole, not edited section by section. Delete the file, then write it again in a single pass. Patching it costs dozens of tool calls instead of one, re-runs every validation hook on each of them, and leaves stale fragments wherever a patch misses a section. For a study document, do this inside the normal promote so the sibling .draft.md is still on disk when the final is written." \
            '{
                permissionDecision: "deny",
                permissionDecisionReason: $reason
            }'
        return
    done < <(extract_paths "$tool_input")

    echo '{}'
}

main
