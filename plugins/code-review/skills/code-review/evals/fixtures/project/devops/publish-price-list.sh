#!/usr/bin/env bash
# Copies the price list to the partner server. Started by hand.
set -euo pipefail

scp price-list/prices.csv "$PARTNER_HOST:/data/prices.csv"
