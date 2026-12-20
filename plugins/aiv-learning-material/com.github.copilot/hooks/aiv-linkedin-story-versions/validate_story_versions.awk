# Per-file rule engine for validate_story_versions.sh.
#
# Reads a v2 or v3 LinkedIn story file on stdin and prints one finding per line,
# or nothing when the file is clean. The wrapper passes -v VERSION=2 or 3, taken
# from the filename. Lines prefixed `WARN: ` are advisory and never block.
#
# Enforces the contracts in skills/aiv-linkedin-story-v2/SKILL.md and
# skills/aiv-linkedin-story-v3/SKILL.md:
#
#   1. The file carries prose only -- no Source anchors, no Deferred material,
#      no scores, no recommendation. Those are reported in chat, not persisted.
#   2. Grounding: numbers in story prose must appear in the source document.
#   3. Structure: v2 has Short, Medium and Long; v3 has exactly one story.
#   4. Word bands: enforced for v2, where the image count is a factual claim;
#      advisory for v3, where the right length is a judgement.
#   5. British English, and acronyms absent from the source -- both advisory.
#
# These skills carry no anchors table, so grounding cannot be checked by reading
# quotes out of the file. It is checked against the source document directly
# instead, which is the point: the evidence stays out of the story. The scores,
# the recommendation and the deferrals are reported in chat for the same reason
# -- the file is the artifact, and none of them is part of it.
#
# The number check is tiered on purpose. A multi-digit, decimal or percentage
# figure absent from the source is a fabricated statistic and fails. A bare
# single digit fails far too easily -- a source writing "three steps" and a story
# writing "3 steps" is not an invention -- so that warns instead.
#
# Acronym checking is limited to all-caps tokens. Capitalised ordinary words
# cannot be told apart from sentence openings without parsing, and guessing
# there produces noise rather than findings.
#
# Fails open on anything it cannot confidently parse. When source_doc cannot be
# opened the grounding cross-checks are skipped alone; every structural check
# still runs.

function adderr(msg) {
    if (ecount < MAX_ERRORS) {
        ecount++
        errs[ecount] = msg
    }
}

function addwarn(msg) {
    if (wcount < MAX_ERRORS) {
        wcount++
        warns[wcount] = msg
    }
}

function trim(s) {
    gsub(/^[[:space:]]+/, "", s)
    gsub(/[[:space:]]+$/, "", s)
    return s
}

function squash(s) {
    gsub(/[[:space:]]+/, " ", s)
    return trim(s)
}

function wordcount(s,   t, arr) {
    t = squash(s)
    if (t == "") return 0
    return split(t, arr, " ")
}

function cells(s,   t, inner, n, i) {
    t = trim(s)
    if (length(t) < 2) return -1
    if (substr(t, 1, 1) != "|") return -1
    if (substr(t, length(t), 1) != "|") return -1
    inner = substr(t, 2, length(t) - 2)
    n = split(inner, cellarr, "\\|")
    for (i = 1; i <= n; i++) cellarr[i] = trim(cellarr[i])
    return n
}

# --- source document, loaded once for the grounding cross-checks ---

# Harvests every number and every all-caps acronym in a line into the two
# membership strings the story is later checked against.
function harvest(line,   rest, tok) {
    rest = line
    while (match(rest, /[0-9]+([.,][0-9]+)*/) > 0) {
        tok = substr(rest, RSTART, RLENGTH)
        rest = substr(rest, RSTART + RLENGTH)
        if (index(src_num, "|" tok "|") == 0) src_num = src_num tok "|"
    }
    rest = line
    while (match(rest, /[A-Z][A-Z0-9]+/) > 0) {
        tok = substr(rest, RSTART, RLENGTH)
        rest = substr(rest, RSTART + RLENGTH)
        if (index(src_acr, "|" tok "|") == 0) src_acr = src_acr tok "|"
    }
}

