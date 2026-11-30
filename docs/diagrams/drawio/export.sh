#!/bin/bash
# usage: export.sh <key> ... (2 = Figure 2.1 conceptual, 3..8 = Figures 2.2..2.7) ; PNG of each page into ./png_erd
D="/c/Program Files/draw.io/draw.io.exe"
mkdir -p png_erd
for n in "$@"; do "$D" -x -f png -b 8 -s ${SCALE:-1.5} -p $((n-1)) -o "png_erd/erd-$n.png" CryptoPilot_SDD_ERD.drawio >/dev/null 2>&1; done
