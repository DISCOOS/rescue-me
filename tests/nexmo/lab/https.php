<?php
namespace Psr\Log;
class LogLevel { const INFO='info', ERROR='error'; }
namespace RescueMe\Log;
class Logs { const SMS='sms', TRACE='trace'; static function write() {} }
namespace RescueMe;
const DEFAULT_LOCALE='en_US', LOCATE_URL='https://example.invalid/l/#missing_id', DOMAIN_SMS='sms';
class Locale { static function getDialCode($country) { return '47'; } }
class Properties {
    const SMS_SENDER_ID='sender', SMS_REQUIRE='require', SMS_REQUIRE_UNICODE='unicode';
    static function get($key,$id) { return $key==='sender' ? 'Demo' : 'unicode'; }
    static function getAll($id) { return array(); }
}
class User { static function currentId(){return 1;} }
class Module {
    public $impl='Nexmo';
    static function get($type,$id){return new self;}
    function newInstance(){return new SMS\Nexmo(1,'fake-key','fake-secret');}
}
class DB {
    static $writes=array();
    static function escape($v){return $v;}
    static function query($q){self::$writes[]=$q; return true;}
}
function format_pos(){return '';}
function encrypt_id($id){return 'demo';}
function T_locale(){return 'Operator alert';}
namespace RescueMe\SMS;
if (PHP_SAPI !== "cli" || !getenv("MOCK_PORT") || !getenv("MOCK_CA")) exit(2);
function prepare_values($keys,$values) { return array_combine($keys,$values); }
function curl_init($url) {
    if (!in_array($url,array('https://rest.nexmo.com/account/get-balance','https://rest.nexmo.com/sms/json'),true)) throw new \Exception('URL');
    $c=\curl_init('https://127.0.0.1:'.(int)getenv('MOCK_PORT').parse_url($url,PHP_URL_PATH));
    if (!\curl_setopt_array($c,array(
        CURLOPT_PROXY=>'',
        CURLOPT_CAINFO=>getenv('MOCK_CA'),
        CURLOPT_CAPATH=>dirname(getenv('MOCK_CA')).'/empty'
    ))) throw new \Exception('mock setup');
    return $c;
}
function check($v){if (!$v) throw new \Exception('Failed at '.__LINE__);}
spl_autoload_register(function($c) {
    require __DIR__.'/../src/classes/'.str_replace('\\','/',$c).'.php';
});
foreach (array('KEY','SECRET','CALLBACK') as $label) define($label,$label);
class DemoCase extends \RescueMe\Missing { function load($all=true){return true;} }
$module=new \RescueMe\Module; $p=$module->newInstance();
if (getenv('BAD_CA')) {
    check(!$p->validate());
    echo "OK ".getenv("MODE")." TLS rejected\n";
    exit;
}
check($p->validate());
check(!$p->validate());
$m=new DemoCase;
$m->id=1;
$m->mobile_country=$m->alert_mobile_country='NO';
$m->mobile='00000000';
$m->alert_mobile='00000001';
$m->sms_text='Ø + & ? %LINK%';
check($m->sendSMS()===true);
check(count(\RescueMe\DB::$writes)===1 && strpos(\RescueMe\DB::$writes[0],"'ref-1'")!==false);
check($m->sendSMS()===false);
check(count(\RescueMe\DB::$writes)===1);
echo "OK Missing::sendSMS, reference, rejection, operator alert\n";

$start=microtime(true);
check($p->send('Demo','NO','00000000','timeout')===false);
$elapsed=microtime(true)-$start;
check($elapsed>=14 && $elapsed<18);
echo "OK timeout ".round($elapsed,2)."s, no retry\n";
