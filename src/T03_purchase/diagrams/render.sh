#!/usr/bin/env sh
# Render every .mmd in this folder to ../img/<name>.png
# PNG (3x) so the Prompt font is baked in; an SVG inside <img> cannot use the slide's web font.
cd "$(dirname "$0")"
for f in *.mmd; do
  pnpm exec mmdc -i "$f" -o "../img/${f%.mmd}.png" -c mermaid-config.json -p puppeteer-config.json -b transparent -s 3
done
