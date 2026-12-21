"""Tests for the platform layer, the bridge and the plan hook. They run on Windows, macOS and Linux.

    python -m unittest discover -s plugins/ai-bridge/tests

No network and no AI call: fake_tool.py stands in for the other tool, and AI_BRIDGE_HOME is a temp folder.
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

TESTS = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(TESTS)
SKILL = os.path.join(PLUGIN, "skills", "ai-bridge")
SCRIPT = os.path.join(SKILL, "scripts", "ai_bridge.py")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import ai_bridge as bridge  # noqa: E402
import bridge_platform as layer  # noqa: E402

WINDOWS = layer.IS_WINDOWS
windows_only = unittest.skipUnless(WINDOWS, "Windows only")
posix_only = unittest.skipIf(WINDOWS, "macOS and Linux only")
ARABIC = "\u062e\u0637\u0629: \u0645\u0631\u062d\u0628\u0627 \u2192 done"


def wait_for(check, seconds=20):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        found = check()
        if found:
            return found
        time.sleep(0.05)
    return check()


def find_sh():
    """sh on macOS and Linux. On Windows only Git's own, never WSL's bash."""
    if not WINDOWS:
        return "/bin/sh"
    git = shutil.which("git")
    base = os.path.dirname(git) if git else ""
    for _ in range(3):  # git.exe is in cmd, bin or mingw64\bin
        base = os.path.dirname(base)
        path = os.path.join(base, "bin", "sh.exe")
        if os.path.isfile(path):
            return path
    return None


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="ai bridge test "))  # the space is on purpose
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = os.path.join(self.tmp, "bridge")
        self.repo = os.path.join(self.tmp, "repo")
        os.mkdir(self.repo)
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("AI_BRIDGE", "FAKE_", "CLAUDECODE"))}
        self.env.update(AI_BRIDGE_HOME=self.home, PYTHONDONTWRITEBYTECODE="1")

    def path(self, *parts):
        return os.path.join(self.tmp, *parts)

    def write(self, name, text):
        with open(self.path(name), "w", encoding="utf-8") as fh:
            fh.write(text)
        return self.path(name)

    def python(self, *args):
        return subprocess.run([sys.executable, *args], env=self.env, cwd=self.repo, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)

    def bridge(self, *args, script=SCRIPT):
        """Run the bridge and return (exit code, stdout, stderr), decoded with no newline translation."""
        run = self.python(script, *args)
        return run.returncode, run.stdout.decode("utf-8"), run.stderr.decode("utf-8")

    def fake(self, name="claude"):
        """Install fake_tool.py under the tool's name: a script on POSIX, an npm package on Windows."""
        folder = self.path("tools")
        fake = os.path.join(TESTS, "fake_tool.py")
        if WINDOWS:
            package = os.path.join(folder, "node_modules", *layer.NPM_PACKAGES[name])
            os.makedirs(package)
            with open(os.path.join(package, "package.json"), "w") as fh:
                json.dump({"bin": {name: "cli.js"}}, fh)
            with open(os.path.join(package, "cli.js"), "w") as fh:
                fh.write("const r = require('child_process').spawnSync(%s, [%s, ...process.argv.slice(2)], "
                         "{stdio: 'inherit'});\nprocess.exit(r.status);\n" % (json.dumps(sys.executable), json.dumps(fake)))
            path = os.path.join(folder, name + ".cmd")
            with open(path, "w") as fh:
                fh.write("@echo THE .CMD FILE WAS RUN\n@exit /b 99\n")
            reason = layer.unusable_reason(path)
            if reason:
                self.skipTest(f"no usable node.exe for the fake tool: {reason}")
        else:
            os.makedirs(folder)
            path = os.path.join(folder, name)
            with open(path, "w") as fh:
                fh.write(f"#!/bin/sh\nexec '{sys.executable}' '{fake}' \"$@\"\n")
            os.chmod(path, 0o700)
        self.env["AI_BRIDGE_" + name.upper()] = path
        self.env["FAKE_LOG"] = self.path("fake.log")
        return path

    def sent(self):
        with open(self.path("fake.log"), encoding="utf-8") as fh:
            return [json.loads(line) for line in fh]

    def pids(self):
        self.assertTrue(wait_for(lambda: os.path.exists(self.path("pids"))), "the fake tool did not start")
        with open(self.path("pids")) as fh:
            return json.load(fh)

    def assertGone(self, pids):
        self.assertTrue(wait_for(lambda: not any(layer.pid_alive(p) for p in pids)), "a process is still alive")