function load_source(   ln, ret, in_fm, n) {
    src_ok = 0
    src_num = "|"
    src_acr = "|"
    src_status = ""
    if (source_doc == "") {
        if (fm_end > 0) {
            addwarn("frontmatter has no `source_doc` -- the grounding cross-checks were skipped; every other check still ran")
        }
        return
    }
    ret = (getline ln < source_doc)
    if (ret < 0) {
        addwarn("source_doc `" source_doc "` could not be opened -- the grounding cross-checks were skipped; every other check still ran")
        return
    }
    src_ok = 1
    in_fm = 0
    n = 0
    while (ret > 0) {
        n++
        if (n == 1 && ln == "---") {
            in_fm = 1
        } else if (in_fm && ln == "---") {
            in_fm = 0
        } else if (in_fm && ln ~ /^status:[[:space:]]*/) {
            src_status = ln
            sub(/^status:[[:space:]]*/, "", src_status)
            src_status = trim(src_status)
        } else {
            harvest(ln)
        }
        ret = (getline ln < source_doc)
    }
    close(source_doc)

    if (src_status != "" && src_status != "active") {
        adderr("source_doc `" source_doc "` has status `" src_status "` -- a story may only be built from an approved, active document")
    }
}

# --- grounding, checked against the source rather than against written evidence ---

function check_numbers(ctx, line,   rest, tok) {
    if (!src_ok) return
    rest = line
    while (match(rest, /[0-9]+([.,][0-9]+)*/) > 0) {
        tok = substr(rest, RSTART, RLENGTH)
        rest = substr(rest, RSTART + RLENGTH)
        if (index(src_num, "|" tok "|") > 0) continue
        if (length(tok) > 1) {
            adderr(ctx ": the figure `" tok "` does not appear in the source document -- every number comes from the document, never from general knowledge")
        } else {
            addwarn(ctx ": the digit `" tok "` does not appear in the source document -- check it is not an invented count")
        }
    }
}

function check_acronyms(ctx, line,   rest, tok) {
    if (!src_ok) return
    rest = line
    while (match(rest, /[A-Z][A-Z0-9]+/) > 0) {
        tok = substr(rest, RSTART, RLENGTH)
        rest = substr(rest, RSTART + RLENGTH)
        if (index(src_acr, "|" tok "|") > 0) continue
        addwarn(ctx ": `" tok "` does not appear in the source document -- check it was not introduced from outside it")
    }
}

function spellcheck(ctx, s,   i, n, pat, brit, lower, found) {
    n = split(AMERICAN, pat, ",")
    split(BRITISH, brit, ",")
    lower = tolower(s)
    for (i = 1; i <= n; i++) {
        if (match(lower, "(^|[^a-z])" pat[i] "([^a-z]|$)") == 0) continue
        found = substr(lower, RSTART, RLENGTH)
        gsub(/[^a-z]/, "", found)
        addwarn(ctx ": American spelling `" found "` -- these stories are written in British English; prefer `" brit[i] "`")
    }
}

# --- story sections ---

function band_lo(size) {
    if (size == "Short") return 110
    if (size == "Medium") return 220
    if (size == "Long") return 330
    return 110
}

function band_hi(size) {
    if (size == "Short") return 140
    if (size == "Medium") return 280
    if (size == "Long") return 420
    return 280
}

function images_for(size) {
    if (size == "Short") return "one image"
    if (size == "Medium") return "two images"
    return "three images"
}

function flush_story(   lo, hi) {
    if (story == "") { reset_story(); return }

    if (VERSION == 2) {
        lo = band_lo(story); hi = band_hi(story)
        if (prose_words < lo || prose_words > hi) {
            adderr(story ": " prose_words " words -- " story " is " images_for(story) ", which holds " lo "-" hi)
        }
    } else {
        if (prose_words < 110) {
            addwarn(story ": " prose_words " words -- under 110; too short to stand on its own, and the band is 110-280")
        } else if (prose_words > 280) {
            addwarn(story ": " prose_words " words -- over 280; the band is 110-280, and shorter is better wherever the idea survives it")
        }
    }
    reset_story()
}

function reset_story() {
    story = ""
    prose_words = 0
}

