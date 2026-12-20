#!/usr/bin/env bash
# PostToolUse hook: validate an AIV learning-material doc's frontmatter and section
# structure. Bash port of validate_doc.py.
#
# Checks (all against docs/**/*.md files, draft or final):
#   1. The six required frontmatter fields are present.
#   2. `item` is a well-formed <track>.<concept>.<item> number.
#   3. `item` actually exists in roadmap.instructions.md (parsed live, not a hardcoded
#      duplicate) -- the deterministic backstop for roadmap_gate.sh's PreToolUse check,
#      since this hook is guaranteed to see full file content (it reads the file back
#      from disk) where PreToolUse's content visibility is unconfirmed.
#   4. The file's path matches the domain directory implied by `item`.
#   5. `level` matches the Track in `item` (Track 1 -> foundation, Track 2-5 -> specialization).
#   6. `status` matches the file: `draft` for a `.draft.md` path, `active` for the final `.md` path.
#   7. The document body cites at least one external source (a markdown link or bare
#      URL) -- the closest deterministic proxy for "grounded in real research," since
#      no hook can see whether the `web` tool was actually called earlier in the session.
#   8. The filename starts with `<item>.` (e.g. `1.1.4.context.md`) matching the
#      frontmatter `item` exactly -- for a canonical document shared between a
#      foundation and specialization concept, the frontmatter `item` is expected to
#      stay pinned to whichever number the file was originally created under, so this
#      is always a direct equality check, not a name-based lookup.
#   9. Every H2 heading belongs to the canonical template section set.
#  10. A newly CREATED final doc has a sibling `.draft.md` on disk -- the postToolUse
#      backstop for draft_gate.sh's preToolUse deny. preToolUse is the weakest event
#      available (denial is reported broken upstream in copilot-cli#3874, and preToolUse
#      is not enforced in subagents per copilot-cli#2392), so the draft/approval
#      invariant cannot rest on it alone. This fires after the write, so the finding is
#      "this file should not exist yet" rather than a prevention -- still enforcement,
#      and the layer that survives the subagent gap.
#
#      Scoped to the `create` tool, which is what distinguishes a first write from a
#      later edit. The promote sequence in generation-rules.instructions.md writes the
#      final file while the .draft.md is still on disk and only deletes it afterwards,
#      so a correct promote passes; skipping the draft stage fails. A later `edit` of an
#      already-promoted document is exempt, since by then the draft is legitimately gone
#      -- checking every write instead would flag every future edit of every published
#      document. When the tool name is not visible the check is skipped, not guessed.
#
# Track 1 holds the foundation concept for every domain, one per Concept
# (1.1 LLM & GenAI, 1.2 RAG, 1.3 Agentic AI, 1.4 Machine Learning, 1.5 Production AI).
# Tracks 2-5 each hold exactly one Concept (.1): that domain's specialization.
#
# Fails open (no-op) on anything it cannot confidently parse, so it never blocks
# unrelated work. Reports findings via a postToolUse `block` decision so the model
# sees and fixes them before moving on.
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

DOC_ERE='(^|/)docs/([^/]+)/[^/]+\.md$'
ITEM_ERE='^([0-9]+)\.([0-9]+)\.([0-9]+)$'
CITATION_ERE='\[[^]]+\]\(https?://[^)]+\)|https?://[^[:space:]]+'

foundation_dir_for_concept() {
    case "$1" in
        1) echo "llm-genai" ;;
        2) echo "rag" ;;
        3) echo "agentic-ai" ;;
        4) echo "machine-learning" ;;
        5) echo "production-ai" ;;
        *) echo "" ;;
    esac
}

specialization_dir_for_track() {
    case "$1" in
        2) echo "rag" ;;
        3) echo "agentic-ai" ;;
        4) echo "machine-learning" ;;
        5) echo "production-ai" ;;
        *) echo "" ;;
    esac
}

is_canonical_heading() {
    case "$1" in
        "Overview"|"Why It Matters"|"How It Works"|"Key Concepts"|"Techniques & Approaches"| \
        "When to Use"|"Alternatives & Trade-offs"|"Practical Example"|"TypeScript Example"| \
        "Flowchart"|"Common Pitfalls"|"Key Takeaways")
            return 0 ;;
        *)
            return 1 ;;
    esac
}