HOLD = ("import sys, time; sys.path.insert(0, sys.argv[1]); import bridge_platform as p; f = open(sys.argv[2], 'a'); "
        "assert p.try_lock(f); print('held', flush=True); time.sleep(300)")


class Locks(Case):
    def hold(self, path):
        holder = subprocess.Popen([sys.executable, "-c", HOLD, os.path.dirname(SCRIPT), path], stdout=subprocess.PIPE)
        self.addCleanup(holder.stdout.close)
        self.addCleanup(holder.wait)
        self.addCleanup(holder.kill)
        self.assertEqual(holder.stdout.readline().strip(), b"held")
        return holder

    def test_second_holder_is_refused_until_the_first_is_killed(self):
        path = self.write("a.lock", "")
        holder = self.hold(path)
        with self.assertRaises(bridge.BridgeError) as caught:
            with bridge.FileLock(path, 0):
                pass
        self.assertEqual((caught.exception.code, caught.exception.label), (13, "TOPIC_BUSY"))
        holder.kill()
        holder.wait()
        with bridge.FileLock(path, 5):
            pass
        with bridge.FileLock(path, 0):  # released on exit
            pass

    def test_a_locked_file_can_still_be_read(self):
        path = self.path("log")
        with open(path, "wb") as fh:
            fh.write(b"one line\n")
        self.hold(path)
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), b"one line\n")
        self.assertEqual(os.path.getsize(path), 9)

    def test_parallel_writers_lose_no_line(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import ai_bridge as b\n"
                "for i in range(40): b.log_outcome(sys.argv[2], 'review', sys.argv[3] + str(i), 'claude', 'APPROVE', "
                "required=True)")
        runs = [subprocess.Popen([sys.executable, "-c", code, os.path.dirname(SCRIPT), self.repo, w], env=self.env)
                for w in "abcd"]
        self.assertEqual([r.wait() for r in runs], [0] * 4)
        with mock.patch.object(bridge, "BRIDGE", self.home):
            rows, _ = bridge.read_outcomes(self.repo)
        self.assertEqual(len({r["topic"] for r in rows}), 160)

    def test_reading_while_another_replaces(self):
        path = self.path("job.json")
        bridge.write_json(path, {"n": -1})
        errors, stop = [], threading.Event()

        def read():
            while not stop.is_set():
                try:
                    assert "n" in bridge.read_json(path)
                except BaseException as exc:
                    errors.append(exc)
                    return
                time.sleep(0.001)
        readers = [threading.Thread(target=read) for _ in range(2)]
        for reader in readers:
            reader.start()
        try:
            for n in range(300):
                bridge.write_json(path, {"n": n})
        finally:
            stop.set()
            for reader in readers:
                reader.join()
        self.assertEqual(errors, [])


