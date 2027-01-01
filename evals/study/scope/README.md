# Packet-only review experiment

Use this for a narrow second opinion when the reviewer already has the relevant rule, changed code, caller, tested revision and evidence. A packet that omits necessary information should receive HOLD. A technical finding here carries no merge, dispatch or release authority. This exercise does not substitute for Forge's independent review or a required project gate.

## Reproduce the synthetic test

Use a trusted, disposable environment. Keep the answer key, transcripts and harness outside an empty working directory. Supply exactly one packet per fresh session. The experiment used the shared review guidance and each of 30 cases once on each model at medium effort. For example, from this folder generate a single input before changing to the empty directory.

```sh
REVIEW_DIR="$PWD"
session=$(mktemp -d)
mkdir "$session/work"
python3 -B - <<'PY' > "$session/input.txt"
from pathlib import Path
from packets import prompt, packets
guide = Path("../../../skills/forge/references/review.md").read_text()
n = 0
print(prompt(guide, packets()[n][2], n))
PY
```

Run only in an approved host with the intended capabilities disabled. Preserve required organizational controls. The following is the local experiment configuration on Codex CLI 0.180.0-alpha.5.1. Check the installed version and options. If the equivalent restrictions are unavailable, do not claim an isolated review. Running this step uses model quota. CI never runs it.

```sh
cd "$session/work" || exit 1
code=0
codex -a never exec --ephemeral --ignore-user-config --no-read-memories \
  --no-subagents --web-search disabled --sandbox read-only \
  --disable apps --disable computer_use --disable plugins --disable in_app_browser \
  --disable shell_tool --disable unified_exec --skip-git-repo-check \
  --effort medium --model gpt-6.2-sol --json - \
  < "$session/input.txt" > "$session/events.jsonl" || code=$?
python3 -B "$REVIEW_DIR/limited.py" "$code" < "$session/events.jsonl"
```

Use private unique paths for concurrent runs. Match the verdict to the frozen answer key only after scoring. Keep failed attempts. This example filters the trusted host's complete event stream. It rejects unknown activity, interrupted turns and error events even when a final answer follows. An event filter can reject an answer after a tool use. Only the host can prevent the action. Check the working directory separately.

For managed hosts consult the [Codex CLI reference](https://developers.openai.com/codex/cli/reference) and the [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference). Claude Code separately controls built-in tools (`--tools ""`) and connected tools (`--disallowedTools "mcp__*"`). The Codex event parser cannot validate Claude events. No Claude review trial was run.
