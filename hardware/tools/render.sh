#!/bin/bash
# render.sh pcb out.png layers
kicad-cli pcb export svg --exclude-drawing-sheet --page-size-mode 2 -l "$3" -o build/r.svg "$1" >/dev/null && python3 -c "import cairosvg,sys; cairosvg.svg2png(url=\"build/r.svg\", write_to=sys.argv[1], output_width=1800, background_color=\"white\")" "$2"
