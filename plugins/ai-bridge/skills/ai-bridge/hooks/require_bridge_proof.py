#!/usr/bin/env python3
"""Claude Code PreToolUse hook for ExitPlanMode: no plan goes to the user before a reviewer approved it.

Once ai-bridge is used in a session, ExitPlanMode is blocked unless the latest review of the plan's
current content, by Copilot or Claude, is APPROVE in the outcomes log (a later CHANGES from either tool
blocks), and every delegate job started in this session ended `finished`.
Set AI_BRIDGE_PLAN_REVIEWERS to `claude` or `copilot` to count reviews by that tool only. A value that
names any other tool denies, so a typo never widens the check.
It guards against forgetting a review, not against someone who edits the log on purpose.

Allow: exit 0 and print nothing. Deny: exit 0 and print the PreToolUse JSON with "deny" and a reason.
All log reading and hashing is done by `ai_bridge.py proof`, so the hook and the script always use the
same project key and the same plan hash. Stdlib only, Python 3.9.

Order of checks:
  1. bridge use: a bridge call in this session's transcript (a typed /ai-bridge, a Skill call named
     ai-bridge, or a Bash call that runs ai_bridge.py review|discuss|delegate). A plain mention in text
     does not count. This session's delegate jobs are the ids in the results of its own delegate calls.
     The outcomes log is shared by every session in the project folder, so it is not used while the
     transcript can be read: another session's bridge use or job never blocks this one. Only when the
     transcript can't be read or parsed does the log since the session start decide; the session start
     is then the transcript file's creation time. Bridge use inside a subagent is not in this transcript.
  2. plan content: the file at tool_input.planFilePath, else tool_input.plan, else the last plan file
     written under ~/.claude/plans/ according to the transcript. When both the file and tool_input.plan
     are given and their normalised hashes differ, deny: the user would see text that was not reviewed.
  3. proof: `proof --plan-sha256 <hash> --jobs <jobs started this session>`, plus `--by <tool>` when
     AI_BRIDGE_PLAN_REVIEWERS names one. The value is a comma list, matched without case or spaces; both
     names, or none, mean either tool. A name that is not claude or copilot denies once use is known.

Failure rules:
  - No use in the transcript (or, when it can't be read, none in the log since the session start): allow.
  - Use can't be known (no transcript path, or the transcript can't be read and even stat fails, or the
    log can't be read and the transcript shows no use): allow with a warning on stderr.
  - Use is known but the check can't run (including when the session's delegate jobs can't be listed,
    or the outcomes log is too long to read back to the session start): deny. An unexpected error follows the same rules.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "scripts", "ai_bridge.py")
CALL_TIMEOUT = 8          # seconds per `proof` call; at most 3 calls, so the hook ends within its 30 s limit
NO_PROOF = 18             # the exit code `proof` uses for "checked, and there is no proof"
BASH_RE = re.compile(r"ai_bridge\.py[\"']?\s+(review|discuss|delegate)\b")
JOB_STARTED_RE = re.compile(r"job started: (\d{8}-\d{6}-[0-9a-f]{8})\b")
TYPED_RE = re.compile(r"<command-name>\s*/ai-bridge\s*</command-name>")
PLAN_TOOLS = ("Write", "Edit", "MultiEdit")
REVIEWERS = ("claude", "copilot")


class NoPlatformLayer:
    """Stands in when bridge_platform.py can't be loaded. It only lets the hook see bridge use. `proof` needs
    the same file, so once use is known the check can't run and the plan is denied."""
    SHELL_TOOLS = ("Bash", "PowerShell")

    @staticmethod
    def setup_stdio():
        pass

    @staticmethod
    def inside(path, base):
        return path == base or path.startswith(base + os.sep)

    @staticmethod
    def creation_time(st):
        return st.st_mtime

    @staticmethod
    def script_command(cwd, script, rest):
        return f"python3 {script} {rest(str)}"


def load_platform_layer():
    """Load the module that holds what differs between operating systems, from the scripts folder."""
    try:
        sys.path.insert(0, os.path.dirname(SCRIPT))
        import bridge_platform
        return bridge_platform
    except Exception as exc:
        warn(f"cannot load bridge_platform.py ({type(exc).__name__}: {exc})")
        return NoPlatformLayer


platform_layer = NoPlatformLayer  # main() replaces it


class CheckFailed(Exception):
    """`proof` could not run, or gave an answer the hook can't read."""


class PlanMismatch(Exception):
    """The plan text in tool_input differs from the plan file at planFilePath."""


def warn(text):
    print(f"ai-bridge hook: warning: {text}", file=sys.stderr)


