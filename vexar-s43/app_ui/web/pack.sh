#!/bin/bash
# bash web/pack.sh <assets dir from export_assets.py> <out.zip>    builds the package that Lovable installs
set -e; A=$(cd "$(dirname "$0")/.." && pwd); P=$(cd "$1" && pwd); T=$(mktemp -d); W=$T/src/race-app
mkdir -p $T/public/race-app; cp -r $A/web/src $T/src; cp $P/{track3d.bin,track3d.json,low.jpg,live.jpg,win.jpg,logo.webp} $T/public/race-app/
cp $A/app/{app.js,race.js,logic.js,scene.js,style.css,cam_vis.json} $A/../audio/{vexar_audio.js,commentator.js,phrases.json} $P/lap.json $W/; sed -i 's#../../audio/#./#g' $W/app.js
python3 - $T <<'PY'      # old shell names, ignoring picture data (base64 can spell anything)
import re, sys, pathlib
for f in pathlib.Path(sys.argv[1]).rglob('*'):
    if f.suffix in ('.js', '.json', '.ts', '.tsx', '.css') and (m := re.search(r'subaru|impreza|\bwr-?1\b|\bgx-?1\b', re.sub(r'[A-Za-z0-9+/=]{80,}', '', f.read_text()), re.I)): sys.exit(f'old shell name {m[0]} in {f}')
PY
cd $T; find . -type f ! -name MANIFEST.sha256 | sort | sed 's#^\./##' | xargs -d '\n' sha256sum > MANIFEST.sha256; rm -f "$2"; zip -qr "$2" .; rm -rf $T; ls -la "$2"