# get_frontmatter_fields <file>
# Prints "key<TAB>value" for every recognisable frontmatter line, or nothing if
# the file has no well-formed "---"-delimited frontmatter block at the very top.
get_frontmatter_fields() {
    local file="$1"
    local first_line
    IFS= read -r first_line < "$file"
    [ "$first_line" = "---" ] || return 1

    local closing_line
    closing_line="$(awk 'NR>1 && $0=="---"{print NR; exit}' "$file")"
    [ -n "$closing_line" ] || return 1

    awk -v end="$closing_line" '
        NR > 1 && NR < end {
            if (match($0, /^[A-Za-z_]+:/)) {
                key = substr($0, 1, RLENGTH - 1)
                val = substr($0, RLENGTH + 1)
                gsub(/^[ \t]+/, "", val)
                gsub(/[ \t]+$/, "", val)
                print key "\t" val
            }
        }
    ' "$file"
}

# validate <raw_path> <abs_path> <tool_name>
# Prints one error per line to stdout; prints nothing if the file is clean.
validate() {
    local raw_path="$1" abs_path="$2" tool_name="${3:-}"
    local text
    text="$(cat "$abs_path")"

    local fields
    if ! fields="$(get_frontmatter_fields "$abs_path")"; then
        echo "missing or malformed frontmatter block"
        return
    fi

    local title="" item="" track="" concept="" level="" status=""
    local key val
    while IFS=$'\t' read -r key val; do
        case "$key" in
            title) title="$val" ;;
            item) item="$val" ;;
            track) track="$val" ;;
            concept) concept="$val" ;;
            level) level="$val" ;;
            status) status="$val" ;;
        esac
    done <<<"$fields"

    [ -n "$title" ] || echo "missing frontmatter field \`title\`"
    [ -n "$item" ] || echo "missing frontmatter field \`item\`"
    [ -n "$track" ] || echo "missing frontmatter field \`track\`"
    [ -n "$concept" ] || echo "missing frontmatter field \`concept\`"
    [ -n "$level" ] || echo "missing frontmatter field \`level\`"
    [ -n "$status" ] || echo "missing frontmatter field \`status\`"

    local track_num="" concept_num="" item_num=""
    if [ -n "$item" ]; then
        if [[ "$item" =~ $ITEM_ERE ]]; then
            track_num="${BASH_REMATCH[1]}"
            concept_num="${BASH_REMATCH[2]}"
            item_num="${BASH_REMATCH[3]}"
        else
            echo "\`item: $item\` is not a well-formed <track>.<concept>.<item> number"
        fi
    fi

    if [ -n "$track_num" ]; then
        local valid_items
        valid_items="$(load_valid_items)"
        if [ -n "$valid_items" ] && ! printf '%s\n' "$valid_items" | grep -qxF "$item"; then
            echo "item \`$item\` does not exist in roadmap.instructions.md -- reclassify the topic against the roadmap"
        fi

        local expected_dir expected_level
        if [ "$track_num" = "1" ]; then
            expected_dir="$(foundation_dir_for_concept "$concept_num")"
            expected_level="foundation"
        else
            expected_dir="$(specialization_dir_for_track "$track_num")"
            expected_level="specialization"
        fi

        local normalized="${raw_path//\\//}"
        if [[ "$normalized" =~ $DOC_ERE ]]; then
            local actual_dir="${BASH_REMATCH[2]}"
            if [ -n "$expected_dir" ] && [ "$actual_dir" != "$expected_dir" ]; then
                echo "item $item belongs under docs/$expected_dir/, but the file is at docs/$actual_dir/"
            fi
        fi

        if [ -n "$expected_level" ] && [ -n "$level" ] && [ "$level" != "$expected_level" ]; then
            echo "level \`$level\` does not match track \`$track_num\` (expected \`$expected_level\`)"
        fi

        local basename stem expected_prefix="$item."
        basename="$(basename "$normalized")"
        if [[ "$basename" == *.draft.md ]]; then
            stem="${basename%.draft.md}"
        else
            stem="${basename%.md}"
        fi
        if [[ "$stem" != "$item".* ]]; then
            echo "filename \`$basename\` does not start with \`$expected_prefix\` -- prefix it with the resolved item number"
        fi
    fi

    local normalized_path="${raw_path//\\//}"
    local expected_status="active"
    [[ "$normalized_path" == *.draft.md ]] && expected_status="draft"
    if [ -n "$status" ] && [ "$status" != "$expected_status" ]; then
        echo "status \`$status\` does not match file \`$(basename "$normalized_path")\` (expected \`$expected_status\`)"
    fi

    # Check 10 -- draft/approval backstop. Only on creation of a final document: a
    # correct promote still has the .draft.md on disk at this point, a skipped draft
    # stage does not. See the header for why later edits are deliberately exempt.
    if [ "$expected_status" = "active" ] && [[ "$tool_name" =~ ^(create|write)$ ]]; then
        local draft_sibling="${abs_path%.md}.draft.md"
        if [ ! -e "$draft_sibling" ]; then
            echo "final document created with no sibling \`$(basename "$draft_sibling")\` -- the draft/approval gate was skipped. Delete this file, write the draft, and promote it only after explicit approval."
        fi
    fi

    if ! [[ "$text" =~ $CITATION_ERE ]]; then
        echo "no cited external source found (a markdown link or URL) -- ground claims in the sources used, per the 'Sources' rule in generation-rules.instructions.md"
    fi

    local unknown=()
    local heading
    while IFS= read -r heading; do
        [ -n "$heading" ] || continue
        if ! is_canonical_heading "$heading"; then
            unknown+=("$heading")
        fi
    done < <(grep -E '^## ' <<<"$text" | sed -E 's/^## //; s/[[:space:]]+$//')

    if [ "${#unknown[@]}" -gt 0 ]; then
        local joined
        joined="$(IFS=', '; echo "${unknown[*]}")"
        echo "non-canonical section heading(s): $joined"
    fi
}

