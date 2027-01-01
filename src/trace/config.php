<?php

    require('../config.php');
    require('../min/lib/JSMin.php');


    function reject_closed_trace($missing) {
        if ($missing !== false && $missing->op_closed !== null) {
            set_system_locale(DOMAIN_TRACE, $missing->locale);
            header('HTTP/1.1 410 Gone');
            header('Cache-Control: no-store, no-transform');
            header('Content-Type: text/plain; charset=UTF-8');
            exit(sprintf(TRACE_S_IS_CLOSED, $missing->id));
        }
    }
