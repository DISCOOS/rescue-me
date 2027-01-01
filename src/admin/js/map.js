R = R || {};
R.map = {};
(function() {
    /**
     * Load Google Map into given div
     * 
     * @param string id Element id
     * @param double lat Latitude
     * @param double lon Longitude
     * @param double acc Accuracy
     * @param string type Base map type
     */    
    R.map.load = function (id, lat, lon, acc, type) {
        type = type || google.maps.MapTypeId.TERRAIN;
        var mapProp = {
            mapId: rescueMapId,
            center: new google.maps.LatLng(lat, lon),
            zoom: R.map.getZoom(acc),
            minZoom: 7,
            mapTypeId: type,
            mapTypeControl: true,
            streetViewControl: false,

            mapTypeControlOptions: {
                mapTypeIds: [
                    'statkart.topo',
                    'statkart.topograatone',
                    'osm',
                    google.maps.MapTypeId.ROADMAP,
                    google.maps.MapTypeId.SATELLITE,
                    google.maps.MapTypeId.HYBRID,
                    google.maps.MapTypeId.TERRAIN
                ],
                style: google.maps.MapTypeControlStyle.DROPDOWN_MENU
            }

        };
        map = new google.maps.Map(document.getElementById(id), mapProp);
        map.mapTypes.set('statkart.topo', new google.maps.plugins.ogc.WmsMapType({
            url: "https://wms.geonorge.no/skwms1/wms.topo?",
            layers: "topo",
            name: "Norway Topo",
            alt: "topo",
            maxZoom: 18
        }));
        map.mapTypes.set('statkart.topograatone', new google.maps.plugins.ogc.WmsMapType({
            url: "https://wms.geonorge.no/skwms1/wms.topograatone?",
            layers: "topograatone",
            name: "Norway Topo Gray",
            alt: "topograatone",
            maxZoom: 18
        }));
        map.mapTypes.set('osm', new R.map.OsmMapType("Open Street Map"));

        google.maps.event.addListener(map, 'click', function() {
            if (lastInfoWindow !== null) {
                lastInfoWindow.close();
            }
        });

    };

    R.map.getMarkerImage = function (color) {
        var image = document.createElement('img');
        image.src = 'https://www.google.com/intl/en_us/mapfiles/ms/micons/' + (color || 'red') + '-dot.png';
        image.width = image.height = 32;
        image.alt = '';
        return image;
    };



    /*/ NOT IN USE
    R.map.StatkartMapType = function (name, layer) {
        this.layer = layer;
        this.name = name;
        this.alt = name;
        this.tileSize = new google.maps.Size(256, 256);
        this.maxZoom = 18;
        this.getTile = function(coord, zoom, ownerDocument) {
            var div = ownerDocument.createElement('DIV');
            div.style.width = this.tileSize.width + 'px';
            div.style.height = this.tileSize.height + 'px';
            div.style.backgroundImage = "url(http://opencache.statkart.no/gatekeeper/gk/gk.open_gmaps?layers=" +
                    this.layer + "&zoom=" + zoom + "&x=" + coord.x + "&y=" + coord.y + ")";
            return div;
        };
    };
    */

    R.map.OsmMapType = function (name) {
        this.name = name;
        this.alt = name;
        this.tileSize = new google.maps.Size(256, 256);
        this.maxZoom = 18;
        this.getTile = function(coord, zoom, ownerDocument) {
            // "Wrap" x (longitude) at 180th meridian properly
            // NB: Don't touch coord.x: because coord param is by reference,
            // and changing its x property breaks something in Google's lib
            var tilesPerGlobe = 1 << zoom;
            var x = coord.x % tilesPerGlobe;
            if (x < 0) {
                x = tilesPerGlobe+x;
            }
            // Wrap y (latitude) in a like manner if you want to enable vertical infinite scrolling
            var div = ownerDocument.createElement('DIV');
            div.style.width = this.tileSize.width + 'px';
            div.style.height = this.tileSize.height + 'px';
            div.style.backgroundImage = "url(https://tile.openstreetmap.org/" + zoom + "/" + x + "/" + coord.y + ".png)";
            return div;
        };
    };

    R.map.panTo = function (markerNo) {
        if (lastInfoWindow !== null) {
            lastInfoWindow.close();
            lastInfoWindow = null;
        }
        map.panTo(markers[markerNo].position);
        map.setZoom(R.map.getZoom(markers[markerNo].acc));
    };

    R.map.getZoom = function (acc) {
        if (acc >= 0 && acc < 200)
            return 16;
        else if (acc > 0 && acc < 750)
            return 15;
        else if (acc > 0 && acc < 1200)
            return 14;
        else if (acc > 0 && acc < 1500)
            return 13;
        else
            return 11;
    };
    
    R.map.addPosition = function(lat, lon, acc, alt, posText, posTextClean, timestamp) {
        var color = 'green';
        if (acc > 750)
            color = 'red';
        else if (acc > 400)
            color = 'yellow';
        
        markerNo = markers.length;
        
        markers[markerNo] = new google.maps.marker.AdvancedMarkerElement({
                  map: map,
                  position: new google.maps.LatLng(lat, lon),

                  title: '+/- '+acc+' meter ('+R.format_dtg(timestamp)+')'
            });
        markers[markerNo].appendChild(R.map.getMarkerImage(color));
        circles[markerNo] = new google.maps.Circle({
                  strokeColor: color,
                  fillOpacity: 0.1,
                  map: map,
                  center: markers[markerNo].position,
                  radius: acc
            });
        infowindows[markerNo] = new google.maps.InfoWindow({
                content: '<u>'+posFormat+':</u><br /> '+
                         posText+'<br /><br />'+
                         '<u>Tidspunkt:</u> '+timestamp +'<br />'+
                         '<u>H&oslash;yde:</u> '+alt +' moh<br />'+
                         '<u>N&oslash;yaktighet:</u> ± '+acc+' meter'
            });
         R.map.bindMarker(markers[markerNo], map, infowindows[markerNo])
         markers[markerNo].acc = acc;

         var li = $("<li/>", {"class": "position text-left clearfix well well-small", 
                              "id": "position-"+markerNo,
                              "data-pan-to": markerNo});
        
        R.map.bindLiElement(li, markers[markerNo], map, infowindows[markerNo]);
        var span = $("<span/>").html(posTextClean + ' &plusmn; '+acc+' m');
        var time = $("<time/>", {"datetime": timestamp}).text(R.format_since(timestamp));
                
        span.append(time);
        li.append(span);

         if (acc <= 1000) {
            $('#under1km').prepend(li);
            $('#under1kmtitle').show();
         }
         else {
            $('#over1km').prepend(li);
            $('#over1kmtitle').show();
         }
    };
    
    R.map.showInfoWindow = function(marker, map, infowindow) {
        if (lastInfoWindow !== null) {
                lastInfoWindow.close();
            }
        lastInfoWindow = infowindow;
        infowindow.open(map,marker);
    };
    
    R.map.ajaxAddPos = function(data) {
        try {
            var p = $.parseJSON(data.html.trim());
            R.map.addPosition(p.lat, p.lon, parseInt(p.acc), p.alt, p.posText, 
                        p.posTextClean, p.timestamp);
            R.map.panTo(markers.length-1);
        } catch(err) {
            // TODO: Handle multiple new positions!
            // Currently, it doesn't handle more than one position per request
            // If there are more, a SyntaxError is triggered - workaround with reload
            location.reload();
        }
    };
    
    R.map.bindMarker = function(marker, map, infowindow) {
        google.maps.event.addListener(marker, 'click', function() { 
            R.map.showInfoWindow(marker, map, infowindow)
	}); 
    };
    
    R.map.bindLiElement = function(li, marker, map, infowindow) {
        li.click(function() {
            R.map.panTo(li.attr('data-pan-to'));
            R.map.showInfoWindow(marker, map, infowindow);
        });
    };
}());