BEGIN {
    MAX_ERRORS = 60
    ecount = 0
    wcount = 0
    src_ok = 0
    src_num = "|"
    src_acr = "|"
    source_doc = ""
    story = ""
    prose_words = 0
    story_count = 0
    if (VERSION != 2 && VERSION != 3) VERSION = 3

    AMERICAN = "summariz(e|es|ed|ing),summarization,organiz(e|es|ed|ing|ation)," \
               "optimiz(e|es|ed|ing|ation),behavior(s)?,color(s|ed|ing)?," \
               "analyz(e|es|ed|ing),recogniz(e|es|ed|ing),prioritiz(e|es|ed|ing)," \
               "center(s|ed|ing)?,defense(s)?,catalog(s|ed|ing)?"
    BRITISH  = "summarise,summarisation,organise,optimise,behaviour,colour," \
               "analyse,recognise,prioritise,centre,defence,catalogue"
}

{
    lines[NR] = $0
}

END {
    nlines = NR

    # --- frontmatter ---
    if (nlines >= 1 && lines[1] == "---") {
        for (i = 2; i <= nlines; i++) {
            if (lines[i] == "---") break
            if (lines[i] ~ /^source_doc:[[:space:]]*/) {
                source_doc = lines[i]
                sub(/^source_doc:[[:space:]]*/, "", source_doc)
                source_doc = trim(source_doc)
            }
        }
        fm_end = i
    } else {
        addwarn("no frontmatter -- the file opens with source_doc, item, title and generated")
        fm_end = 0
    }

    load_source()

    # --- body ---
    for (i = fm_end + 1; i <= nlines; i++) {
        line = lines[i]

        # Check 1. Evidence must not be written into the story.
        if (line ~ /^#+[[:space:]]+Source anchors/) {
            adderr("a `Source anchors` section is present -- anchors are reported in chat, not written to the file")
            continue
        }

        if (line ~ /^## Short/)  { flush_story(); story = "Short";  seen[story]++; story_count++; continue }
        if (line ~ /^## Medium/) { flush_story(); story = "Medium"; seen[story]++; story_count++; continue }
        if (line ~ /^## Long/)   { flush_story(); story = "Long";   seen[story]++; story_count++; continue }
        if (line ~ /^## Story/)  { flush_story(); story = "Story";  seen[story]++; story_count++; continue }
        if (line ~ /^#+[[:space:]]+Recommendation/) {
            adderr("a `Recommendation` section is present -- the recommendation is reported in chat, not written to the file")
            continue
        }
        if (line ~ /^#+[[:space:]]+Deferred material/) {
            adderr("a `Deferred material` section is present -- deferrals are reported in chat, not written to the file")
            continue
        }
        if (line ~ /^#/) { flush_story(); continue }

        # --- score lines ---
        if (line ~ /^\*\*Score:\*\*/) {
            adderr("a `**Score:**` line is present -- scores are reported in chat, not written to the file")
            continue
        }

        # --- tables ---
        if (line ~ /^[[:space:]]*\|/) {
            n = cells(line)
            if (n > 0) {
                for (c = 1; c <= n; c++) {
                    if (cellarr[c] == "Quote") {
                        adderr("a table with a Quote column is present -- quotes are reported in chat, not written to the file")
                        break
                    }
                }
            }
            continue
        }

        # --- story prose ---
        # Headings, score lines and tables are handled above. The Concept line is
        # metadata, not prose, so it is not counted or cross-checked.
        if (line ~ /^\*\*Concept:\*\*/) continue
        if (story != "") {
            prose_words += wordcount(line)
            check_numbers(story, line)
            check_acronyms(story, line)
            spellcheck(story, line)
        }
    }

    flush_story()

    # --- structure ---
    if (VERSION == 2) {
        nsizes = split("Short Medium Long", sizes, " ")
        for (s = 1; s <= nsizes; s++) {
            if (!(sizes[s] in seen)) {
                adderr("no `## " sizes[s] "` section -- version 2 tells the same concept at all three lengths")
            } else if (seen[sizes[s]] > 1) {
                adderr(seen[sizes[s]] " `## " sizes[s] "` sections -- each length appears exactly once")
            }
        }
        if ("Story" in seen) {
            adderr("a `## Story` section is present -- version 2 labels its stories Short, Medium and Long")
        }
    } else {
        if (story_count != 1) {
            adderr(story_count " stories -- version 3 writes exactly one")
        }
    }

    for (i = 1; i <= ecount; i++) print errs[i]
    for (i = 1; i <= wcount; i++) print "WARN: " warns[i]
}