class ToolLookup(Case):
    def setUp(self):
        super().setUp()
        bridge._TOOL_PATHS.clear()
        self.addCleanup(bridge._TOOL_PATHS.clear)

    def tool(self, folder, name="copilot"):
        os.makedirs(self.path(folder), exist_ok=True)
        path = self.path(folder, name + (".exe" if WINDOWS else ""))
        with open(path, "wb"):
            pass
        os.chmod(path, 0o700)
        return path

    def look(self, path_dirs, name="copilot", tool_dirs=""):
        env = {"PATH": os.pathsep.join(path_dirs), "HOME": self.tmp, "USERPROFILE": self.tmp,
               "AI_BRIDGE_TOOL_DIRS": tool_dirs}
        with mock.patch.dict(os.environ, env):
            os.environ.pop("AI_BRIDGE_" + name.upper(), None)
            return bridge.resolve_tool(name)

    def test_found_on_path(self):
        path = self.tool("bin")
        self.assertEqual(self.look([self.path("empty"), self.path("bin")]), path)

    def test_found_in_the_extra_folders(self):
        path = self.tool("extra")
        self.assertEqual(self.look([self.path("empty")], tool_dirs=self.path("extra")), path)

    def test_missing(self):
        with self.assertRaises(bridge.BridgeError) as caught:
            self.look([self.path("empty")])
        self.assertEqual(caught.exception.label, "MISSING_TOOL")

    @windows_only
    def test_the_current_folder_is_never_searched(self):
        self.tool("repo")
        self.tool("repo", "git")
        old = os.getcwd()
        os.chdir(self.repo)
        try:
            for entries in ([], ["."], [""], [os.path.splitdrive(self.repo)[1]]):
                with self.assertRaises(bridge.BridgeError):
                    self.look(entries)
            self.assertNotEqual(os.path.dirname(layer.git_command()[0]), self.repo)
        finally:
            os.chdir(old)

    @windows_only
    def test_vscode_launcher_is_skipped(self):
        self.tool("copilot-shim")
        with self.assertRaises(bridge.BridgeError) as caught:
            self.look([self.path("copilot-shim")])
        self.assertIn("the CLI itself is not installed", str(caught.exception))
        real = self.tool("later")
        self.assertEqual(self.look([self.path("copilot-shim"), self.path("later")]), real)

    @windows_only
    def test_npm_shim_becomes_node_and_script(self):
        command = layer.tool_command(self.fake("copilot"))
        self.assertEqual(os.path.basename(command[0]).lower(), "node.exe")
        self.assertTrue(command[1].endswith("cli.js"))

    @windows_only
    def test_other_cmd_files_are_refused(self):
        path = self.write("copilot.cmd", "@exit /b 0\n")
        self.assertIn("no npm package", layer.unusable_reason(path))
        with self.assertRaises(bridge.BridgeError):
            layer.tool_command(path)

    @windows_only
    def test_file_or_folder_that_everyone_can_write_is_refused(self):
        path = self.tool("open")
        self.assertIsNone(layer.unusable_reason(path))
        subprocess.run(["icacls", path, "/grant", "*S-1-1-0:(M)"], check=True, stdout=subprocess.DEVNULL)
        self.assertIn("others can write", layer.unusable_reason(path))
        path = self.tool("openfolder")
        subprocess.run(["icacls", os.path.dirname(path), "/grant", "*S-1-1-0:(W)"], check=True,
                       stdout=subprocess.DEVNULL)
        self.assertIn("folder", layer.unusable_reason(path))

    @posix_only
    def test_file_that_others_can_write_is_refused(self):
        path = self.tool("open")
        self.assertIsNone(layer.unusable_reason(path))
        os.chmod(path, 0o722)
        self.assertIn("others can write", layer.unusable_reason(path))


