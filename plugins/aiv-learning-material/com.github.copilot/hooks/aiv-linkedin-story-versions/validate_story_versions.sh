#!/usr/bin/env bash
# postToolUse hook: validate a v2 LinkedIn story file written by the
# aiv-linkedin-story-v2 skill. The per-file rule logic
# lives in validate_story_versions.awk, invoked below.
#
# Checks (against *.stories-v2.md, never docs/):
#
#   1. The file carries prose only -- no Source anchors, no Deferred material,
#      no scores, no recommendation. Those are reported in chat, not persisted.
#   2. Grounding: numbers in story prose must appear in the source document.
#   3. Structure: v2 has Short, Medium and Long; v3 has exactly one story.
#   4. Word bands: enforced for v2, advisory for v3.
#   5. British English, and acronyms absent from the source -- both advisory.
#
# Fails open (no-op) on anything it cannot confidently parse, so it never blocks
# unrelated work. Reports findings via a postToolUse `block` decision so the
# model sees and fixes them before moving on. Warnings are emitted as context
# without a decision, so they never block.

set -u

_HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

AWK_SCRIPT="$_HERE/validate_story_versions.awk"

# _paths.sh is part of the shared common hook layer used by every agent in this
# config, so resolve it from the shared location. Override COPILOT_COMMON_HOOKS
# if your config root differs.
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

V2_ERE='\.stories-v2\.md$'

main() {
    local input args cwd
    # No shared helper means no path extraction -- fail open rather than guess.
    declare -F extract_paths >/dev/null || { echo '{}'; return; }

    input="$(cat)"

    # Cheap reject before spawning jq. Every path this hook can act on contains
    # `stories-v2` in the payload, so a payload without it had no possible match --
    # and these hooks run on EVERY create/edit in the session, including files
    # that have nothing to do with this plugin.
    case "$input" in
        *stories-v2*) ;;
        *) echo '{}'; return ;;
    esac

    args="$(jq -c '.toolArgs // .tool_input // {}' <<<"$input" 2>/dev/null)" || { echo '{}'; return; }
    # The CLI documents toolArgs as a JSON-encoded string; the agent hooks pass
    # an object. Accept either.
    args="$(jq -c 'if type == "string" then (fromjson? // {}) else . end' <<<"$args" 2>/dev/null)"
    [ -n "$args" ] || { echo '{}'; return; }

    cwd="$(jq -r '.cwd // empty' <<<"$input" 2>/dev/null)"
    [ -n "$cwd" ] || cwd="$(pwd)"

    local summary="" warnings=""
    local raw_path normalized abs_path findings line version
    local seen=$'\n'

    while IFS= read -r raw_path; do
        [ -n "$raw_path" ] || continue
        normalized="${raw_path//\\//}"
        if [[ "$normalized" =~ $V2_ERE ]]; then
            version=2
        else
            continue
        fi
        case "$seen" in *$'\n'"$raw_path"$'\n'*) continue ;; esac
        seen+="$raw_path"$'\n'

        if [[ "$raw_path" = /* ]]; then
            abs_path="$raw_path"
        else
            abs_path="$cwd/$raw_path"
        fi
        [ -f "$abs_path" ] || continue

        findings="$(awk -v VERSION="$version" -f "$AWK_SCRIPT" < "$abs_path" 2>/dev/null)"
        [ -n "$findings" ] || continue

        local file_failures="" file_warnings=""
        while IFS= read -r line; do
            [ -n "$line" ] || continue
            case "$line" in
                "WARN: "*) file_warnings+="  - ${line#WARN: }"$'\n' ;;
                *) file_failures+="  - $line"$'\n' ;;
            esac
        done <<<"$findings"

        [ -n "$file_failures" ] && summary+="$raw_path:"$'\n'"$file_failures"
        [ -n "$file_warnings" ] && warnings+="$raw_path:"$'\n'"$file_warnings"
    done < <(extract_paths "$args")

    if [ -z "$summary" ] && [ -z "$warnings" ]; then
        echo '{}'
        return
    fi

    summary="${summary%$'\n'}"
    warnings="${warnings%$'\n'}"

    # Warnings alone never block -- they are surfaced as context with no decision.
    if [ -z "$summary" ]; then
        jq -n \
            --arg warnings "$warnings" \
            '{
                additionalContext: ("AIV LinkedIn story warnings (not blocking):\n" + $warnings)
            }'
        return
    fi

    jq -n \
        --arg summary "$summary" \
        --arg warnings "$warnings" \
        '{
            decision: "block",
            reason: ("AIV LinkedIn story validation found issues:\n" + $summary
                     + (if $warnings == "" then "" else "\nWarnings (not blocking):\n" + $warnings end)),
            additionalContext: "Fix the issues above before continuing. See the aiv-linkedin-story-v2 SKILL.md file for the word bands, the grounding rules, and what belongs in the chat report rather than the file."
        }'
}

main
