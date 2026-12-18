#!/bin/bash
# usage: evalrun.sh <project> <case> <rep>
set -u
S="${ASG09_WORKDIR:?set to a disposable work directory}"; P=$1; C=$2; R=$3
D=$S/$P/evals/$C-eval$R; rm -rf "$D"; mkdir -p "$D/cfg/skills/agent-setup-evaluate" "$D/ws"
cp $S/evaluate-SKILL.md "$D/cfg/skills/agent-setup-evaluate/SKILL.md"
cp $S/$P/eval/inputs/$C-report.md $S/$P/eval/inputs/$C-evidence.md "$D/ws/"
cd "$D/ws"
export CLAUDE_CONFIG_DIR="$D/cfg" CLAUDE_CODE_DISABLE_AUTO_MEMORY=1
TOOLS="Read,Glob,Grep,WebFetch,WebSearch"
claude -p "/agent-setup-evaluate $C-report.md $C-evidence.md" --model claude-sonnet-5-5 --effort medium \
  --setting-sources user,project --strict-mcp-config \
  --tools "$TOOLS" --allowedTools "$TOOLS" --permission-mode dontAsk \
  --output-format stream-json --verbose > "$D/trace.jsonl" 2> "$D/stderr.txt"
echo "exit=$?" > "$D/exit"
