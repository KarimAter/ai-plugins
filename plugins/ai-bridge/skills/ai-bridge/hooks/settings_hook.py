#!/usr/bin/env python3
"""Add or remove the ai-bridge plan hook in the user-level Claude Code settings.json.

  settings_hook.py check     --settings PATH
  settings_hook.py install   --settings PATH --command CMD --hook-path FILE [--timeout 30] --backup-dir DIR [--yes]
  settings_hook.py uninstall --settings PATH --hook-path FILE --backup-dir DIR

A hook is ours only when its command runs FILE, the installed require_bridge_proof.py. A user's own hook
with the same file name in another folder is left alone.

It edits the file as JSON, never as text. It keeps every other key and hook, adds the entry once, and
updates it in place if the command or timeout changed. It backs the file up first, writes a temp file
and renames it, keeps the file mode, and writes the target of a symlink so the link stays. On invalid
JSON or an unusual hooks shape it stops and changes nothing. install.sh calls it. Stdlib only.
"""
import argparse
import copy
import datetime as dt
import difflib
import json
import os
import shlex
import shutil
import sys
import tempfile

MARK = "require_bridge_proof.py"
MATCHER = "ExitPlanMode"


class Stop(Exception):
    pass


def load(path):
    """Return the settings as a dict ({} if the file does not exist). Raise Stop if it can't be used."""
    if not os.path.lexists(path):
        return {}
    if os.path.islink(path) and not os.path.exists(path):
        raise Stop(f"{path} is a link to a missing file ({os.readlink(path)}). Fix or remove the link, "
                   "or use --no-hooks.")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise Stop(f"{path} is not valid JSON ({exc}). Fix it, or use --no-hooks.")
    check_shape(path, data)
    return data


def check_shape(path, data):
    """Stop on any shape this script does not know how to edit safely."""
    def odd(what):
        raise Stop(f"{path}: {what}, which this installer does not know how to edit. Add the hook by hand "
                   "(see README.md), or use --no-hooks.")
    if not isinstance(data, dict):
        odd("the top level is not an object")
    if "hooks" not in data:
        return
    if not isinstance(data["hooks"], dict):
        odd('"hooks" is not an object')
    groups = data["hooks"].get("PreToolUse", [])
    if not isinstance(groups, list):
        odd('"hooks.PreToolUse" is not a list')
    for group in groups:
        if not isinstance(group, dict):
            odd('"hooks.PreToolUse" holds an entry that is not an object')
        if "matcher" in group and not isinstance(group["matcher"], str):
            odd('a "hooks.PreToolUse" entry has a matcher that is not text')
        hooks = group.get("hooks", [])
        if not isinstance(hooks, list) or not all(isinstance(h, dict) for h in hooks):
            odd('a "hooks.PreToolUse" entry has "hooks" that is not a list of objects')


HOOK_PATH = None  # set by main() from --hook-path


def is_ours(hook):
    """True when the hook's command runs the installed hook file HOOK_PATH (one word of the command)."""
    command = hook.get("command")
    if not isinstance(command, str) or MARK not in command or not HOOK_PATH:
        return False
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    want = os.path.realpath(HOOK_PATH)
    return any(w == HOOK_PATH or (os.path.isabs(w) and os.path.realpath(w) == want) for w in words)


def without_ours(data):
    """Return a copy with every one of our hooks removed, and the containers we emptied removed too."""
    new = copy.deepcopy(data)
    hooks = new.get("hooks")
    if not isinstance(hooks, dict) or not isinstance(hooks.get("PreToolUse"), list):
        return new
    kept = []
    for group in hooks["PreToolUse"]:
        inner = group.get("hooks", [])
        left = [h for h in inner if not is_ours(h)]
        if len(left) != len(inner):
            if not left:
                continue  # the group held only our hook
            group["hooks"] = left
        kept.append(group)
    if len(kept) != len(hooks["PreToolUse"]):
        hooks["PreToolUse"] = kept
        if not kept:
            del hooks["PreToolUse"]
            if not hooks:
                del new["hooks"]
    return new


