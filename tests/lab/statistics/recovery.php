<?php
// Only included after load.php validates the synthetic schema and local socket.
function reportPosition($id) {
    query("INSERT INTO positions(missing_id,lat,lon,acc,alt,user_agent)
           VALUES ($id,60,5,7,4,'fixture')");
}
function queueDepth() {
    return (int)scalar('SELECT COUNT(*) FROM pending_day');
}
function waitForCondition($test, $reason) {
    $deadline = microtime(true)+5;
    while (!$test()) {
        check(microtime(true)<$deadline, $reason);
        usleep(5000);
    }
}
function startRefresh($worker) {
    global $schema;
    $date=scalar('SELECT DATE(missing_reported) FROM missing WHERE missing_id=1');
    check($date!==null, 'Expected pending work');
    $worker->query("CALL refresh_day('$date')", MYSQLI_ASYNC);
    $id=$worker->thread_id;
    waitForCondition(fn()=>scalar("SELECT IS_USED_LOCK('$schema')")==$id,
        'Worker did not reach the transactional checkpoint');
}
function snapshotDaily() {
    return query('SELECT * FROM daily ORDER BY kind,operator_id,d')->fetch_all();
}
check(queueDepth()===0 && scalar('SELECT COUNT(*) FROM positions')==24000,'Invalid fixture');
$before=snapshotDaily();
// Block once in the actual procedure after the queue claim and daily delete.
query("CREATE TRIGGER checkpoint_daily BEFORE INSERT ON daily FOR EACH ROW
    BEGIN
        IF @pause_once=1 THEN
            SET @pause_once=0;
            SET @held=GET_LOCK('$schema',0);
            SET @gate=GET_LOCK('{$schema}_gate',15);
        END IF;
    END");
check(scalar("SELECT GET_LOCK('{$schema}_gate',0)")==1,'Cannot hold gate');
$connect=fn()=>new mysqli('localhost','root','',$schema,0,"$dir/84.sock");
reportPosition(1);
$worker=$connect();
$worker->query('SET @pause_once=1');
startRefresh($worker);
reportPosition(2);
check(snapshotDaily()===$before,'Partial data visible during rebuild');
// Disconnect only the dedicated lab worker. The writer stays connected.
query('KILL CONNECTION '.(int)$worker->thread_id);
waitForCondition(fn()=>scalar("SELECT IS_USED_LOCK('$schema')")===null,'Worker still connected');
check(queueDepth()===2 && snapshotDaily()===$before,'Lost event or invalid rollback');
for ($i=4;$i<=201;$i++) reportPosition($i);
check(queueDepth()===200 && scalar('SELECT COUNT(*) FROM positions')==24200,'Outage writes');
check(snapshotDaily()===$before,'Unexpected cache update during outage');
echo "PASS transaction interrupted, previous snapshot intact, 200 events pending\n";
$replacement=$connect();
$replacement->query('SET @pause_once=1');
startRefresh($replacement);
reportPosition(3);
for ($i=202;$i<=400;$i++) reportPosition($i);
check(queueDepth()===400 && snapshotDaily()===$before,'Catch-up writes');
check(scalar("SELECT RELEASE_LOCK('{$schema}_gate')")==1,'Cannot resume');
$replacement->reap_async_query();
check(queueDepth()===301 && scalar("SELECT COUNT(*) FROM pending_day WHERE d='2026-01-31'")==1,'Same-day arrival lost during replay');
check(scalar('SELECT COUNT(DISTINCT missing_id) FROM positions WHERE missing_id BETWEEN 1 AND 400')==400,'Missing reports');
while (refresh()) {}
check(queueDepth()===0,'Backlog remaining');
$after=snapshotDaily();
check(!refresh() && $after===snapshotDaily(),'Non-idempotent restart');
echo "PASS second 200 events during replay, late arrival retained, empty queue on restart\n";
