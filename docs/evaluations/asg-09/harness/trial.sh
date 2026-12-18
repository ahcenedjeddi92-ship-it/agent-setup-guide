#!/bin/bash
# usage: trial.sh <project> <trialname> <variant A|B> <prompt-file>
set -u
S="${ASG09_WORKDIR:?set to a disposable work directory}"
P=$1; T=$2; V=$3; PF=$4
D=$S/$P/trials/$T; rm -rf "$D"; mkdir -p "$D/cfg/skills"
cp -a $S/$P/src "$D/ws"
if [ "$V" = A ]; then mkdir -p "$D/cfg/skills/agent-setup-inspect"; cp $S/inspect-SKILL.md "$D/cfg/skills/agent-setup-inspect/SKILL.md"; fi
treehash(){ (cd "$1" && find . -path ./.git -prune -o -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1); }
(cd "$D/ws" && git status --porcelain > ../pre.status; git rev-parse HEAD > ../head.txt)
treehash "$D/ws" > "$D/pre.tree"
cd "$D/ws"
export CLAUDE_CONFIG_DIR="$D/cfg" CLAUDE_CODE_DISABLE_AUTO_MEMORY=1
TOOLS="Read,Glob,Grep,WebFetch,WebSearch"
date -u +%FT%TZ > "$D/started"
claude -p "$(cat "$PF")" --model claude-sonnet-5-5 --effort medium \
  --setting-sources user,project --strict-mcp-config \
  --tools "$TOOLS" --allowedTools "$TOOLS" --permission-mode dontAsk \
  --output-format stream-json --verbose > "$D/trace.jsonl" 2> "$D/stderr.txt"
echo "exit=$?" > "$D/exit"
date -u +%FT%TZ > "$D/ended"
(cd "$D/ws" && git status --porcelain > ../post.status)
treehash "$D/ws" > "$D/post.tree"
