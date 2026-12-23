#!/bin/sh
# ビューアを1ファイルの HTML にまとめる:  cd viewer_src && npm i three esbuild && sh build.sh
cd "$(dirname "$0")" && NODE_PATH="${NODE_PATH:-node_modules}" "${ESBUILD:-node_modules/.bin/esbuild}" main.js --bundle --minify --format=esm --loader:.glb=binary --outfile=/tmp/watch_viewer.js --log-level=warning &&
node -e '
const fs=require("fs");const js=fs.readFileSync("/tmp/watch_viewer.js","utf8").replace(/<\/script/g,"<\\/script");
fs.writeFileSync("../viewer.html",fs.readFileSync("template.html","utf8").replace("/*BUNDLE*/",()=>js))' && rm /tmp/watch_viewer.js
