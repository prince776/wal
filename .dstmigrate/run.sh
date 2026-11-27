#!/bin/sh
# Re-run the wal migration from the base commit (v1.3.8): go-dst-kit's
# dstmigrate, then the hand edits in manual.py. The files this fork adds
# (dst.go, dst_*_test.go) are not touched.
# Usage: .dstmigrate/run.sh  (from the repo root; DSTKIT is go-dst-kit's
# checkout, default ../go-dst-kit-rosedb)
set -e
BASE=v1.3.8
DSTKIT=${DSTKIT:-../go-dst-kit-rosedb}
BIN=$(mktemp -d)/dstmigrate
(cd "$DSTKIT/dstlint" && GOTOOLCHAIN=go1.25.0 go build -o "$BIN" ./cmd/dstmigrate)
git checkout -q $BASE -- wal.go segment.go options.go wal_test.go segment_test.go
mkdir -p .dstmigrate/aside && mv dst.go .dstmigrate/aside/ 2>/dev/null || true
GOTOOLCHAIN=go1.25.0 "$BIN" -world 'WAL=$.w,segment=$.w' . 2>&1 | grep -v '^rewrote' || true
mv .dstmigrate/aside/dst.go . 2>/dev/null || true
python3 .dstmigrate/manual.py
gofmt -w wal.go segment.go options.go dst.go wal_test.go segment_test.go
git reset -q
