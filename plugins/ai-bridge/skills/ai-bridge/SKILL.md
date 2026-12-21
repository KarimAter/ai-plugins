---
name: ai-bridge
description: Lets Claude Code and GitHub Copilot CLI work together. Use it to ask the other tool to review a plan or change, to hand it a task, or to discuss a topic with it for up to 3 rounds. Triggers include "ask Copilot to review", "get Copilot's opinion", "hand this to Copilot", "discuss with Copilot", "ask Claude to review", "get a second opinion from Claude", "delegate this to Claude", and "check the Copilot job" or "check the Claude job".
---

# AI Bridge

Send a review, a task or a discussion message to the other AI tool, and bring its answer back into this chat. The other tool always runs as a command-line program in the background (`copilot` or `claude -p`). The script sends it the prompt on standard input (stdin, like a pipe), not on the command line, so a large prompt is safe. Every message and answer is saved under `~/.ai-bridge/<project>/<topic>/`.

## Pick the target

- If you are **Claude Code**, use `--to copilot`. If the project has no Copilot, use `--to claude` with `--claude-model <a model different from the one you run on>`.
- If you are **GitHub Copilot**, use `--to claude`, and add `--from copilot`.

The bridge records who is asking. Inside Claude Code (`CLAUDECODE=1`) that is Claude; otherwise it is the tool `--to` does not name. Set it yourself with `--from claude` or `--from copilot` on review, discuss and delegate. A Copilot CLI started from a shell that inherited `CLAUDECODE=1` (for example Claude Code's terminal) is recorded as Claude unless it passes `--from copilot`. Only the label changes, not the proof.

Run the script by its full path, from the user's project folder. The script is `scripts/ai_bridge.py` inside this skill's own folder. In Claude Code that path is `${CLAUDE_PLUGIN_ROOT}/skills/ai-bridge/scripts/ai_bridge.py`. In Copilot CLI, use the folder this SKILL.md was loaded from. Below, `AI_BRIDGE` stands for that full path.

```bash
"$AI_BRIDGE" <command> --to <copilot|claude> --topic <name> ...
```

A topic name is short, lower case, and uses only letters, digits and hyphens, for example `retry-design`. Use a new topic for each new subject.

**On native Windows** `python3` is usually missing or only a stub, so don't run the script directly:

- In Git Bash, go through the launcher, which finds a real Python: `sh "<skill folder>/hooks/run_python.sh" "<skill folder>/scripts/ai_bridge.py" <command> ...`. Below, `"$AI_BRIDGE"` stands for that whole start.
- In PowerShell: `& "<path of python.exe>" "<skill folder>\scripts\ai_bridge.py" <command> ...`. Windows PowerShell 5.1 drops double quotes inside arguments, so put a long prompt or one with quotes in a file and use `--file`.
- `review`, `discuss`, `proof` and the plan hook work. **`delegate` is refused** with `UNSAFE_POLICY` (exit 15), because neither tool has an OS sandbox there that can be trusted. Tell the user, and suggest running the task from WSL2. Never do the task unsandboxed as a way around it.

## Commands

| User asks for | Command |
| --- | --- |
| A review of a plan or a change | `review --to X --topic T --file plan.md` and/or `--prompt "..."`. Add `--diff HEAD` (or another base) to send the git changes and untracked files as evidence. Add `--isolate` to review a temporary copy of the current state. |
| A discussion | `discuss --to X --topic T --prompt "..."`. Run it again on the same topic for the next round. The limit is 3 rounds. |
| A task done by the other tool | `delegate --to X --topic T --prompt "..."`. This returns a job ID at once. For a Claude task that needs a website (for example a package registry), add `--allow-domain <host>`, which can be repeated. |
| How a task is going | `status <job-id>`, `wait <job-id> --timeout 300`, `result <job-id>` |
| To cancel a task | `stop <job-id>` |
| Proof that a plan or task was agreed | `proof --plan-sha256 <hash>` and/or `proof --jobs <id,...>`. Add `--by copilot` or `--by claude` to count one reviewer only. Get the hash with `proof --hash-file <plan file>`. |

**Bash time limits.** review and discuss wait for the answer, up to `--timeout` (default 300 s). Run them with a Bash tool timeout longer than that, for example 600000 ms for the default. Keep `wait --timeout` under the Bash limit too, for example `wait <job-id> --timeout 300` with a 600000 ms Bash timeout. If the Bash call is cut off anyway, the bridge ends the other tool, marks the message failed, keeps the budget reservation and logs the call as `INTERRUPTED` (it does not count as a review).

**Message input.** Give `--prompt`, `--file`, or both. You need at least one. With both, the prompt goes first (the instructions), then the file under a `## File:` heading. A file that can't be read gives `BAD_FILE` (exit 2).

**Extra folders (`--add-dir FOLDER`, repeatable).** For review and discuss only. It lets the read-only tools see another folder. Delegate refuses it with `NOT_SUPPORTED`, because its sandbox stays as it is. A folder is refused with `BAD_PATH` (exit 2) if it doesn't exist, or is your home folder, the root folder, a secret folder (`~/.ssh`, `~/.aws`, `~/.config`, `~/.claude`, `~/.copilot`, `~/Library`, `~/.gnupg`, `~/.kube`, `~/.docker`, on Windows also `~/AppData`, the bridge folder), or holds or sits inside one of those. Add only folders you trust. Copilot also loads `.github/skills` and `.github/agents` from an added folder. The tools stay read-only.

**Review history.** On a review topic, the next review is sent with the earlier rounds. The last 2 rounds are in full. Older rounds are cut to a few lines and the verdict. If the result is too big, you get `TOO_LARGE`.

**Finding the tools.** The script looks for `copilot` and `claude` on `PATH`, then in `~/.nvm`, `/opt/homebrew/bin`, `/usr/local/bin` and `~/.local/bin`. The file must be yours or root's, and not writable by a group or others. You need no `LC_ALL=C` setting or other workaround. To pick a file yourself, set `AI_BRIDGE_COPILOT` or `AI_BRIDGE_CLAUDE`. It must be usable: there is no fallback, and `MISSING_TOOL` names the variable. `AI_BRIDGE_TOOL_DIRS` (folders split by `:`) replaces the fixed folder list. On Windows the script looks on `PATH` (never in the current folder), then in the npm, Node.js, WinGet and `~/.local/bin` folders, for an `.exe` or an npm `.cmd`; the folder list is split by `;`.

## Rules

- **Review and discuss are read-only.** The other tool can read files, but it can't edit them or run a shell.
- **Delegate runs in an OS sandbox.** Tell the user what that means before you start it:
  - Its shell can write only to the current repo and the temp folder. It can't change anything else in the home folder, another repo, or shell startup files.
  - It has no network, so it can't push to git. The exceptions are hosts named with `--allow-domain`, which works for Claude only.
  - It can't read `~/.ssh`, `~/.aws`, `~/.config/gh`, `~/.git-credentials`, `~/.netrc`, `~/.copilot` or the bridge folder.
  - Copilot delegate also gets no web or GitHub tools.
  - **It can still read other files**, and its changes inside the repo are real, so check `git diff` afterwards.
  - Use delegate only if the user asked for the task to be handed over.
- **Delegate refuses to run rather than run unprotected.** `UNSAFE_POLICY` or `UNSAFE_TOOLS` (exit 15) means the sandbox couldn't be set up as required. Tell the user, and suggest `--to claude`.
- **Don't run long work in the foreground.** Delegate always runs as a background job. Check it with `wait`, which returns `running` when its time ends, or with `result`.
- **No call backs.** The other tool can't call you back. If it has questions, it ends its answer with a `QUESTIONS:` block. Show the questions to the user, or answer them in the next discuss round.
- **The round limit is fixed.** `--max-rounds` is 1, 2 or 3, and is set when a topic starts. After the last round, the user decides what happens next.
- **Report the result faithfully.** Show the result line, the verdict, any refused tool uses, and any evidence that was left out. Then summarise the answer. Never turn `INCOMPLETE`, `NO_VERDICT` or `CHANGED_DURING_REVIEW` into an approval.

## Proof before you call anything agreed

Every review, discuss or delegate call that gets as far as sending adds one line to `~/.ai-bridge/<project>/outcomes.jsonl`. Calls refused before that (a bad topic, a busy topic, a bad `--add-dir`, a call back) add no line. The line holds the UTC time, the command, topic, target, result, verdict, job ID, and a sha256 hash of each `--file`. A sha256 hash is a fingerprint of the content: the same text always gives the same hash, and any change gives a different one. Only these lines count: review `APPROVE` or `CHANGES`, discuss `OK` or `FINISHED_WITH_DENIALS`, and delegate `started`, `finished`, `finished_with_denials`, `timed_out`, `stopped` and `budget_reached`. Every other result, including a `failed` delegate job, is logged with `counts: false` and ignored by `proof`. A delegate job adds a `started` line before it starts and an end line when it ends, also when `stop` ends it.

`proof` reads that log. It never changes anything, and both tools can run it.

- `proof --hash-file <file>` prints the hash of a file's content. Before hashing, the text is normalised: bytes that aren't valid UTF-8 are replaced, a BOM at the start is dropped, CRLF becomes LF, spaces and tabs at the end of each line are dropped, and blank lines at the very end are dropped. Blank lines inside the text are kept. The log uses the same function, so the hashes always agree.
- `proof --plan-sha256 <hash>` passes only if the **latest** review of exactly that content, across all topics, is `APPROVE`. A later `CHANGES` on the same content blocks it. A review by Copilot or by Claude counts. Add `--by copilot` or `--by claude` to count only that tool's reviews. It reads only the last 5,000 lines of the log.
- `proof --jobs <id,...>` passes if every listed delegate job ended `finished`. A job that ended without finishing (failed, stopped, timed out, finished with refused tool uses, over budget, or missing) is cleared by an `APPROVE` of the current plan (from the `--by` tool when given) that was logged **after** the job ended, so review the plan again after the job ended. A `lost` job (its runner died with no end record) is not cleared that way: run `stop <job-id>` first to record its end, then review the plan again. A job that is still running always blocks: run `status <job-id>`, then `stop <job-id>` or wait for it to end, then review the plan again. (Clearing needs `--plan-sha256` in the same call.)
- It exits 0 and prints the matching line, or exits 18 with `NO_PROOF` and the reason.

**Rules for both tools:**

- **Never present a plan, a change or a finished delegation as agreed until `proof` passes.** Show the user the `proof` result line and the verdict.
- **Send the plan file unchanged.** Review a plan with `review --to copilot --topic <t> --file <plan file> --prompt "<instructions>"`, or `review --to claude --claude-model <a model different from the one that wrote the plan> --topic <t> --file <plan file> --prompt "<instructions>"`. Put your instructions in `--prompt`, never inside the file. The hash is taken from the file as it is, so an edited or rewrapped copy won't match.

**The plan hook (Claude Code only).** The plugin adds a `PreToolUse` hook for `ExitPlanMode` (`hooks/hooks.json`). Once the bridge is used in a session, Claude Code can't leave plan mode until the **latest** review of the plan file's current content, by Copilot or Claude, is `APPROVE` (a later `CHANGES` from either tool blocks), and every delegate job started in the session has finished or was followed by that `APPROVE`. To count only one reviewer, set `AI_BRIDGE_PLAN_REVIEWERS=claude` or `AI_BRIDGE_PLAN_REVIEWERS=copilot` in the environment Claude Code runs in. The value is a comma list; case and spaces don't matter, and `claude,copilot` or an empty value means either tool. Any other name makes the hook block once the bridge was used in the session, and the reason names the bad value. The hook's fix text shows the Copilot command first, then the Claude one; with the setting, only that tool's. If the hook blocks you, read its reason, run the review it asks for, fix the plan until the latest review is `APPROVE`, then try again. A job that ended without finishing (failed, stopped, timed out, finished with refused tool uses, over budget, or missing) is cleared by an `APPROVE` of the current plan that was logged **after** the job ended, so review the plan again after the job ended. A `lost` job (its runner died with no end record) is not cleared that way: run `stop <job-id>` first to record its end, then review the plan again. A job that is still running always blocks: run `status <job-id>`, then `stop <job-id>` or wait for it to end, then review the plan again. There is no Copilot CLI hook yet.

**Accepted limit.** A session that never calls the bridge is not blocked. The guardrail checks the work only once the bridge is in use. It can't force a review that was never started. It guards against forgetting, not against someone who edits the log on purpose. By default a Claude Code session can clear its own plan with `review --to claude`. The hook does not check that the reviewer model differs from the one that wrote the plan, so pass `--claude-model` with a different model. A Claude reviewer on the same model can share the author's blind spots.

**If the hook blocks you.** When the plan text Claude Code shows differs from the plan file, the hook blocks: put the plan you want to show in the plan file and review that file. Only this session's own bridge calls and delegate jobs count, as its transcript shows them; another session's never block it. A resumed session keeps its earlier calls and jobs: run a fresh review of the plan. If the transcript can't be read and the outcomes log is too long to check this session, start a new session. A job whose folder is missing counts as `missing` and a later `APPROVE` clears it. If you are stuck, ask the user: they can turn the guardrail off by disabling the plugin in `/plugin`, or leave plan mode by hand.

## Reading the result

The first line is `ai-bridge: <RESULT> (...)`, printed on stderr, and the answer follows on stdout.

| Result | Meaning | Exit code |
| --- | --- | --- |
| `APPROVE` or `CHANGES` | Review verdict | 0 |
| `OK` | Discuss round answered | 0 |
| `NO_VERDICT` | The reviewer gave no valid verdict line | 3 |
| `CHANGED_DURING_REVIEW` | What the review covered changed during it: the `--file` inputs (with no `--diff`), otherwise the repo | 4 |
| `INCOMPLETE` | Some evidence didn't fit, so the verdict doesn't count | 5 |
| `TOO_LARGE` | The message plus earlier rounds is over `--max-input-kb`. Nothing was sent. | 5 |
| `FAILED` or `TIMED_OUT` | Nothing was answered, and the attempt is saved under `failed/` | 1 or 7 |
| `FINISHED_WITH_DENIALS` | The other tool finished, but some tool uses were refused. Review and discuss exit 0, delegate exits 6. List the refusals. | 0 or 6 |
| `ROUND_LIMIT`, `TOPIC_BUSY`, `NO_CALL_BACK` | The call was refused | 2 or 13 |
| `BAD_FILE`, `BAD_PATH`, `BAD_OPTION`, `NOT_SUPPORTED` | A bad input or an unsupported option. Nothing was sent. | 2 |
| `MISSING_TOOL` | The other tool wasn't found, or isn't a safe file | 2 |
| `MISSING_FOLDER` | The working folder is gone | 2 |
| `JOB_NOT_STARTED` | The background process that runs the job didn't record itself within 5 seconds. The message names the job ID and `runner.log`. | 1 |
| `BUDGET_EXCEEDED` | Today's limit would be passed. Nothing was sent. | 14 |
| `UNSAFE_POLICY`, `UNSAFE_TOOLS` | The delegate sandbox couldn't be set up as required. Nothing was sent. | 15 |
| `BUDGET_REACHED` | Copilot hit its credit cap partway through | 16 |
| `INTERRUPTED` | The call was stopped by Ctrl-C, SIGTERM or SIGHUP (for example a Bash timeout). The other tool was ended and the attempt is saved under `failed/`. | 128 + the signal number (130, 143 or 129) |
| `NO_PROOF` | `proof` found no `APPROVE` for that content, or a job that is running or ended without finishing and was not followed by an `APPROVE` | 18 |

Job states from `status`, `wait` and `result` are `running`, `finished`, `finished_with_denials`, `failed`, `budget_reached`, `timed_out`, `stopped`, `orphaned_running`, `unverified` and `lost`. `result` exits with 0 only for `finished`. `orphaned_running` means the tool is still alive after the background process that runs the job ended. Use `stop` to end it. `unverified` means a process is alive but ai-bridge can't prove it is the job's tool. `stop` then refuses with exit code 17, sends no signal, and prints the process ID so you can end it by hand. `result` also exits 17 for an `unverified` job. Never end a process you can't tie to the job.

## Cost

There are limits per run and per day. Every answer ends with a line showing today's spending.

- **Per run:**
  - Each Claude run is capped by `--max-budget-usd` (default 1.00 USD).
  - Each Copilot run is capped by Copilot's `--max-ai-credits`, about 30 new AI credits per call. 1 credit is 0.01 USD.
- **Per day:** Copilot 300 AI credits (3 USD) and Claude 10 USD, across all topics. The limits are set in `~/.ai-bridge/budget.json`.
  - Before each run, the script reserves that run's full cap. If the reservation would go over the day's limit, the call is refused with `BUDGET_EXCEEDED` and nothing is sent.
  - After the run, the reservation is replaced with the spending the tool reported.
  - A run that reports no usage, because it failed, timed out or was killed, keeps its full reservation. It is shown as "reserved or unknown", never as reported spending.
  - A day is a calendar day in the Mac's local time zone. A run counts toward the day it started, even if it ends after midnight.
- **Copilot's limits are soft.** Copilot only learns what a model response cost after the response arrives, so one response of unknown size can take a run, and the day, past its limit. Later calls are then refused. Claude's caps are firm.
- **Release rule.** A reservation is given back only when the tool never started, or it failed or was killed by a signal within 5 seconds and its output shows no usage, assistant or model event. A timeout, a stop, a clean exit or an empty answer keeps the reservation.
- **Limits on inputs.** `--max-budget-usd` is up to 1000 (the daily limit still applies). `--max-input-kb` is up to 10240. `--job-timeout` is up to 7 days.
- **Repairing `~/.ai-bridge/budget.jsonl`.** A line that can't be read, and may be a reservation, counts at the full per-run cap on its own day. When its day can't be read, it is counted on one fixed day: the day of the nearest readable reservation before it, else the nearest one after it, else the day the file was last changed. So it is never counted again on a later day. The warning names the line number. To clear it, fix or remove that line by hand.
- Each topic's own totals are in its `ledger.jsonl`.

## Permissions a caller needs

When the calling tool runs without a person to approve commands, allow only this script:

- Copilot CLI: `--allow-tool 'shell(<full path of scripts/ai_bridge.py>:*)'`
- Claude Code: the permission rule `Bash(${CLAUDE_PLUGIN_ROOT}/skills/ai-bridge/scripts/ai_bridge.py:*)`

Other options: `--copilot-model`, `--claude-model`, `--max-input-kb` (default 200, up to 10240), `--max-output-kb` (default 20), `--trust-repo` (lets Copilot trust the repo's own settings).
