<?php
namespace RescueMe {
    class DB {
        static function escape($v){return $GLOBALS['db']->real_escape_string($v);}
        static function query($sql){
            $db=$GLOBALS['db'];
            while ($db->more_results()) $db->next_result();
            return $db->query($sql);
        }
        static function isEmpty($r){return !$r || !$r->num_rows;}
    }
}
namespace {
    if (PHP_SAPI === 'cli') parse_str($argv[1],$_GET);
    const DB_HOST='localhost', DB_USERNAME='root', DB_PASSWORD='', DB_NAME='synthetic';
    $db = new mysqli(DB_HOST,DB_USERNAME,DB_PASSWORD,DB_NAME);
    require '/workspace/stats-prototype/src/inc/common.inc.php';
    require __DIR__.'/shared.php';
}