main() {
    local input tool_input cwd tool_name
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
    # Both payload shapes name the tool; absent means check 10 is skipped, not guessed.
    tool_name="$(jq -r '.toolName // .tool_name // empty' <<<"$input" 2>/dev/null)"
    tool_input="$(jq -c '.toolArgs // .tool_input // {}' <<<"$input" 2>/dev/null)" || { echo '{}'; return; }
    # The CLI documents toolArgs as a JSON-encoded string; the agent hooks pass
    # an object. Accept either.
    tool_input="$(jq -c 'if type == "string" then (fromjson? // {}) else . end' <<<"$tool_input" 2>/dev/null)"
    [ -n "$tool_input" ] || { echo '{}'; return; }

    cwd="$(jq -r '.cwd // empty' <<<"$input" 2>/dev/null)"
    [ -n "$cwd" ] || cwd="$(pwd)"

    local summary=""
    local raw_path normalized abs_path errors

    while IFS= read -r raw_path; do
        [ -n "$raw_path" ] || continue
        normalized="${raw_path//\\//}"
        [[ "$normalized" =~ $DOC_ERE ]] || continue

        if [[ "$raw_path" = /* ]]; then
            abs_path="$raw_path"
        else
            abs_path="$cwd/$raw_path"
        fi
        [ -f "$abs_path" ] || continue

        errors="$(validate "$raw_path" "$abs_path" "$tool_name")"
        [ -n "$errors" ] || continue

        summary+="$raw_path:"$'\n'
        while IFS= read -r line; do
            summary+="  - $line"$'\n'
        done <<<"$errors"
    done < <(extract_paths "$tool_input")

    if [ -z "$summary" ]; then
        echo '{}'
        return
    fi

    summary="${summary%$'\n'}"
    jq -n \
        --arg summary "$summary" \
        '{
            decision: "block",
            reason: ("AIV learning-material validation found issues:\n" + $summary),
            additionalContext: "Fix the frontmatter/structure issues above before continuing. See content-template.instructions.md and roadmap.instructions.md."
        }'
}

main