def with_ours(data, command, timeout):
    """Return a copy with our entry present exactly once, updated in place if it was there."""
    new = copy.deepcopy(data)
    groups = new.setdefault("hooks", {}).setdefault("PreToolUse", [])
    wanted = {"type": "command", "command": command, "timeout": timeout}
    first = next((h for g in groups if g.get("matcher") == MATCHER for h in g.get("hooks", []) if is_ours(h)), None)
    if first is None:
        new = without_ours(new)  # a copy under another matcher is not ours to keep
        new.setdefault("hooks", {}).setdefault("PreToolUse", []).append({"matcher": MATCHER, "hooks": [wanted]})
        return new
    first.update(wanted)
    kept = []
    for group in groups:  # drop any second copy; keep a group that still holds other hooks
        inner = group.get("hooks", [])
        left = [h for h in inner if h is first or not is_ours(h)]
        if inner and not left:
            continue
        if len(left) != len(inner):
            group["hooks"] = left
        kept.append(group)
    new["hooks"]["PreToolUse"] = kept
    return new


def show_diff(path, old, new):
    a = (json.dumps(old, indent=2, ensure_ascii=False) + "\n").splitlines(keepends=True) if old else []
    b = (json.dumps(new, indent=2, ensure_ascii=False) + "\n").splitlines(keepends=True)
    sys.stdout.writelines(difflib.unified_diff(a, b, path + " (before)", path + " (after)"))


def save(path, data, backup_dir):
    """Back up, then write a temp file next to the real file and rename it over. Keep mode and symlinks."""
    target = os.path.realpath(path) if os.path.islink(path) else path
    mode = 0o600
    if os.path.exists(target):
        mode = os.stat(target).st_mode & 0o7777
        os.makedirs(backup_dir, exist_ok=True)
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = os.path.join(backup_dir, f"settings-{stamp}.json")
        n = 1
        while os.path.exists(backup):
            n += 1
            backup = os.path.join(backup_dir, f"settings-{stamp}-{n}.json")
        shutil.copy2(target, backup)
        print(f"Backed up {path} to {backup}")
    folder = os.path.dirname(target) or "."
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".settings.json.ai-bridge-", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, target)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def ask(question):
    print(question, end=" ", flush=True)
    answer = sys.stdin.readline().strip().lower()
    return answer in ("y", "yes")


def main(argv=None):
    p = argparse.ArgumentParser(prog="settings_hook.py")
    p.add_argument("action", choices=["check", "install", "uninstall"])
    p.add_argument("--settings", required=True)
    p.add_argument("--command")
    p.add_argument("--timeout", type=int, default=30)
    p.add_argument("--backup-dir")
    p.add_argument("--hook-path", help="the installed require_bridge_proof.py; only a hook that runs it is ours")
    p.add_argument("--yes", action="store_true")
    args = p.parse_args(argv)
    global HOOK_PATH
    if args.action != "check" and not args.hook_path:
        p.error(f"{args.action} needs --hook-path")
    HOOK_PATH = os.path.abspath(args.hook_path) if args.hook_path else None
    path = args.settings
    try:
        old = load(path)
        if args.action == "check":
            return 0
        if args.action == "install":
            if not args.command or not args.backup_dir:
                p.error("install needs --command and --backup-dir")
            new = with_ours(old, args.command, args.timeout)
            if new == old:
                print(f"The plan hook is already in {path}; nothing to change.")
                return 0
            print(f"The plan hook step adds one PreToolUse entry for ExitPlanMode to {path}:")
            show_diff(path, old, new)
            if not args.yes:
                if not sys.stdin.isatty():
                    print("No terminal to ask, so the plan hook step was skipped. Run ./install.sh --yes to add it, "
                          "or --no-hooks to stop this message.")
                    return 0
                if not ask(f"Apply this change to {path}? [y/N]"):
                    print("Skipped the plan hook step. Nothing in settings.json was changed.")
                    return 0
            save(path, new, args.backup_dir)
            print(f"Added the plan hook to {path}.")
            return 0
        if not args.backup_dir:
            p.error("uninstall needs --backup-dir")
        new = without_ours(old)
        if new == old:
            print(f"No ai-bridge plan hook in {path}; nothing to change.")
            return 0
        show_diff(path, old, new)
        save(path, new, args.backup_dir)
        print(f"Removed the plan hook from {path}.")
        return 0
    except Stop as exc:
        print(f"settings_hook.py: {exc} Nothing was changed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
