#!/bin/sh
# Rebuild everything generated: the development pages, then the stylesheet
# (Tailwind only emits classes it finds in the HTML, so pages come first),
# then stamp the stylesheet's content hash into every page that links it.
set -e
cd "$(dirname "$0")"
python3 build_pages.py "$@"   # ./build.sh render  also re-exports images from the brochure PDFs
TW="tailwindcss@3.4.17 -c tailwind.config.js -i in.css -o assets/tailwind.css --minify"
npx $TW || npx --offline $TW   # offline uses the cached copy when the registry is unreachable
# Keep the licence notice the minifier strips (MIT requires it to travel with the file).
printf '%s\n' '/*! tailwindcss v3.4.17 | MIT License | https://tailwindcss.com | notices: /assets/third-party-licenses.txt */' | cat - assets/tailwind.css > assets/tailwind.css.tmp && mv assets/tailwind.css.tmp assets/tailwind.css
H=$(shasum -a 256 assets/tailwind.css | cut -c1-8)
for f in index.html developments/*/index.html about/index.html invest/index.html privacy/index.html 404.html; do
  sed -i '' -E "s#(assets/tailwind\.css)(\?v=[0-9a-f]+)?\"#\1?v=$H\"#" "$f"
done
# The same for the development pages' own stylesheet and script.
for a in project.css project.js; do
  V=$(shasum -a 256 "assets/$a" | cut -c1-8)
  sed -i '' -E "s#(assets/$a)(\?v=[0-9a-f]+)?\"#\1?v=$V\"#" developments/*/index.html
done
echo "css -> $H"
