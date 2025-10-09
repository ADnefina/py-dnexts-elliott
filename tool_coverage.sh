#!/usr/bin/env bash
set -e


# ./tool_coverage.sh run
# ./tool_coverage.sh combine
# ./tool_coverage.sh clean


case "$1" in
  run)
    coverage erase
    coverage run -m pytest
    coverage report -m
    coverage html
    ;;
  combine)
    coverage combine
    coverage report -m
    coverage html
    ;;
  clean)
    rm -f .coverage .coverage.* coverage.xml
    rm -rf htmlcov
    ;;
  *)
    echo "Usage: $0 {run|combine|clean}"
    exit 1
    ;;
esac



