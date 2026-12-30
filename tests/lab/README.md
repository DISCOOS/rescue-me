# Lokal verifikasjon
Test har region se-sto (Stockholm). Dagens produksjon er i London.
Ingen av kommandoene nedenfor skal kjøres på produksjonsserveren.
Kjør i den eksisterende isolerte Linux-laben med begge Git-grenene tilgjengelige.
- bash tests/lab/map-https.sh tester kartmarkørene fra HEAD med og uten JSMin.
- bash tests/lab/run sammenligner prod og HEAD. Krever lokale PHP- og databasebinærer, sertifikater for mock, PSR og vendor fra /workspace samt den festede Nexmo-commiten på fix/nexmo-auth. Returkode 2 med HOLD betyr at duplikatposisjon eller endret kvitteringstid fortsatt må avklares.
- bash tests/lab/release.sh bruker lokal Ansible og tester bytte av kildekode, ny kjøring, tilbakeføring og stopp ved nødfiks. Kun kildekode. Ingen database, konfigurasjon, avhengigheter eller webserver aktiveres. Tilbakeføring av kode dekker ikke nye databaseskrivinger.
Før deploy må testserverens egne rettelser sammenlignes med Git, uten å hente hemmeligheter. Bygg vendor fra låsefil og klargjør Minify, språk, SMS-mock og helsesjekk i ny release før aktivering.
