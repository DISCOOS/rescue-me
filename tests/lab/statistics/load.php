<?php
// Disposable statistics lab only. Never accept connection details from arguments.
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$dir = getcwd();
if (!preg_match('~^/workspace/statlab[.][a-zA-Z0-9]+$~D',$dir)) exit(2);
$db = new mysqli('localhost','root','','',0,"$dir/84.sock");
function query($sql) { global $db; return $db->query($sql); }
function scalar($sql) { return query($sql)->fetch_row()[0]; }
function check($ok,$msg) { if (!$ok) throw new Exception($msg); }
check(scalar('SELECT @@datadir')==="$dir/data84/",'Unexpected data directory');
[, $schema, $mode] = $argv;
check(preg_match('/^load_[a-z0-9]+$/D',$schema),'Invalid lab name');
if ($mode==='seed') query("CREATE DATABASE $schema");
$db->select_db($schema);
query("SET SESSION innodb_lock_wait_timeout=3");
if ($mode==='seed') {
    foreach (['operations','missing','positions'] as $table)
        query("CREATE TABLE $table LIKE synthetic.$table");
    query("SET sql_mode=''");
    query("SET cte_max_recursion_depth=20000");
    query("INSERT INTO operations(op_id,user_id,op_type)
        WITH RECURSIVE n AS (SELECT 1 i UNION ALL SELECT i+1 FROM n WHERE i<100)
        SELECT i,i,'trace' FROM n");
    query("INSERT INTO missing(missing_id,op_id,missing_reported,missing_answered)
        WITH RECURSIVE n AS (SELECT 1 i UNION ALL SELECT i+1 FROM n WHERE i<12000)
        SELECT i,1+MOD(i,100),DATE_SUB('2026-01-31', INTERVAL MOD(FLOOR((i-1)/100),30) DAY),NOW() FROM n");
    query("INSERT INTO positions(missing_id,lat,lon,acc,alt,user_agent)
        SELECT missing_id,60,5,7,4,'fixture' FROM missing CROSS JOIN
        (SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3) copies WHERE missing_id>4000");
    foreach (preg_split('/(?=^CREATE )/m',file_get_contents(__DIR__.'/daily.sql'),-1,PREG_SPLIT_NO_EMPTY) as $ddl)
        query($ddl);
    query('INSERT INTO pending_day(d) SELECT DISTINCT DATE(missing_reported) FROM missing');
    exit;
}
function refresh() {
    $day=scalar('SELECT MIN(d) FROM pending_day');
    if (!$day) return false;
    query("CALL refresh_day('$day')");
    return true;
}
if ($mode==='drain') {
    while(refresh()) {}
    exit;
}
if ($mode==='recovery') {
    require __DIR__.'/recovery.php';
    $mode='verify';
}
if ($mode==="monitor") {
    for ($i=0;$i<500;$i++) {
        echo scalar("SELECT COUNT(*) FROM pending_day")," ",(int)refresh(),"\n";
        usleep(20000);
    }
    exit;
}
if ($mode==="audit") {
    check(!scalar("SELECT COUNT(*) FROM pending_day"),"Worker left a backlog");
    $mode="verify";
    $audit=true;
}
if ($mode==='verify') {
    if (empty($audit)) while(refresh()) {}
    check(scalar('SELECT COUNT(*) FROM positions')==24400,'Position count');
    $expected=query('SELECT DATE(m.missing_reported),o.user_id,COUNT(DISTINCT m.missing_id),
        COUNT(DISTINCT p.missing_id) FROM missing m JOIN operations o USING(op_id)
        LEFT JOIN positions p USING(missing_id) GROUP BY 1,2 ORDER BY 1,2')->fetch_all();
    $actual=query("SELECT d,operator_id,total,located FROM daily WHERE kind='trace' ORDER BY 1,2")->fetch_all();
    check($actual===$expected && count($actual)===3000,'Aggregate mismatch');
    check(!scalar('SELECT COUNT(*) FROM daily WHERE no_response<>0 OR no_location+located<>total'),'Category mismatch');
    echo "PASS 24400 positions, 3000 operator-day groups, empty queue\n";
    exit;
}
$start=(float)$argv[3];
while(microtime(true)<$start) usleep(500);
if ($mode==='worker') {
    $runs=0;
    for ($i=0;$i<150;$i++) {
        if(refresh()) $runs++;
        usleep(2000);
    }
    echo "Refreshes $runs\n";
    exit;
}
$stmt=$db->prepare("INSERT INTO positions(missing_id,lat,lon,acc,alt,user_agent) VALUES (?,60,5,7,4,'fixture')");
for ($i=1;$i<=100;$i++) {
    $id=($i-1)*4+1+(int)$mode;
    $t=hrtime(true);
    $stmt->execute([$id]);
    echo (hrtime(true)-$t)/1e6,"\n";
    usleep(isset($argv[4]) ? 50000 : 3000);
}
