#!/bin/bash
set -eu
root=$(dirname "$(realpath "$0")")
work=$(mktemp -d /workspace/mapcheck.XXXXXXXX)
cd "$work"
bash "$root/setup" 84
cd 84/src
/workspace/runtime/php -d display_errors=stderr -r 'require "min/lib/JSMin.php"; echo JSMin::minify(file_get_contents("admin/js/map.js"));' > "$work/map.min.js"
node - admin/js/map.js "$work/map.min.js" <<'JS'
const assert = require('node:assert/strict')
function Image(url) {this.url=url}
for(const file of process.argv.slice(2)){
 const ctx={R:{},google:{maps:{MarkerImage:Image,Size:Image,Point:Image}}}
 require('node:vm').runInNewContext(require('node:fs').readFileSync(file,'utf8'),ctx)
 const map=ctx.R.map
 for(const color of ['red','green','yellow']){
   assert.equal(map.getMarkerImage(color).url,'https://www.google.com/intl/en_us/mapfiles/ms/micons/'+color+'-dot.png')
 }
 assert.equal(map.getMarkerImage(),map.icons.red)
 console.log('OK',file)
}
JS
