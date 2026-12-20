#!/usr/bin/env bash
# PreToolUse hook: deny writing a final docs/**/*.md when its sibling .draft.md is
# missing. Bash port of draft_gate.py.
#
# Enforces the AIV learning-material draft/approval gate deterministically: no
# .draft.md on disk means the draft stage was skipped. Fails open (allow) on
# anything it cannot confidently parse, so it never blocks unrelated work.
#
# This is a Copilot CLI hook, wired from this plugin's com.github.copilot/hooks/
# hooks.json, NOT one of the VS Code custom-agent hooks in ~/.copilot/agents/hooks/.
# The two mechanisms differ in payload and output shape: the CLI sends camelCase
# `toolArgs` (a JSON-encoded string) where the agent hooks receive snake_case
# `tool_input`, and CLI output keys are top-level with no `hookSpecificOutput`
# wrapper. Both input shapes are accepted below so the script is testable either way.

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

main() {
    local input tool_input cwd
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

    cwd="$(jq -r '.cwd // empty' <<<"$input" 2>/dev/null)"
    [ -n "$cwd" ] || cwd="$(pwd)"

    local raw_path normalized abs_path draft_path
    while IFS= read -r raw_path; do
        [ -n "$raw_path" ] || continue
        normalized="${raw_path//\\//}"

        [[ "$normalized" =~ (^|/)docs/[^/]+/[^/]+\.md$ ]] || continue
        [[ "$normalized" == *.draft.md ]] && continue # the draft itself is always writable

        if [[ "$raw_path" = /* ]]; then
            abs_path="$raw_path"
        else
            abs_path="$cwd/$raw_path"
        fi
        draft_path="${abs_path%.md}.draft.md"

        if [ ! -e "$draft_path" ]; then
            jq -n \
                --arg reason "Writing $raw_path skips the AIV draft/approval gate: no sibling $(basename "$draft_path") exists on disk. Write and get explicit approval on the .draft.md file before writing the final document." \
                '{
                    permissionDecision: "deny",
                    permissionDecisionReason: $reason
                }'
            return
        fi
    done < <(extract_paths "$tool_input")

    echo '{}'
}

main
