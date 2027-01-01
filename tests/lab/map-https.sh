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
function Model(options) { Object.assign(this,options) }
function Marker(options) { Object.assign(this,options); this.appendChild=image=>this.image=image }
function element(){return new Proxy({}, {get:()=>()=>element()})}
for(const file of process.argv.slice(2)){
 const ctx={google:{maps:{}},R:{format_dtg:String,format_since:String},document:{createElement:()=>({})},
   markers:[],circles:[],infowindows:[],posFormat:'test',lastInfoWindow:null,
   map:{panTo(p){this.center=p},setZoom(){}},$:element}
 require('node:vm').runInNewContext(require('node:fs').readFileSync(file,'utf8'),ctx)
 // Simulate Maps loading after the application bundle.
 ctx.google={maps:{marker:{AdvancedMarkerElement:Marker},Circle:Model,InfoWindow:Model,
   LatLng:Model,event:{addListener(){}}}}
 for(const [accuracy,color] of [[5,'green'],[500,'yellow'],[900,'red'],[10,'green']]){
   ctx.R.map.addPosition(1,2,accuracy,0,'test','test','now')
   const marker=ctx.markers.at(-1)
   assert.equal(marker.image.src,'https://www.google.com/intl/en_us/mapfiles/ms/micons/'+color+'-dot.png')
   assert.equal(ctx.circles.at(-1).center,marker.position)
   ctx.R.map.panTo(ctx.markers.length-1)
   assert.equal(ctx.map.center,marker.position)
 }
 assert.notEqual(ctx.markers[0].image,ctx.markers[3].image)
 console.log('OK',file)
}
JS
