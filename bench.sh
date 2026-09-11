#!/bin/bash
for f in maps/easy/*.txt maps/medium/*.txt maps/hard/*.txt; do
    turns=$(python3 main.py "$f" 2>&1 >/dev/null | grep -oP 'turns: \K\d+')
    echo "$f: $turns turns"
done
