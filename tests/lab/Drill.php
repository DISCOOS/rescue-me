<?php
namespace RescueMe\SMS;
class Drill extends AbstractProvider implements Callback {
 public function __construct($id=0){}
 public function getDialCodePattern(){return '47';}
 public function accept($code){return $code;}
 protected function validateAccount($config){return true;}
 protected function _send($from,$to,$message,$account){throw new \Exception('blocked');}
 public function send($from,$country,$to,$message){
   file_put_contents(APP_PATH.'outbox',json_encode(array($to,$message))."\n",FILE_APPEND|LOCK_EX);
   return 'mock-'.$to;
 }
 public function handle($p){
   if($p['status']==='delivered') $this->delivered($p['messageId'],$p['msisdn'],$p['status'],new \DateTime());
 }
}
