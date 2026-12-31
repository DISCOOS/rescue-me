<?php
function shared($type,$days,$operator) {
    global $db;
    $stmt=$db->prepare('SELECT d,operator_id,no_response,no_location,located,total
        FROM daily WHERE kind=? AND d>CURRENT_DATE-INTERVAL ? DAY AND d<=CURRENT_DATE
        AND (?=0 OR operator_id=?) ORDER BY d,operator_id');
    $stmt->bind_param('siii',$type,$days,$operator,$operator);
    $stmt->execute();
    $metrics=['no_response','no_location','located','total'];
    $totals=$cum=array_fill_keys($metrics,0);
    $dates=$series=$ranks=$coverage=[];
    foreach ($stmt->get_result() as $row) {
        foreach ($metrics as $key) {
            $value=$row[$key];
            $totals[$key]+=$value;
            $dates[$row['d']][$key]=($dates[$row['d']][$key]??0)+$value;
            if ($value) {
                $coverage[$key][$row['d']]=true;
                $id=$row['operator_id'];
                $ranks[$key][$id]=($ranks[$key][$id]??0)+$value;
            }
        }
    }
    foreach ($metrics as $key) {
        // Preserve the legacy calendar LEFT JOIN group on days without observations.
        if (count($coverage[$key]??[])<$days) $ranks[$key]['']=0;
        ksort($ranks[$key]);
        $rankRows[$key]=[];
        foreach ($ranks[$key] as $id=>$sum)
            $rankRows[$key][]=['user_id'=>$id===''?null:(string)$id,'sum'=>(string)$sum];
        $totals[$key]=(string)$totals[$key];
    }
    $today=new DateTimeImmutable('today');
    for ($i=1;$i<=$days;$i++) {
        $date=$today->modify('-'.($days-$i).' days')->format('Y-m-d');
        foreach ($metrics as $key) {
            $daily=$dates[$date][$key]??0;
            $cum[$key]+=$daily;
            $series[$key][]=['date'=>$date,'row'=>(string)$i,'step'=>(string)$i,
                'daily'=>(string)$daily,'rng'=>(string)($i===$days?$daily:$cum[$key]),'cum'=>(string)$cum[$key]];
        }
    }
    return [$totals,$series,$rankRows];
}
