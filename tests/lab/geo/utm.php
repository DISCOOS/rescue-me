<?php
require $argv[1];
$fail=0; $total=0;
foreach(file(__DIR__.'/fixtures.txt') as $line){
 if($line[0]=='#')continue;
 list($lat,$lon,$zone,$e,$n)=explode(' ',trim($line));
 $p=new gPoint();
 $p->setLongLat((float)$lon,(float)$lat);
 $p->convertLLtoTM();
 $err=hypot($p->E()-$e,$p->N()-$n);
 $ok=$zone===$p->Z() && $err<0.5 && floor($e)==floor($p->E()) && floor($n)==floor($p->N());
 printf("%s %s,%s %s/%s %.4f m\n",$ok?'PASS':'FAIL',$lat,$lon,$zone,$p->Z(),$err);
 $total++;if(!$ok)$fail++;
}
printf("PHP %s: %d/%d passed\n",PHP_VERSION,$total-$fail,$total);
exit($fail?1:0);
