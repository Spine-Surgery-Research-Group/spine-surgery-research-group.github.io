#!/bin/bash
# Double-click to rebuild the site and open it in your browser.
cd "$(dirname "$0")" || exit 1
python3 build.py && open public/index.html