class Files(Case):
    def test_bridge_folder_is_private(self):
        with mock.patch.object(bridge, "BRIDGE", self.home):
            path = bridge.safe_dir(os.path.join(self.home, "topic"))
            bridge.write_private(os.path.join(path, "secret.md"), "x\n")
        for item in (self.home, path, os.path.join(path, "secret.md")):
            if WINDOWS:
                self.assertTrue(layer.is_private(item), item)
            else:
                self.assertEqual(os.stat(item).st_mode & 0o077, 0, item)

    @windows_only
    def test_open_folder_is_closed_again(self):
        os.mkdir(self.home)
        subprocess.run(["icacls", self.home, "/grant", "*S-1-1-0:(OI)(CI)(F)"], check=True, stdout=subprocess.DEVNULL)
        self.assertFalse(layer.is_private(self.home))
        layer.make_private(self.home, 0o700)
        self.assertTrue(layer.is_private(self.home))

    def link(self, target, name):
        if WINDOWS:  # a junction needs no special right, unlike a symlink
            subprocess.run(["cmd", "/c", "mklink", "/J", self.path(name), target], check=True,
                           stdout=subprocess.DEVNULL)
        else:
            os.symlink(target, self.path(name))
        return self.path(name)

    def test_link_inside_the_bridge_folder_is_refused(self):
        os.mkdir(self.path("elsewhere"))
        os.mkdir(self.home)
        self.link(self.path("elsewhere"), os.path.join("bridge", "topic"))
        with mock.patch.object(bridge, "BRIDGE", self.home), self.assertRaises(bridge.BridgeError):
            bridge.safe_dir(os.path.join(self.home, "topic", "x"))

    def test_isolated_copy_never_takes_files_through_a_link(self):
        os.mkdir(self.path("elsewhere"))
        self.write(os.path.join("elsewhere", "secret.txt"), "SECRET\n")
        git = ["git", "-C", self.repo, "-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", "one"], check=True)
        self.link(self.path("elsewhere"), os.path.join("repo", "outside"))
        with self.assertRaises(bridge.BridgeError) as caught:
            bridge.make_isolated_copy(self.repo)
        self.assertEqual(caught.exception.label, "ISOLATE_SYMLINK")
        evidence = "".join(text for _, text in bridge.review_evidence(self.repo, "HEAD"))
        self.assertNotIn("SECRET", evidence)

    def refused(self, path, home):
        with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
            with self.assertRaises(bridge.BridgeError, msg=path) as caught:
                bridge.check_add_dir(path)
        self.assertEqual(caught.exception.label, "BAD_PATH", path)

    def test_add_dir_protects_home_and_secrets(self):
        home = self.path("me")
        app_data = os.path.join(home, "AppData" if WINDOWS else "Library", "x")
        for folder in (os.path.join(home, ".ssh"), app_data, os.path.join(home, "code")):
            os.makedirs(folder)
        link = self.link(os.path.join(home, ".ssh"), "looks-fine")
        for path in (home, self.tmp, os.path.abspath(os.sep), os.path.join(home, ".ssh"), app_data, link):
            self.refused(path, home)
        with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
            self.assertTrue(bridge.check_add_dir(os.path.join(home, "code")))
        if WINDOWS:
            self.refused(os.path.join(home, ".SSH"), home)
            self.refused("\\\\?\\" + os.path.join(home, ".ssh"), home)
            share = "\\\\localhost\\" + home[0] + "$" + home[2:]
            if os.path.isdir(share):
                self.refused(os.path.join(share, ".ssh"), home)
                self.refused(share, home)

    def test_home_and_roots_can_not_be_a_delegate_folder(self):
        home = self.path("me")
        for root in (home, self.tmp, os.path.abspath(os.sep)) + (("Z:\\", home.upper()) if WINDOWS else ()):
            self.assertTrue(layer.holds_home(root, home), root)
        self.assertFalse(layer.holds_home(os.path.join(home, "code"), home))
        self.assertFalse(layer.holds_home(home + "2", home))

    @windows_only
    def test_reserved_topic_names(self):
        self.fake("claude")
        for name in ("nul", "con", "com1"):
            code, _, err = self.bridge("review", "--to", "claude", "--topic", name, "--prompt", "x")
            self.assertEqual(code, 2, err)
            self.assertIn("BAD_TOPIC", err)


