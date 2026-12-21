# AI Bridge

AI Bridge lets **Claude Code** and **GitHub Copilot CLI** work together. Either tool can ask the other to:

- **review** a plan or a change
- **discuss** a topic, for up to 3 rounds
- **do a task** (delegate) in the background

You ask in plain words in the chat you already use. The skill runs the other tool for you and brings its answer back into your chat.

## Contents

- [How it works](#how-it-works)
- [Set-up](#set-up)
- [Windows](#windows)
- [Use cases](#use-cases)
- [Reading the result](#reading-the-result)
- [Safety](#safety)
- [Plan guardrail](#plan-guardrail)
- [Cost limits](#cost-limits)
- [Where things are saved](#where-things-are-saved)
- [Running the script yourself](#running-the-script-yourself)
- [Troubleshooting](#troubleshooting)
- [Tests](#tests)
- [Changes](#changes)

## How it works

```
 You ── ask ──▶ Claude Code ── ai-bridge ──▶ copilot (in the background)
                     ▲                                │
                     └──────────── answer ────────────┘

 You ── ask ──▶ Copilot ────── ai-bridge ──▶ claude -p (in the background)
                     ▲                                │
                     └──────────── answer ────────────┘
```

- The other tool always runs as a hidden command-line program (`copilot` or `claude -p`). The script sends the prompt on standard input (stdin, like a pipe), so a large prompt is safe. The tool doesn't open in the other tool's chat window.
- Every message and answer is saved in `~/.ai-bridge/`, so you can read the whole exchange later.
- There is one skill with one script. Both tools use the same files.

## Set-up

You need both tools installed and signed in, and Python 3:

```bash
claude --version
copilot --version
python3 --version
```

ai-bridge ships as one plugin folder that both tools can install.

**Claude Code**

```bash
/plugin marketplace add KarimAter/ai-plugins
/plugin install ai-bridge@reem-plugins
```

This loads the skill and the [plan guardrail](#plan-guardrail) hook (`hooks/hooks.json` in the plugin). Nothing is written to your `settings.json`. In Claude Code the script is at `${CLAUDE_PLUGIN_ROOT}/skills/ai-bridge/scripts/ai_bridge.py`.

**Copilot CLI**

```bash
copilot plugin install KarimAter/ai-plugins:plugins/ai-bridge
```

Copilot loads the skill from the same folder. In Copilot the script is `scripts/ai_bridge.py` inside the skill's own folder.

**Update or remove**

| Tool | Update | Remove |
| --- | --- | --- |
| Claude Code | `/plugin marketplace update reem-plugins` | `/plugin uninstall ai-bridge@reem-plugins` |
| Copilot CLI | `copilot plugin update ai-bridge` | `copilot plugin uninstall ai-bridge` |

To turn only the plan guardrail off in Claude Code, disable the plugin's hook in `/plugin` or uninstall the plugin.

### Finding the tools

The script looks for `copilot` and `claude` on `PATH`, then in `~/.nvm`, `/opt/homebrew/bin`, `/usr/local/bin` and `~/.local/bin`. A found file must be yours or root's, and not writable by a group or others. You need no `LC_ALL=C` setting or other workaround.

- `AI_BRIDGE_COPILOT` or `AI_BRIDGE_CLAUDE` picks one file. It must be usable. There is no fallback: if it is not, you get `MISSING_TOOL`, which names the variable.
- `AI_BRIDGE_TOOL_DIRS` (folders split by `:`) replaces the fixed folder list. Power users and tests use it.

In Copilot Chat in VS Code, run **Developer: Reload Window** once, switch the chat to **Agent** mode, and type `/ai-bridge`.

## Windows

ai-bridge works on native Windows (PowerShell or Git Bash) and in WSL2. WSL2 behaves like Linux. This section is about native Windows.

**You need** Python 3.9 or newer for Windows, Git for Windows, and the tools you want to use. The `python3` that comes with Windows is only a link to the Microsoft Store and doesn't count. The plan guardrail runs through Git Bash, so it needs Git for Windows.

| Feature | Native Windows |
| --- | --- |
| Review, discuss, `proof`, plan guardrail | Work |
| Delegate | **Refused** (`UNSAFE_POLICY`). Use WSL2 |

**Why delegate is refused.** A delegated task may run commands, so it must run in an operating system sandbox. Claude Code's sandbox isn't active on native Windows. Copilot can turn its own sandbox off on a Windows version it doesn't support, and then runs commands without protection. There is no option to run a task unprotected.

**Running the script yourself.** The launcher finds a real Python: on `PATH`, then in the usual python.org, Anaconda and Miniconda folders. Set `AI_BRIDGE_PYTHON` to a `python.exe` to choose one.

```bash
# Git Bash
A="<plugin folder>/skills/ai-bridge"
sh "$A/hooks/run_python.sh" "$A/scripts/ai_bridge.py" review --to claude --topic plan-check --file docs/plan.md
```

```powershell
# PowerShell
& "<path of python.exe>" "<plugin folder>\skills\ai-bridge\scripts\ai_bridge.py" review --to claude --topic plan-check --file docs\plan.md
```

Windows PowerShell 5.1 drops double quotes inside an argument. Put such a prompt in a file and use `--file`.

**Finding the tools.** The script looks on `PATH`, then in `%APPDATA%\npm`, the nvm and Node.js folders, the WinGet links folder, `%LOCALAPPDATA%\GitHubCopilotCLI` and `~\.local\bin`. It never looks in the current folder, so a repo can't slip in its own `copilot.exe`. It accepts an `.exe`, or the `.cmd` of an npm install, which it starts through `node.exe` and never through `cmd.exe`. The file and its folder must belong to you or the system, and no other account may be able to change them. The `copilot` that VS Code adds to `PATH` only offers to install Copilot CLI, so it is skipped. `AI_BRIDGE_TOOL_DIRS` is split by `;`.

**What is different from macOS**

- The bridge folder is made private with Windows permissions: only you, SYSTEM and Administrators can open it.
- `--add-dir` also refuses everything under `~\AppData`, which includes the temp folder.
- A tool runs in a Windows Job Object, a group that Windows can end as a whole. If the bridge itself is killed, for example by a Bash timeout, Windows ends the tool too. The bridge then has no chance to log `INTERRUPTED`; the message stays unanswered and its budget reservation counts in full.
- Topic names that Windows reserves (`con`, `nul`, `com1` and so on) are refused.
- Ctrl-Break gives exit code 149. There is no SIGHUP.

## Use cases

Each example shows what to type and what you get back. These work in either direction: swap "Copilot" and "Claude" to start from the other tool.

### 1. Get a second opinion on a plan

You're in Claude Code and have a plan you want checked before you build it.

> Ask Copilot to review the plan in `docs/plan.md`.

You get back:

```
ai-bridge: CHANGES (review -> copilot, 12 s)
- The plan doesn't say how cached entries are cleared …
- No rollback step …
QUESTIONS:
- What problem does caching solve?
VERDICT: CHANGES
```

The reviewer can only read. It can't change files or run commands.

You can give a prompt, a file or both. With both, the prompt (your instructions) goes first, then the file under a `## File:` heading.

On a review topic, the next review is sent with the earlier rounds. The last 2 are in full. Older ones are cut to a few lines and the verdict.

### 2. Review your uncommitted changes

> Ask Copilot to review my changes since `main`.

The skill sends the git diff, the commit list and any new untracked files as evidence (`--diff main`).

To review a temporary copy instead of your working folder, so the reviewer can't touch your files even by mistake, say:

> Ask Copilot to review my changes in an isolated copy.

To let the reviewer see another folder (for example a second repo), add `--add-dir <folder>`. It works for review and discuss only. Delegate refuses it. A folder is refused if it is your home folder, the root folder, a secret folder (`~/.ssh`, `~/.aws`, `~/.config`, `~/.claude`, `~/.copilot`, `~/Library`, `~/.gnupg`, `~/.kube`, `~/.docker`, `~/.ai-bridge`), or holds or sits inside one of them. Copilot also loads `.github/skills` and `.github/agents` from an added folder, so add only folders you trust. The reviewer stays read-only.

### 3. Ask Claude from Copilot

You're in Copilot CLI or Copilot Chat in VS Code.

> Ask Claude to review my last commit.

Claude reviews it and returns a structured verdict, `APPROVE` or `CHANGES`.

### 4. Discuss a design back and forth

> Discuss the retry design with Copilot. Start with: should we use exponential backoff or a fixed delay?

Each time you ask again on the same topic, the conversation continues:

> Tell Copilot we can't add a new dependency, and ask what it would change.

- The limit is **3 rounds per topic**. After that, you decide, or you start a new topic.
- If either side has questions, it ends its answer with a `QUESTIONS:` block, which you answer in the next round.
- A discussion can't edit files.
- You can switch sides on one topic (Claude → Copilot → Claude). Each side is told what the other said since its last turn.

### 5. Hand off a task

> Hand the failing unit tests in `src/payments` to Copilot.

This starts a background job and returns a job ID straight away. Later:

> Check the Copilot job.

| You say | What it runs |
| --- | --- |
| "Check the Copilot job" | `status` or `result` |
| "Wait for the Copilot job" | `wait` |
| "Stop the Copilot job" | `stop` |

The task runs in a sandbox (see [Safety](#safety)). It can change files only in your repo, so check `git diff` when it finishes.

### 6. Hand off a task that needs the internet

A sandboxed task has no network. If a **Claude** task needs one site, name it:

> Delegate to Claude: update the lodash version and run `npm install`. Allow `registry.npmjs.org`.

This works for Claude only. Copilot has no tested way to open a single site for one run.

### 7. Get both opinions on one decision

> Ask Copilot to review `docs/plan.md`, then give me your own view and compare the two.

Claude gets Copilot's verdict through the skill, adds its own, and shows you where they agree and disagree.

## Reading the result

The first line always says what happened:

| Result | Meaning |
| --- | --- |
| `APPROVE` or `CHANGES` | The review's verdict |
| `OK` | A discussion round was answered |
| `INCOMPLETE` | Some evidence didn't fit, so the verdict doesn't count |
| `NO_VERDICT` | The reviewer gave no clear verdict |
| `CHANGED_DURING_REVIEW` | What the review covered changed while it ran: the `--file` inputs, for a review with `--file` and no `--diff`; otherwise the repo |
| `TOO_LARGE` | The message plus earlier rounds was too big. Nothing was sent. |
| `ROUND_LIMIT` | The topic has used its 3 rounds |
| `BUDGET_EXCEEDED` | Today's spending limit would be passed. Nothing was sent. |
| `BUDGET_REACHED` | Copilot hit its credit cap partway through |
| `UNSAFE_POLICY` or `UNSAFE_TOOLS` | The delegate sandbox couldn't be set up safely. Nothing was sent. |
| `FINISHED_WITH_DENIALS` | The other tool finished, but some tool uses were refused. The refusals are listed. |
| `FAILED` or `TIMED_OUT` | No answer. The attempt is saved under `failed/`. |
| `MISSING_TOOL` | The other tool wasn't found, or isn't a safe file |
| `MISSING_FOLDER` | The working folder is gone |
| `JOB_NOT_STARTED` | The background process that runs the job didn't record itself within 5 seconds |
| `INTERRUPTED` | The call was stopped by Ctrl-C, SIGTERM or SIGHUP (for example a Bash timeout). The other tool was ended and the attempt is saved under `failed/`. |

Exit codes: 0 for `APPROVE`, `CHANGES`, `OK` and (for review and discuss) `FINISHED_WITH_DENIALS`; 1 `FAILED` or `JOB_NOT_STARTED`; 2 a refused call, bad input (`BAD_FILE`, `BAD_PATH`, `BAD_OPTION`, `NOT_SUPPORTED`), `MISSING_TOOL` or `MISSING_FOLDER`; 3 `NO_VERDICT`; 4 `CHANGED_DURING_REVIEW`; 5 `TOO_LARGE` or `INCOMPLETE`; 6 delegate `FINISHED_WITH_DENIALS`; 7 `TIMED_OUT`; 13 `TOPIC_BUSY`; 14 `BUDGET_EXCEEDED`; 15 `UNSAFE_POLICY` or `UNSAFE_TOOLS`; 16 `BUDGET_REACHED`; 17 an `unverified` job; 18 `NO_PROOF` (from `proof`); 128 plus the signal number for `INTERRUPTED` (130 Ctrl-C, 143 SIGTERM, 129 SIGHUP).

Background jobs show one of these states: `running`, `finished`, `finished_with_denials` (some tool uses were refused, so the work may be incomplete), `failed`, `budget_reached`, `timed_out`, `stopped`, `orphaned_running` (the tool is still running after its manager ended; use `stop`), `unverified` (a process is alive but can't be proven to be the job's tool; `stop` refuses with exit code 17 and prints the process ID) and `lost`.

## Safety

| Mode | What the other tool can do |
| --- | --- |
| Review | Read files only. No shell, no edits. |
| Discuss | Read files only. No shell, no edits. |
| Delegate | Work in a sandbox, described below |

**A delegated task runs inside the operating system's sandbox:**

- It can write only to the **current repo** and the **temp folder**. The rest of your home folder, other repos and shell startup files can't be changed.
- It has **no network**, so it can't push to git. The exceptions are sites named with `--allow-domain`, which works for Claude only.
- It **can't read** `~/.ssh`, `~/.aws`, `~/.config/gh`, `~/.git-credentials`, `~/.netrc`, `~/.copilot` or `~/.ai-bridge`.
- Copilot gets **no web or GitHub tools**.
- If the sandbox can't be set up exactly as required, the task is refused. It never runs unprotected.
- Copilot's sandbox settings go into a temporary folder for each run. **Your own Copilot settings are never changed.**

**What the sandbox doesn't cover:**

- A task can still **read** other files on your computer.
- Changes inside the repo are real, so check `git diff`.

**No call backs:** the other tool can't call back into the bridge. It asks questions in a `QUESTIONS:` block instead.

## Plan guardrail

Twice, a plan was shown for approval before a reviewer had approved it. The guardrail stops that from happening by mistake. The reviewer can be Copilot or Claude: a project without Copilot can have plans reviewed by a separate Claude model, for example `review --to claude --claude-model <model>`.

**The outcomes log.** Every review, discuss or delegate call that gets as far as sending adds one line to `~/.ai-bridge/<project>/outcomes.jsonl`. Calls refused before that (a bad or busy topic, a bad `--add-dir`, a call back) add no line. The line holds the UTC time, the command, topic, target, result, verdict and job ID, and a sha256 hash (a fingerprint of the content) of each `--file`. Only answered runs count: review `APPROVE` or `CHANGES`, discuss `OK` or `FINISHED_WITH_DENIALS`, and delegate `started`, `finished`, `finished_with_denials`, `timed_out`, `stopped` and `budget_reached`. Every other result, including a `failed` delegate job, is logged with `counts: false`. A delegate job adds a `started` line before it starts, and an end line when it ends, also when `stop` ends it.

**`proof`** reads the log and changes nothing:

```bash
S="<plugin folder>/skills/ai-bridge/scripts/ai_bridge.py"
$S proof --hash-file ~/.claude/plans/my-plan.md          # prints the plan's hash
$S proof --plan-sha256 <hash>                            # passes only if the latest review of it, by either tool, is APPROVE
$S proof --plan-sha256 <hash> --by copilot               # counts only Copilot's reviews (or --by claude)
$S proof --plan-sha256 <hash> --jobs <job-id>,<job-id>   # also checks the jobs
```

It exits 0 and prints the matching line, or exits 18 (`NO_PROOF`) with the reason, for example `latest review of this plan: CHANGES on topic plan-check` or `no review of this plan's current content`. It reads only the last 5,000 lines of the log.

Before hashing, the text is normalised: bytes that aren't valid UTF-8 are replaced, a BOM at the start is dropped, CRLF becomes LF, spaces and tabs at the end of each line are dropped, and blank lines at the very end are dropped. Blank lines inside the text are kept. The log and `proof` share this one function, so the hashes always agree. "Latest" means across all topics: a later `CHANGES` on the same content blocks an earlier `APPROVE`.

**The hook** (`hooks/require_bridge_proof.py`) runs in Claude Code just before it leaves plan mode (`ExitPlanMode`).

| Situation | What the hook does |
| --- | --- |
| The bridge was not used in this session | Allows |
| The bridge was used, the latest review of the current plan, by Copilot or Claude, is `APPROVE`, and every delegate job started in this session either finished or ended before that `APPROVE` | Allows |
| The bridge was used, and the plan has no `APPROVE`, was edited after it, got a later `CHANGES`, a job is still running, or a job ended without finishing after the last `APPROVE` | Blocks, and tells Claude why and what to run |
| Another session in the same project used the bridge or has a delegate job running, and this session did not | Allows: while the transcript can be read, only this session's own calls and jobs count |
| The transcript file exists but can't be read, and the log shows use since the file was created | Runs the normal checks, using the file's creation time as the session start and the log's jobs since then |
| The bridge was used, but the plan content can't be found | Blocks |
| The bridge was used, and the plan text differs from the plan file | Blocks |
| The bridge was used, and the log is so long that the last 5,000 lines don't reach back to the session start | Blocks: "the outcomes log is too long to check this session" |
| The bridge was used, but the check itself can't run | Blocks |
| The transcript can't be read and its file can't be found, so use can't be known | Allows, with a warning |

**Which reviewer counts.** By default a review by either tool counts, and the latest one decides: a Claude `CHANGES` after a Copilot `APPROVE` blocks. To count only one tool, set `AI_BRIDGE_PLAN_REVIEWERS=claude` or `AI_BRIDGE_PLAN_REVIEWERS=copilot` in the environment Claude Code runs in. The hook then passes `--by <that tool>` to `proof`. The value is a comma list, and case and spaces don't matter. `claude,copilot`, an empty value or no value means either tool. Any other name, such as a typo, makes the hook block once the bridge was used in the session, and the reason names the bad value and the accepted ones. A mistyped setting never widens the check.

When it blocks, the hook prints the fix command. With no setting it shows both, Copilot first: `review --to copilot ...`, or `review --to claude --claude-model <a model different from the one that wrote the plan> ...`. With the setting it shows only that tool's command.

"Used" means, in the session transcript, a typed `/ai-bridge`, a call to the `ai-bridge` skill, or a shell command that runs `ai_bridge.py review`, `discuss` or `delegate`. Just mentioning the bridge in text doesn't count. The session's delegate jobs are the ids in the results of its own `delegate` calls (`job started: <id>`). The outcomes log is shared by every session in the project folder, so the hook reads it only when the transcript can't be read.

The hook hashes the plan file Claude Code names (`planFilePath`). If there is none, it uses the plan text, then the last plan file written under `~/.claude/plans/`. If Claude Code gives both the file and the plan text, and they differ after normalising, the hook blocks: "the plan shown differs from the plan file". The user must only see text that was reviewed. So **send the plan file unchanged**:

```bash
$S review --to copilot --topic plan-check --file ~/.claude/plans/my-plan.md --prompt "Review this plan."
```

Without Copilot, use `--to claude --claude-model <a model different from the one that wrote the plan>` the same way.

Put your instructions in `--prompt`, never inside the plan file. If you edit the plan after the review, review it again.

**Delegate jobs.** A job that ended without finishing (failed, stopped, timed out, finished with refused tool uses, over budget, or missing) is cleared by an `APPROVE` of the current plan that was logged **after** the job ended, so review the plan again after the job ended. A `lost` job (its runner died with no end record) is not cleared that way: run `stop <job-id>` first to record its end, then review the plan again. A job that is still running always blocks: run `status <job-id>`, then `stop <job-id>` or wait for it to end, then review the plan again.

**Accepted limits:**

- A session that never calls the bridge is not blocked. The guardrail can't force a review that was never started.
- It guards against forgetting, not against bad intent. The log is a plain local file.
- By default a Claude Code session can clear its own plan with `review --to claude`. The hook does not check that the reviewer model differs from the one that wrote the plan, so pass `--claude-model` with a different model. A reviewer on the same model can share the author's blind spots.
- Bridge use inside a subagent is in the subagent's own transcript, not the session's, so it does not count.
- A review with `--file` and no `--diff` watches only those files for `CHANGED_DURING_REVIEW`. Edits elsewhere in the repo, often by another session, don't void it. Add `--diff` when the reviewer should judge repo changes too.
- If the hook itself runs past its 30-second limit, Claude Code goes on without it.
- If the hook crashes, or `python3` is broken (on Windows: no usable Python is found), the hook ends with an exit code other than 2. Claude Code treats that as a non-blocking error, so the plan goes through.
- There is no Copilot CLI hook yet. Copilot follows the same rule from `SKILL.md` and can run `proof` itself.
- **If the guardrail blocks you and you are stuck,** disable the plugin (`/plugin`), or leave plan mode by hand. Enable it again to turn the guardrail back on.
- A resumed session keeps its earlier transcript, so its earlier bridge use and delegate jobs still count. Run a fresh review of the plan, or start a new session.
- When the transcript can't be read, `proof --since` reads only the last 5,000 lines of the log. If they don't reach back to the session start, the hook blocks rather than miss a job. Start a new session.
- A delegate job whose folder is missing or was deleted counts as `missing`. A later `APPROVE` of the plan clears it, like any job that ended without finishing.

## Cost limits

| Limit | Claude | Copilot |
| --- | --- | --- |
| Per run | $1 | About 30 AI credits per call ($0.30) |
| Per day, all topics | $10 | 300 AI credits ($3) |
| How firm | Firm | Soft (see below) |

- **Before** each run, its full cap is reserved against today's limit. If that would pass the limit, the call is refused and nothing is sent.
- **After** the run, the reservation is replaced with the real spend.
- A run that reports no usage (failed, timed out or killed) keeps its full reservation. It is shown as "reserved or unknown".
- **A reservation is given back** only when the tool never started, or it failed or was killed by a signal within 5 seconds and its output shows no usage, assistant or model event. A timeout, a stop, a clean exit or an empty answer keeps it.
- A day is a calendar day in your Mac's time zone. A run counts toward the day it started.
- **Copilot's limits are soft.** Copilot learns a response's cost only after it arrives, so one response can go past the limit. Later calls are then refused.

Every answer ends with today's spending:

```
today: Copilot reported 14.1 + reserved or unknown 0.0 / 300 AI credits (1 credit = $0.01, soft limit);
       Claude reported $0.79 + reserved $0.00 / $10.00
```

To change the daily limits, create or edit `~/.ai-bridge/budget.json`:

```json
{ "copilot_credits_per_day": 300, "claude_usd_per_day": 10 }
```

**Repairing `~/.ai-bridge/budget.jsonl`.** If a line can't be read and may be a reservation, the script counts it at the full per-run cap on its own day. When its day can't be read, it is counted on one fixed day: the day of the nearest readable reservation before it, else the nearest one after it, else the day the file was last changed. So it is never counted again on a later day. That can only block a run, never let spending slip past the limit. The warning names the line number. To clear it, fix or remove that line by hand.

## Where things are saved

```
~/.ai-bridge/
  <project>-<id>/<topic>/
    01-claude.md         # what was sent
    02-copilot.md        # the answer
    02-questions.md      # questions from the other side, if any
    prompts/             # the full text each tool received
    failed/              # attempts that got no answer
    ledger.jsonl         # each run: time, result, spend
  <project>-<id>/outcomes.jsonl  # one line per bridge call, read by `proof` and the plan hook
  jobs/<job-id>/         # background task state
  budget.json            # your daily limits (optional)
  budget.jsonl           # spending log for the daily limits
```

The folder is private: only your user can read it.

## Running the script yourself

You normally don't need to, but you can:

```bash
S="<plugin folder>/skills/ai-bridge/scripts/ai_bridge.py"

$S review   --to copilot --topic plan-check --file docs/plan.md
$S review   --to claude  --topic pr-review  --diff main --isolate --prompt "Review these changes."
$S discuss  --to copilot --topic retry      --prompt "Backoff or fixed delay?"
$S delegate --to claude  --topic deps       --allow-domain registry.npmjs.org --prompt "Update lodash and run npm install."
$S status <job-id>
$S wait   <job-id> --timeout 300
$S result <job-id>
$S stop   <job-id>
$S proof  --plan-sha256 <hash>
```

Useful options:

| Option | Default | Meaning |
| --- | --- | --- |
| `--max-rounds` | 3 | Rounds for a new discuss topic (1–3) |
| `--timeout` | 300 s | Time limit for review and discuss |
| `--job-timeout` | 1800 s | Time limit for a delegate job (up to 7 days) |
| `--max-budget-usd` | 1.00 | Claude's cap for one run (up to 1000; the daily limit still applies) |
| `--max-input-kb` | 200 | Largest message the script will send (up to 10240) |
| `--add-dir` | none | Extra folder for review and discuss (repeatable) |
| `--max-output-kb` | 20 | Longest answer printed to the screen (the full answer is saved) |
| `--from` | `claude` when `CLAUDECODE=1`, else the tool `--to` does not name | Who is asking, for review, discuss and delegate. It names the sender in the prompt and in the topic's saved files. A Copilot CLI started from a shell that inherited `CLAUDECODE=1` should pass `--from copilot`. |
| `--copilot-model`, `--claude-model` | tool default | Pick a model |

**Topic names** use lower-case letters, digits and hyphens, for example `retry-design`. Use a new topic for each new subject.

**Running without a person to approve commands:** allow only this script. Copilot CLI needs `--allow-tool 'shell(<plugin folder>/skills/ai-bridge/scripts/ai_bridge.py:*)'`. Claude Code needs the permission rule `Bash(<plugin folder>/skills/ai-bridge/scripts/ai_bridge.py:*)`. Use the full path of your installed plugin.

## Troubleshooting

| You see | What to do |
| --- | --- |
| `MISSING_TOOL` | Install the other CLI and sign in. If the message names `AI_BRIDGE_COPILOT` or `AI_BRIDGE_CLAUDE`, fix that file or unset the variable. |
| `MISSING_FOLDER` | The working folder is gone. Run the command from a folder that exists. |
| `BAD_FILE` | The `--file` can't be read. Check the path. |
| `BAD_PATH` | An `--add-dir` folder is missing or not allowed. See [use case 2](#2-review-your-uncommitted-changes). |
| `JOB_NOT_STARTED` | The background process that runs the job didn't record itself within 5 seconds. Read `runner.log` in the job folder named in the message. |
| `ROUND_LIMIT` | Decide yourself, or start a new topic |
| `TOPIC_BUSY` | Another call is using that topic. Wait, or use another topic. |
| `BUDGET_EXCEEDED` | Wait until tomorrow, or raise the limit in `~/.ai-bridge/budget.json` |
| `UNSAFE_TOOLS` after a Copilot update | Copilot changed its tool list. Use `--to claude` until the script is updated. |
| `UNSAFE_POLICY` | Run delegate from a project folder, not from your home folder itself. On native Windows delegate is always refused: see [Windows](#windows). |
| Windows: `Python was not found` or `no Python 3.9 or newer was found` | Install Python from python.org, or set `AI_BRIDGE_PYTHON`. See [Windows](#windows). |
| `NOT_SUPPORTED` with `--allow-domain` | Send the task to Claude instead of Copilot |
| `orphaned_running` | Run `stop <job-id>` |
| Claude Code can't leave plan mode: "ai-bridge guardrail" | Do what the reason says: send the plan file unchanged for review with `--file`, fix it until the latest review (by Copilot or Claude) is `APPROVE`, and finish or stop any running delegate job. A job that ended without finishing is cleared by reviewing the plan again after it ended. Then try again. |
| `unverified` | `stop` refuses (exit 17). Check the process ID it prints, then end it by hand if it is yours |
| Copilot doesn't list the skill | Run `copilot plugin list`. If ai-bridge is missing, install it again (see [Set-up](#set-up)). |
| `/ai-bridge` does nothing in Copilot Chat in VS Code | Run **Developer: Reload Window**, and make sure the chat is in **Agent** mode |

## Tests

```bash
python3 -m unittest discover -s plugins/ai-bridge/tests
```

They need no network and call no AI. They run on macOS, Linux and Windows, also in GitHub Actions for each pull request.

## Changes

**1.0.1**

- Works on native Windows: review, discuss, `proof` and the plan guardrail. Delegate is refused there; use WSL2.
- What differs between systems now lives in one file, `scripts/bridge_platform.py`. Nothing changes on macOS and Linux.
- The plan hook starts through `hooks/run_python.sh`. On macOS and Linux that only runs `python3`, as before.
- Added tests.
