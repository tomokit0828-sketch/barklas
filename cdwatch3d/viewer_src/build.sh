#!/bin/sh
# ビューアを1ファイルの HTML にまとめる:  cd viewer_src && npm i three esbuild @gltf-transform/core @gltf-transform/functions @gltf-transform/extensions && python3 tex.py && sh build.sh
cd "$(dirname "$0")" && { [ -d /tmp/cdw_tex ] || python3 tex.py; } && node prepare.mjs && NODE_PATH="${NODE_PATH:-node_modules}" "${ESBUILD:-node_modules/.bin/esbuild}" main.js --bundle --minify --format=iife --target=es2020,safari15 --loader:.glb=binary --loader:.jpg=dataurl --loader:.png=dataurl --loader:.webp=dataurl --outfile=/tmp/cdw_viewer.js --log-level=warning &&
node -e '
const fs=require("fs");const js=fs.readFileSync("/tmp/cdw_viewer.js","utf8").replace(/<\/script/g,"<\\/script");
fs.writeFileSync("../viewer.html",fs.readFileSync("template.html","utf8").replace("/*BUNDLE*/",()=>js).replace("POSTER",()=>"data:image/jpeg;base64,"+fs.readFileSync("poster.jpg","base64")))' && rm /tmp/cdw_viewer.js /tmp/cdw_view.glb