class Processes(Case):
    def start(self, **extra):
        env = dict(self.env, FAKE_HANG=self.path("pids"), **extra)
        proc = layer.spawn([sys.executable, os.path.join(TESTS, "fake_tool.py")], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        self.addCleanup(proc.wait)
        self.addCleanup(lambda: proc.poll() is None and proc.kill())
        return proc, layer.tool_record(proc), self.pids()

    def test_start_check_and_stop_a_tree(self):
        proc, record, pids = self.start()
        record = json.loads(json.dumps(record))  # it is stored in job.json
        self.assertTrue(layer.same_process(record))
        self.assertFalse(layer.unverified(record))
        self.assertTrue(set(pids) <= set(layer.group_members(record)))
        self.assertFalse(layer.same_process(dict(record, start="1")))
        layer.kill_child(proc, 5)
        self.assertTrue(layer.kill_group(record, 5))
        self.assertIsNotNone(proc.returncode)
        self.assertGone(pids)
        self.assertEqual(layer.group_members(record), [])

    def test_leftover_grandchild_is_ended(self):
        proc, record, pids = self.start(FAKE_LEAVE="1")
        proc.wait(timeout=20)
        self.assertTrue(layer.pid_alive(pids[1]))
        self.assertTrue(layer.kill_group(record, 5))
        self.assertGone(pids[1:])

    def test_a_record_that_does_not_match_ends_nothing(self):
        proc, record, pids = self.start()
        wrong = ([dict(record, job="Local\\ai-bridge-" + "0" * 32), dict(record, job="Local\\someone-else")]
                 if WINDOWS else [dict(record, start=None)])
        for item in wrong:
            layer.kill_group(item, 1)
        time.sleep(0.3)
        self.assertTrue(all(layer.pid_alive(p) for p in pids))
        layer.kill_child(proc, 5)
        layer.kill_group(record, 5)
        self.assertGone(pids)

    def test_run_tool_timeout(self):
        with mock.patch.dict(os.environ, dict(self.env, FAKE_HANG=self.path("pids"))):
            _, ended = bridge.run_tool([sys.executable, os.path.join(TESTS, "fake_tool.py")], self.repo,
                                       self.path("out"), self.path("err"), 4)
        self.assertEqual(ended, "timeout")
        self.assertGone(self.pids())

    def test_missing_folder(self):
        with self.assertRaises(bridge.BridgeError) as caught:
            bridge.run_tool([sys.executable, "-c", ""], self.path("nowhere"), self.path("o"), self.path("e"), 5)
        self.assertEqual(caught.exception.label, "MISSING_FOLDER")

    @posix_only
    def test_posix_start_is_unchanged(self):
        with mock.patch.object(layer.subprocess, "Popen") as popen:
            layer.spawn(["x"], cwd="/")
            layer.spawn_runner(["y"], cwd="/")
        self.assertEqual(popen.call_args_list, [mock.call(["x"], start_new_session=True, cwd="/"),
                                                mock.call(["y"], start_new_session=True, cwd="/")])
        self.assertEqual(layer.STOP_SIGNALS, (signal.SIGTERM, signal.SIGHUP))
        self.assertEqual((layer.tool_command("/a/b"), layer.git_command(), layer.READ_ONLY_CLAUDE_FLAGS,
                          layer.EXTRA_PROTECTED, layer.SHELL_TOOLS), (["/a/b"], ["git"], [], [], ("Bash",)))


class Bridge(Case):
    def test_review(self):
        self.fake("claude")
        plan = self.write("plan.md", ARABIC + "\n")
        code, out, err = self.bridge("review", "--to", "claude", "--topic", "t", "--file", plan, "--prompt", ARABIC)
        self.assertEqual(code, 0, err)
        self.assertIn("ai-bridge: APPROVE", err)
        self.assertIn("\u0645\u0631\u062d\u0628\u0627 \u2192 fine", out)
        call = self.sent()[0]
        self.assertIn(ARABIC, call["prompt"])
        self.assertNotIn(ARABIC, " ".join(call["argv"]))
        self.assertEqual("Bash,PowerShell" in call["argv"], WINDOWS)
        digest = self.bridge("proof", "--hash-file", plan)[1]
        self.assertRegex(digest, r"\A[0-9a-f]{64}\n\Z")
        self.assertEqual(self.bridge("proof", "--plan-sha256", digest.strip())[0], 0)

    def test_copilot_discuss(self):
        self.fake("copilot")
        for _ in range(2):
            code, _, err = self.bridge("discuss", "--to", "copilot", "--topic", "t", "--prompt", "hi & bye")
            self.assertEqual(code, 0, err)
        self.assertIn("view", self.sent()[1]["argv"])

    def test_isolated_review_of_a_diff(self):
        self.fake("claude")
        git = ["git", "-C", self.repo, "-c", "user.name=t", "-c", "user.email=t@example.com"]
        self.write(os.path.join("repo", "a.txt"), "one\n")
        subprocess.run(git + ["add", "."], check=True, stderr=subprocess.DEVNULL)
        subprocess.run(git + ["commit", "-qm", "one"], check=True)
        self.write(os.path.join("repo", "a.txt"), "two\n")
        self.write(os.path.join("repo", "new.txt"), "new\n")
        code, _, err = self.bridge("review", "--to", "claude", "--topic", "t", "--diff", "HEAD", "--isolate",
                                   "--prompt", "x")
        self.assertEqual(code, 0, err)
        self.assertIn("+two", self.sent()[0]["prompt"])
        trees = subprocess.run(git + ["worktree", "list"], stdout=subprocess.PIPE).stdout
        self.assertEqual(len(trees.splitlines()), 1)

    @windows_only
    def test_delegate_is_refused_on_windows(self):
        for tool in ("claude", "copilot"):
            code, _, err = self.bridge("delegate", "--to", tool, "--topic", "t", "--prompt", "x")
            self.assertEqual(code, 15, err)
            self.assertIn("UNSAFE_POLICY", err)
        self.assertFalse(os.path.exists(self.home))  # no job, no budget row, no log line
        with self.assertRaises(bridge.BridgeError):  # the runner checks again what job.json holds
            bridge.check_delegate_options("claude", bridge.merge_options({}), 60)

    def delegate(self, **env):
        self.fake("claude")
        self.env.update(env)
        code, out, err = self.bridge("delegate", "--to", "claude", "--topic", "t", "--prompt", "x",
                                     script=os.path.join(TESTS, "delegate_harness.py"))
        self.assertEqual(code, 0, err)
        return out.split()[2]

    def test_background_job_finishes(self):
        job = self.delegate()
        self.assertEqual(self.bridge("wait", job, "--timeout", "60")[0], 0)
        code, out, err = self.bridge("result", job)
        self.assertEqual(code, 0, err)
        self.assertIn("\u2192 fine", out)
        self.assertEqual(self.bridge("proof", "--jobs", job)[0], 0)

    def test_background_job_is_stopped(self):
        job = self.delegate(FAKE_HANG=self.path("pids"))
        pids = self.pids()
        self.assertEqual(self.bridge("status", job)[0], 10)
        code, out, err = self.bridge("stop", job)
        self.assertEqual(code, 11, out + err)
        self.assertGone(pids)

    def test_runner_dies(self):
        job = self.delegate(FAKE_HANG=self.path("pids"))
        pids = self.pids()
        with open(os.path.join(self.home, "jobs", job, "job.json")) as fh:
            runner = json.load(fh)["runner"]["pid"]
        os.kill(runner, signal.SIGTERM if WINDOWS else signal.SIGKILL)
        if WINDOWS:  # Windows ends the tool together with its runner
            self.assertGone(pids)
            self.assertEqual(self.bridge("status", job)[0], 8)
        else:
            self.assertTrue(wait_for(lambda: self.bridge("status", job)[0] == 9))
        self.assertEqual(self.bridge("stop", job)[0], 11)
        self.assertGone(pids)


class Hook(Case):
    """Runs the exact command from hooks.json, through sh, with the plugin in a folder with a space."""
    USED = ("Bash", '"/x/ai_bridge.py" review --to claude --topic plan')

    def setUp(self):
        super().setUp()
        self.sh = find_sh()
        if not self.sh:
            self.skipTest("Git Bash is not installed")
        self.root = self.path("the plugin")
        shutil.copytree(PLUGIN, self.root, ignore=shutil.ignore_patterns("tests", "__pycache__"))
        with open(os.path.join(PLUGIN, "hooks", "hooks.json"), encoding="utf-8") as fh:
            self.command = json.load(fh)["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        if WINDOWS:
            self.env["AI_BRIDGE_PYTHON"] = sys.executable
        self.plan = self.write("plan.md", ARABIC + "\n\nstep one\n")

    def transcript(self, *calls):
        rows = [{"type": "user", "timestamp": "2026-01-01T00:00:00Z", "message": {"content": "hello"}}]
        for name, command in calls:
            rows.append({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": "1", "name": name, "input": {"command": command}}]}})
        return self.write("transcript.jsonl", "\n".join(map(json.dumps, rows)) + "\n")

    def run_hook(self, transcript, text=None):
        with open(self.plan, encoding="utf-8") as fh:
            tool_input = {"planFilePath": self.plan, "plan": text or fh.read()}
        data = json.dumps({"tool_name": "ExitPlanMode", "tool_input": tool_input, "cwd": self.repo,
                           "transcript_path": transcript}, ensure_ascii=False).encode("utf-8")
        run = subprocess.run([self.sh, "-c", self.command.replace("${CLAUDE_PLUGIN_ROOT}", self.root)], input=data,
                             env=self.env, cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        if not run.stdout.strip():
            return "allow", ""
        out = json.loads(run.stdout.decode("utf-8"))["hookSpecificOutput"]
        return out["permissionDecision"], out["permissionDecisionReason"]

    def review(self, verdict):
        self.env["FAKE_VERDICT"] = verdict
        code, _, err = self.bridge("review", "--to", "claude", "--topic", "plan", "--file", self.plan)
        self.assertEqual(code, 0, err)

    def test_allows_when_the_bridge_was_not_used(self):
        self.assertEqual(self.run_hook(self.transcript(("Bash", "cat ai_bridge.py")))[0], "allow")

    def test_blocks_until_the_plan_is_approved(self):
        self.fake("claude")
        used = self.transcript(self.USED)
        decision, reason = self.run_hook(used)
        self.assertEqual(decision, "deny")
        self.assertIn("no review of this plan", reason)
        self.assertIn("[PowerShell]" if WINDOWS else "&& python3 ", reason)
        self.review("APPROVE")
        self.assertEqual(self.run_hook(used), ("allow", ""))
        self.review("CHANGES")
        self.assertEqual(self.run_hook(used)[0], "deny")
        self.review("APPROVE")
        self.assertEqual(self.run_hook(used, "another text")[0], "deny")
        self.write("plan.md", ARABIC + " edited\n")
        self.assertEqual(self.run_hook(used)[0], "deny")

    @windows_only
    def test_sees_bridge_use_in_powershell(self):
        used = self.transcript(("PowerShell", "& 'C:\\p\\python.exe' 'C:\\x\\ai_bridge.py' review --to claude"))
        self.assertEqual(self.run_hook(used)[0], "deny")

    def test_blocks_when_the_platform_layer_is_missing(self):
        os.unlink(os.path.join(self.root, "skills", "ai-bridge", "scripts", "bridge_platform.py"))
        self.assertEqual(self.run_hook(self.transcript(self.USED))[0], "deny")
        self.assertEqual(self.run_hook(self.transcript())[0], "allow")

    def launcher(self, *args):
        return subprocess.run([self.sh, os.path.join(SKILL, "hooks", "run_python.sh"), *args], env=self.env,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)

    def test_launcher_passes_arguments_and_exit_code(self):
        script = self.write("show.py", "import sys\nprint(ascii(sys.argv[1:]))\nsys.exit(7)\n")
        args = ["--prompt", "/not a path\nsecond \"line\" & $HOME %PATH%", "", "--topic", "t"]
        run = self.launcher(script, *args)
        self.assertEqual((run.returncode, run.stdout.decode().strip()), (7, ascii(args)))

    @windows_only
    def test_launcher_rejects_the_store_stub(self):
        folder = self.path("stub")
        os.mkdir(folder)
        for name in ("python3", "python", "py"):
            with open(os.path.join(folder, name), "w", newline="\n") as fh:
                fh.write("#!/bin/sh\necho 'Python was not found; run without arguments to install' >&2\nexit 49\n")
        del self.env["AI_BRIDGE_PYTHON"]
        self.env.update(PATH=folder, USERPROFILE=self.path("nobody"), LOCALAPPDATA=self.path("nobody"))
        run = self.launcher(SCRIPT, "--version")
        self.assertNotIn(b"was not found; run", run.stderr)
        self.assertIn(run.returncode, (0, 1))  # 0 when a machine-wide Python exists


if __name__ == "__main__":
    unittest.main()
