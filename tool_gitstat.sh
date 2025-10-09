#!/bin/bash
echo "========== GIT STATISTICS =========="
git log --pretty=tformat: --numstat | awk '{added += $1; removed += $2} END {print "  Total added lines:\t", added, "\nTotal removed lines:\t", removed, "\n          Net lines:\t", added - removed}'
echo ""
