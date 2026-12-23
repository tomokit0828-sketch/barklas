#!/bin/sh
# ビューアを1ファイルの HTML にまとめる:  cd viewer_src && npm i three esbuild @gltf-transform/core @gltf-transform/functions @gltf-transform/extensions && sh build.sh
cd "$(dirname "$0")" && node prepare.mjs && NODE_PATH="${NODE_PATH:-node_modules}" "${ESBUILD:-node_modules/.bin/esbuild}" main.js --bundle --minify --format=iife --target=es2020,safari15 --loader:.glb=binary --loader:.jpg=dataurl --loader:.png=dataurl --outfile=/tmp/watchd_viewer.js --log-level=warning &&
node -e '
const fs=require("fs");const js=fs.readFileSync("/tmp/watchd_viewer.js","utf8").replace(/<\/script/g,"<\\/script");
fs.writeFileSync("../viewer.html",fs.readFileSync("template.html","utf8").replace("/*BUNDLE*/",()=>js).replace("POSTER",()=>"data:image/jpeg;base64,"+fs.readFileSync("poster.jpg","base64")))' && rm /tmp/watchd_viewer.js /tmp/watchd_view.glb
