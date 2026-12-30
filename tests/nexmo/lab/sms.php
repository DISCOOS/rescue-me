<?php
namespace Psr\Log;
class LogLevel { const INFO='info', ERROR='error'; }
namespace RescueMe\Log;
class Logs { const SMS='sms'; static function write() {} }
namespace RescueMe;
class Locale { static function getDialCode($country) { return '47'; } }
class Properties {
    const SMS_SENDER_ID='sender', SMS_REQUIRE='require', SMS_REQUIRE_UNICODE='unicode';
    static function get($key,$id) { return 'unicode'; }
}
namespace RescueMe\SMS;
function prepare_values($keys,$values) { return array_combine($keys,$values); }
function curl_init($url) { $GLOBALS['url']=$url; $GLOBALS['calls']++; return true; }
function curl_setopt_array($c,$options) { $GLOBALS['opts']=$options; return true; }
function curl_exec($c) { return $GLOBALS['body']; }
function curl_getinfo($c,$field) { return $GLOBALS['http']; }
function curl_close($c) {}
function check($value) { if (!$value) throw new \Exception('Failed at '.__LINE__); }
spl_autoload_register(function($c) {
    require __DIR__.'/../src/classes/'.str_replace('\\','/',$c).'.php';
});
foreach (array('KEY','SECRET','CALLBACK') as $label) define($label,$label);
$calls=0;
$http=200;
$provider=new Nexmo(1,'fake-key','fake-secret');
$body='{"value":0}';
check($provider->validate());
check($url==='https://rest.nexmo.com/account/get-balance' && !isset($opts[CURLOPT_POSTFIELDS]));
check($opts[CURLOPT_USERPWD]==='fake-key:fake-secret' && $opts[CURLOPT_HTTPAUTH]===CURLAUTH_BASIC);
$body='{"error":"invalid"}';
check(!$provider->validate());
$send=function() use($provider) { return $provider->send('Demo','NO','00000000','Ø + & ?'); };
$ok='{"message-count":"1","messages":[{"status":"0","message-id":"ref"}]}';
$body=$ok;
check($send()==='ref');
check($url==='https://rest.nexmo.com/sms/json' && $opts[CURLOPT_POST]);
check($opts[CURLOPT_SSL_VERIFYPEER] && $opts[CURLOPT_SSL_VERIFYHOST]===2 && !$opts[CURLOPT_FOLLOWLOCATION]);
check($opts[CURLOPT_HTTPAUTH]===CURLAUTH_BASIC && $opts[CURLOPT_USERPWD]==='fake-key:fake-secret');
check($opts[CURLOPT_TIMEOUT]===15 && $opts[CURLOPT_CONNECTTIMEOUT]===5);
parse_str($opts[CURLOPT_POSTFIELDS],$fields);
check($fields===array('from'=>'Demo','to'=>'4700000000','text'=>'Ø + & ?','status-report-req'=>'true','type'=>'unicode'));
foreach (array(array(401,$ok),array(500,$ok),array(302,$ok),array(200,false),array(200,'bad'),array(200,'{}'),
    array(200,str_replace("ref","bad id",$ok)),
    array(200,'{"message-count":"1","messages":[{"status":"0"}]}'),
    array(200,'{"message-count":"1","messages":[{"status":"3","error-text":"fake-secret"}]}'),
    array(200,'{"message-count":"2","messages":[{"status":"0","message-id":"ref"},{"status":"1"}]}')) as $case) { list($http,$body)=$case;
    $before=$calls;
    check($send()===false && $calls===$before+1 && $provider->errno()===Provider::FATAL);
    check(strpos($provider->error(),'fake-secret')===false);
}
echo "OK: $calls simulated calls, no network\n";
