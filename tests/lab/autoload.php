<?php
spl_autoload_register(function($c){
    $p=__DIR__.'/../classes/'.str_replace('\\','/',$c).'.php';
    if(is_file($p))require $p;
});
require_once __DIR__.'/../classes/gPoint.class.php';
