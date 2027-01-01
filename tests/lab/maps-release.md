# Admin asset release checks

1. Run `php tests/lab/minify-etag.php` on PHP 8.4. Release the Minify change independently. Request admin.css, admin.js and map.js with gzip, then repeat with the returned If-None-Match value. Require 200 with the correct type, 304 for an unchanged asset and 200 with a stale validator.
2. Run `bash tests/lab/map-https.sh` in the lab. Configure GOOGLE_MAP_ID in the PHP configuration with a JavaScript map ID from the Maps project before production. The DEMO_MAP_ID fallback is for testing only.
3. Publish both admin scripts and PHP templates together. Refresh generated bundles and allow old browser caches to expire. On a synthetic case check a cold load, reload, delayed Maps response, map layers, two same-color markers, accuracy rings, marker clicks, list panning, incoming positions and geocoding on close. Check for Maps warnings and verify the failure message when the API is unavailable.
4. If any map check fails, restore the previous templates and scripts together and refresh bundles. Keep the independent Minify fix.
