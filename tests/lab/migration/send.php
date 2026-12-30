<?php
chdir(__DIR__.'/app');
$_SERVER['SERVER_NAME']='127.0.0.1:18372';
$_SERVER['SERVER_PROTOCOL']='HTTP/1.1';
$_SERVER['PHP_SELF']='/index.php';
require 'config.php';
set_system_locale(DOMAIN_ADMIN);
$m=RescueMe\Missing::get(42);
if(!$m->sendSMS()) exit(1);
echo encrypt_id(42),"\n";
