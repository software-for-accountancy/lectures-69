#!/usr/bin/env sh
# Render every .mmd in this folder to ../img/<name>.svg
cd "$(dirname "$0")"
for f in *.mmd; do
  pnpm exec mmdc -i "$f" -o "../img/${f%.mmd}.svg" -c mermaid-config.json -p puppeteer-config.json -b transparent
done