def allow():
    return None


def deny(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def run_proof(args, stdin=None):
    """Run `ai_bridge.py proof`. Return (code, stdout, stderr). Raise CheckFailed if it can't run."""
    if not os.path.isfile(SCRIPT):
        raise CheckFailed(f"the bridge script is missing: {SCRIPT}")
    try:
        proc = subprocess.run([sys.executable, SCRIPT, "proof"] + args, input=stdin,
                              stdin=None if stdin is not None else subprocess.DEVNULL,
                              capture_output=True, timeout=CALL_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as exc:
        raise CheckFailed(f"`proof` did not run: {exc}")
    out = proc.stdout.decode("utf-8", errors="replace")
    err = proc.stderr.decode("utf-8", errors="replace")
    return proc.returncode, out, err


def user_texts(content):
    if isinstance(content, str):
        return [content]
    if isinstance(content, list):
        return [b.get("text") for b in content
                if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)]
    return []


def typed_command(text):
    stripped = text.lstrip()
    return bool(TYPED_RE.search(text)) or stripped == "/ai-bridge" or stripped.startswith(("/ai-bridge ", "/ai-bridge\n"))


def result_text(content):
    """The text of a tool_result's content: a string, or a list of text blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text") for b in content
                         if isinstance(b, dict) and isinstance(b.get("text"), str))
    return ""


def is_bridge_call(name, tool_input):
    if name == "Skill":
        skill = tool_input.get("skill")
        return isinstance(skill, str) and (skill == "ai-bridge" or skill.endswith(":ai-bridge"))
    if name in platform_layer.SHELL_TOOLS:
        command = tool_input.get("command")
        return isinstance(command, str) and bool(BASH_RE.search(command))
    return False


def read_transcript(path, plans_dir):
    """Parse the transcript line by line; bad lines are skipped. Raise OSError if it can't be read.

    Return {"first_time": str or None, "used": bool, "plan_file": str or None, "jobs": [str]}.
    jobs are the delegate jobs this session started: the ids in the results of its own delegate calls.
    """
    found = {"first_time": None, "used": False, "plan_file": None, "jobs": []}
    delegate_calls = set()
    parsed = 0
    with open(path, "rb") as fh:
        for raw in fh:
            try:
                row = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                continue
            if not isinstance(row, dict):
                continue
            parsed += 1
            if found["first_time"] is None and isinstance(row.get("timestamp"), str):
                found["first_time"] = row["timestamp"]
            message = row.get("message")
            if not isinstance(message, dict):
                continue
            content = message.get("content")
            if row.get("type") == "user" and not row.get("isMeta"):
                if any(typed_command(t) for t in user_texts(content)):
                    found["used"] = True
            if row.get("type") == "user" and isinstance(content, list):
                for block in content:
                    if (isinstance(block, dict) and block.get("type") == "tool_result"
                            and block.get("tool_use_id") in delegate_calls):
                        for job in JOB_STARTED_RE.findall(result_text(block.get("content"))):
                            if job not in found["jobs"]:
                                found["jobs"].append(job)
            if row.get("type") != "assistant" or not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                name, tool_input = block.get("name"), block.get("input")
                if not isinstance(tool_input, dict):
                    continue
                if is_bridge_call(name, tool_input):
                    found["used"] = True
                    match = BASH_RE.search(tool_input.get("command") or "") if name != "Skill" else None
                    if match and match.group(1) == "delegate" and isinstance(block.get("id"), str):
                        delegate_calls.add(block["id"])
                target = tool_input.get("file_path")
                if name in PLAN_TOOLS and isinstance(target, str):
                    real = os.path.realpath(os.path.expanduser(target))
                    if real != plans_dir and platform_layer.inside(real, plans_dir):
                        found["plan_file"] = real
    if parsed == 0:
        raise OSError("no line of the transcript could be parsed")
    return found


def birth_time(path):
    """The transcript file's creation time as UTC whole seconds, or None if stat fails.

    macOS and Windows have it. Elsewhere this falls back to st_mtime, the last modification
    time, which is later than the creation time and so can narrow the window (log lines between the
    session start and the last write would not count as use).
    """
    try:
        st = os.stat(path)
    except (OSError, TypeError, ValueError):
        return None
    return dt.datetime.fromtimestamp(platform_layer.creation_time(st), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log_since(cwd, first_time):
    """Return (lines, jobs, cut) from the outcomes log since first_time. Raise CheckFailed if it can't run.

    cut is True when the log is so long that `proof` could not read back to first_time."""
    code, out, err = run_proof(["--cwd", cwd, "--since", first_time])
    if code != 0:
        raise CheckFailed(f"`proof --since` ended with code {code}: {err.strip()[:300]}")
    try:
        info = json.loads(out)
        return int(info["lines"]), [j for j in info["jobs"] if isinstance(j, str)], info.get("cut") is True
    except (ValueError, KeyError, TypeError) as exc:
        raise CheckFailed(f"`proof --since` gave an answer the hook can't read: {exc}")


def plan_hash(tool_input, transcript):
    """Return (hash, where) of the current plan, or (None, None) if the plan content can't be found."""
    path = tool_input.get("planFilePath")
    text = tool_input.get("plan")
    has_text = isinstance(text, str) and bool(text.strip())
    if isinstance(path, str) and path and os.path.isfile(path):
        # The file is what a review sends with --file. The user sees the plan text, so when both are
        # given they must be the same plan, or the user could see text that was never reviewed.
        digest = hash_of(["--hash-file", path])
        if has_text and hash_of(["--hash-file", "-"], text.encode("utf-8")) != digest:
            raise PlanMismatch(path)
        return digest, path
    if has_text:
        return hash_of(["--hash-file", "-"], text.encode("utf-8")), "the plan text"
    if transcript and transcript["plan_file"] and os.path.isfile(transcript["plan_file"]):
        return hash_of(["--hash-file", transcript["plan_file"]]), transcript["plan_file"]
    return None, None


def hash_of(args, stdin=None):
    code, out, err = run_proof(args, stdin)
    digest = out.strip()
    if code != 0 or not re.match(r"^[0-9a-f]{64}$", digest):
        raise CheckFailed(f"`proof --hash-file` ended with code {code}: {err.strip()[:300]}")
    return digest


def plan_reviewer():
    """Read AI_BRIDGE_PLAN_REVIEWERS. Return (tool, None) when one tool's reviews count, (None, None) for
    either tool, or (None, value) when the value names something other than claude or copilot."""
    value = os.environ.get("AI_BRIDGE_PLAN_REVIEWERS") or ""
    names = {name.strip() for name in value.strip().lower().split(",")} - {""}
    if not names <= set(REVIEWERS):
        return None, value
    return (names.pop() if len(names) == 1 else None), None


def reviewer_name(by):
    return {"claude": "Claude", "copilot": "Copilot"}.get(by, "Copilot or Claude")


def how_to_fix(where, cwd=None, by=None):
    """The fix text. The command starts with `cd <project folder> &&`, so the review is logged for the
    project this hook checks, whatever folder the shell is in."""
    def review(target):
        def rest(quote):
            plan = quote(where) if where and where != "the plan text" else "<plan file>"
            return f"review --to {target} --topic <topic> --file {plan} --prompt \"<instructions>\""
        return platform_layer.script_command(cwd, SCRIPT, rest)
    copilot = review("copilot")
    claude = review("claude --claude-model <a model different from the one that wrote the plan>")
    command = {"copilot": copilot, "claude": claude}.get(by, f"{copilot}, or {claude}")
    return (f"What to do: send the plan file unchanged for review: {command}. "
            f"Fix the plan until the latest review by {reviewer_name(by)} is APPROVE, then call ExitPlanMode again. A delegate job that is still running must be stopped or finish first; a job that ended without finishing is cleared by a review of the plan made after it ended. Show the user "
            f"the `proof` result line and the verdict.")


def decide(data, state):
    if not isinstance(data, dict):
        warn("the hook input is not a JSON object; allowing")
        return allow()
    if data.get("tool_name") != "ExitPlanMode":
        return allow()
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    cwd = data.get("cwd") if isinstance(data.get("cwd"), str) and os.path.isdir(data["cwd"]) else os.getcwd()
    state["cwd"] = cwd
    by, bad_reviewers = plan_reviewer()
    state["by"] = by
    plans_dir = os.path.realpath(os.path.expanduser("~/.claude/plans"))

    transcript, since = None, None
    path = data.get("transcript_path")
    try:
        if not isinstance(path, str) or not path:
            raise OSError("the hook input has no transcript_path")
        transcript = read_transcript(path, plans_dir)
        since = transcript["first_time"]
    except OSError as exc:
        # The file may still exist: then its creation time stands in for the session start.
        since = birth_time(path) if isinstance(path, str) and path else None
        warn(f"cannot read the transcript ({exc}); "
             + ("using the transcript file's creation time as the session start" if since else
                "and cannot find when the session started"))

    # 1. Bridge use. When the transcript was read, it alone decides use and lists this session's delegate
    # jobs: the outcomes log is shared by every session in the project folder, so its lines can belong to
    # another session. The log counts only when the transcript can't be read and the start time is known.
    lines, jobs, cut, log_known = 0, [], False, False
    if transcript is not None:
        jobs, log_known = list(transcript["jobs"]), True
    elif since:
        try:
            lines, jobs, cut = log_since(cwd, since)
            log_known = True
        except CheckFailed as exc:
            warn(f"cannot read the outcomes log: {exc}")
    used = transcript["used"] if transcript is not None else lines > 0
    if not used:
        if transcript is None or not log_known:
            warn("cannot tell whether ai-bridge was used in this session; allowing")
        return allow()
    state["used"] = True
    if bad_reviewers is not None:
        # A mistyped restriction must not quietly widen the check to either tool.
        return deny(f"ai-bridge guardrail: AI_BRIDGE_PLAN_REVIEWERS={bad_reviewers!r} holds a name that is not claude or copilot. "
                    "Accepted values: claude, copilot, or claude,copilot (either tool, the same as leaving it "
                    "unset). Ask the user to fix the setting in the environment Claude Code runs in.")
    if not log_known:
        # The transcript shows use, but the session's delegate jobs can't be listed, so they can't be checked.
        return deny("ai-bridge guardrail: this session used ai-bridge, but the check could not run: cannot list "
                    "this session's delegate jobs (the transcript has no usable start time, or the outcomes log "
                    "could not be read). Check each job with `status <job-id>`, then ask the user how to go on.")
    if cut:
        # Part of the session is past the end of what `proof` reads, so a delegate job may be missed.
        return deny("ai-bridge guardrail: this session used ai-bridge, but the outcomes log is too long to check "
                    "this session: its start is older than the last 5,000 lines `proof` reads, so a delegate job "
                    "could be missed. Ask the user how to go on: start a fresh session, or turn the guardrail off "
                    "with ./install.sh --uninstall-hook.")

    # 2. Plan content.
    try:
        digest, where = plan_hash(tool_input, transcript)
    except PlanMismatch as exc:
        return deny(f"ai-bridge guardrail: the plan shown differs from the plan file ({exc}). The user must only "
                    "see reviewed text. Put the plan you want to show in that file. " + how_to_fix(str(exc), cwd, by))
    except CheckFailed as exc:
        return deny(f"ai-bridge guardrail: this session used ai-bridge, but the plan check could not run: {exc}. "
                    + how_to_fix(None, cwd, by))
    if digest is None:
        return deny("ai-bridge guardrail: this session used ai-bridge, but the hook cannot determine the plan "
                    "content (no planFilePath, no plan text, and no plan file in the transcript). "
                    + how_to_fix(None, cwd, by))

    # 3. Proof for the plan and every delegate job started in this session.
    args = ["--cwd", cwd, "--plan-sha256", digest]
    if by:
        args += ["--by", by]
    if jobs:
        args += ["--jobs", ",".join(jobs)]
    try:
        code, out, err = run_proof(args)
    except CheckFailed as exc:
        return deny(f"ai-bridge guardrail: this session used ai-bridge, but the proof check could not run: {exc}. "
                    + how_to_fix(where, cwd, by))
    if code == 0:
        return allow()
    text = " ".join(err.split())
    text = text.replace("ai-bridge: NO_PROOF: ", "", 1)
    if code == NO_PROOF:
        return deny(f"ai-bridge guardrail: this session used ai-bridge, so the latest review of the plan's "
                    f"current content ({where}), by {reviewer_name(by)}, must be APPROVE before you present it. Proof failed: {text}. " + how_to_fix(where, cwd, by))
    return deny(f"ai-bridge guardrail: this session used ai-bridge, but the proof check could not run "
                f"(code {code}): {text[:300]}. " + how_to_fix(where, cwd, by))


def main():
    global platform_layer
    state = {"used": False}
    platform_layer = load_platform_layer()
    try:
        platform_layer.setup_stdio()
        try:
            data = json.loads(sys.stdin.read())
        except ValueError as exc:
            warn(f"the hook input is not JSON ({exc}); allowing")
            return 0
        decision = decide(data, state)
    except Exception as exc:  # the same two rules: deny only once bridge use is known
        if not state["used"]:
            warn(f"unexpected error before bridge use was known ({type(exc).__name__}: {exc}); allowing")
            return 0
        decision = deny(f"ai-bridge guardrail: this session used ai-bridge, but the plan check could not run "
                        f"({type(exc).__name__}: {exc}). " + how_to_fix(None, state.get("cwd"), state.get("by")))
    if decision is not None:
        print(json.dumps(decision))
    return 0


if __name__ == "__main__":
    sys.exit(main())
