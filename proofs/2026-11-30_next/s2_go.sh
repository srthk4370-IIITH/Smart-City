#!/usr/bin/env bash
# s2_go.sh <in.jsonl> <out.jsonl>: run the deployed Go rules on the frozen cases (temporary zz test in backend, removed on exit)
set -u
BE=/mnt/c/Users/hp/Desktop/qidk/Code/smart-city-edge-agent/app/backend
T=$BE/zz_paper_rules_test.go
cp "$(dirname "$0")/zz_paper_rules_test.go.txt" "$T"
trap 'rm -f "$T"' EXIT
export PATH=$HOME/gosdk/go/bin:$PATH GOFLAGS=-mod=mod GOMAXPROCS=2
cd "$BE" && PAPER_RULES_IN="$1" PAPER_RULES_OUT="$2" nice go test -count=1 -run '^TestZZPaperRules$' -v . 2>&1 | tail -5
