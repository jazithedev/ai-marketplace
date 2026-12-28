#!/usr/bin/env bash
# Copies the price list to the partner server when it differs from this release.
# Refuses to replace newer prices with older ones, so the clone needs full history.
set -euo pipefail

COMMIT=$(git log -1 --format=%H -- price-list)
PUBLISHED=$(ssh "$PARTNER_HOST" 'cat /data/published-commit 2>/dev/null || true')

if [ "$PUBLISHED" = "$COMMIT" ]; then
    echo "The partner already has these prices."
    exit 0
fi

if [ -n "$PUBLISHED" ] && ! git merge-base --is-ancestor "$PUBLISHED" HEAD; then
    echo "The partner has prices from $PUBLISHED, which is not part of this release. Nothing was changed."
    exit 1
fi

scp price-list/prices.csv "$PARTNER_HOST:/data/prices.csv.new"
ssh "$PARTNER_HOST" "mv /data/prices.csv.new /data/prices.csv && echo '$COMMIT' > /data/published-commit"
