<?php
    
    require('config.php');

    use RescueMe\User;

    require('router.php');

    // Was ajax request?
    if(is_ajax_request()) {
        die();
    }

    $user = User::current();
    if($user instanceof User) {
        $id = $user->id;
    }

    $num_pending = User::count(array(User::PENDING));
    if ($num_pending === 0) {
        $num_pending = '';
    }
?>

<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        <title><?= $_ROUTER['name']." (".TITLE.")" ?></title>
        
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="apple-mobile-web-app-title" content="<?=TITLE?>" >
        
        <link rel="shortcut icon" href="<?=APP_URI?>img/favicon.ico" >
        <link rel="apple-touch-icon" href="<?=APP_URI?>img/rescueme-non-trans.png" >
        <link href="<?=APP_URI?>css/admin.css?v=<?=substr(hash_file("sha256", __DIR__ . "/css/admin.css"), 0, 16)?>" rel="stylesheet">
        <script src="<?=APP_URI?>js/admin.js?v=<?=substr(hash_file("sha256", __DIR__ . "/js/admin.js"), 0, 16)?>-<?=substr(hash_file("sha256", __DIR__ . "/../js/jquery.min.js"), 0, 16)?>-<?=substr(hash_file("sha256", __DIR__ . "/../js/jquery.validate.min.js"), 0, 16)?>-<?=substr(hash_file("sha256", __DIR__ . "/../js/bootstrap.min.js"), 0, 16)?>"></script>
        <script>
            var rescueMapsReady = $.Deferred();
            function rescueMapsLoaded() { rescueMapsReady.resolve(); }
        </script>
        <script async src="https://maps.googleapis.com/maps/api/js?key=<?=rawurlencode(GOOGLE_API_KEY)?>&amp;loading=async&amp;libraries=marker&amp;callback=rescueMapsLoaded"
                onerror="rescueMapsReady.reject()"></script>
    </head>

    <body>
        
        <div class="container-narrow">
            
            <div class="masthead">
                <a class="lead no-wrap" href="<?=APP_URI?>"><b><?= TITLE ?></b></a>                    
                <ul class="nav nav-pills pull-right" style="display: <?= isset($_SESSION['logon']) ? 'block' : 'none' ?>;">
            <?php 
                
                if(($logon = isset($_SESSION['logon']) && $_SESSION['logon']) === true) {

             ?>
                    <li class="dropdown visible-phone">
                        <a id="drop1" class="dropdown-toggle" data-toggle="dropdown"><?= TRACE ?><b class="caret"></b></a>
                        <ul class="dropdown-menu" role="menu" aria-labelledby="drop1">
                            <? if($user->allow('read', 'operations') || $user->allow('read', 'operations.all')) { ?>
                            <li id="new-missing"><a role="menuitem" href="<?= ADMIN_URI ?>missing/new"><b class="icon icon-plus-sign"></b><?= NEW_TRACE ?></a></li>
                            <? } if ($user->allow('write', 'operations') || $user->allow('write', 'operations.all')) { ?>
                             <li class="divider"></li>
                            <li id="missing"><a role="menuitem" href="<?= ADMIN_URI ?>missing/list"><b class="icon icon-th-list"></b><?= TRACES ?></a></li>
                            <? } ?>
                        </ul>
                        <? if($user->allow('read', 'operations') || $user->allow('read', 'operations.all')) { ?>
                    <li class="hidden-phone">
                        <a role="menuitem" href="<?= ADMIN_URI ?>missing/new"><?= NEW_TRACE ?></a>
                    </li>
                        <? } if ($user->allow('write', 'operations') || $user->allow('write', 'operations.all')) { ?>
                    <li class="hidden-phone">
                        <a role="menuitem" href="<?= ADMIN_URI ?>missing/list"><?= TRACES ?></a>
                    </li>
                        <? } ?>
                    <li class="dropdown">
                        <a id="drop3" class="dropdown-toggle no-wrap" data-toggle="dropdown">
                            <span class="visible-desktop"><?= $user->name ?><b class="caret"></b></span>
                            <span class="visible-phone"><?= SYSTEM ?><b class="caret"></b></span>
                        </a>
                        <ul class="dropdown-menu" role="menu" aria-labelledby="drop3">
                            <? if ($user->allow('write', 'user', $id) || $user->allow('write', 'user.all')) { ?>
                            <li id="user"><a role="menuitem" href="<?= ADMIN_URI ?>user/<?=$user->id?>"><b class="icon icon-user"></b><?=ACCOUNT?></a></li>
                            <li id="passwd"><a role="menuitem" href="<?= ADMIN_URI ?>password/change/<?=$user->id?>"><b class="icon icon-lock"></b><?=CHANGE_PASSWORD?></a></li>
                            <? } if ($user->allow('write', 'setup', $id) || $user->allow('write', 'setup.all')) { ?>
                            <li id="user_settings"><a href="<?= ADMIN_URI ?>setup"><b class="icon icon-wrench"></b><?= SETUP ?></a></li>
                            <? } ?>
                            <li class="divider"></li>
                            <? if ($user->allow('write', 'user.all')) {
                                insert_item(NEW_USER, ADMIN_URI."user/new", "icon-plus-sign"); ?>
                            <li class="divider"></li>
                            <? } if ($user->allow('read', 'user.all')) { ?>
                            <li id="users"><a role="menuitem" href="<?= ADMIN_URI ?>user/list"><b class="icon icon-th-list"></b><?=USERS?> <span class="badge badge-important"><?= $num_pending ?></span></a></li>
                            <? } if ($user->allow('read', 'roles')) { ?>
                            <li id="roles"><a role="menuitem" href="<?= ADMIN_URI ?>role/list"><b class="icon icon-th-list"></b><?=ROLES?></a></li>
                            <? } if ($user->allow('read', 'logs')) { ?>
                            <li id="settings"><a href="<?= ADMIN_URI ?>logs"><b class="icon icon-list"></b><?= LOGS ?></a></li>
                            <? } if ($user->allow('write', 'setup.all')) { ?>
                            <li id="insight"><a href="<?= ADMIN_URI ?>insight"><b class="icon icon-eye-open"></b><?= INSIGHT ?></a></li>
                            <li class="divider"></li>
                            <li id="system_settings"><a href="<?= ADMIN_URI ?>setup/0"><b class="icon icon-wrench"></b><?= SYSTEM_SETUP ?></a></li>
                            <li class="divider"></li>
                            <? } ?>
                            <li id="logout"><a data-toggle="modal" data-target="#confirm"
                                data-content="<?=DO_YOU_WANT_TO_LOGOUT?>"
                                data-href="<?=ADMIN_URI.'logout'?>"
                            ><b class="icon icon-eject"></b><?= LOGOUT ?></a></li>
                        </ul>
                    </li>
                    
            <?php  } else { ?>  
                    
                    <li id="logout"><a href="<?=ADMIN_URI?>logon"><?= LOGIN ?></a></li>
                    
            <?php } ?>         
                    
                </ul>
            </div>
            
            <div>
            
            <?php

                // Insert confirm dialog
                insert_dialog_confirm("confirm");


                require('gui/' . str_replace("/",".",$_ROUTER['view']) . '.gui.php');

                //echo date('Y-m-d H:i:s').' '.date_default_timezone_get();

            ?>
                
            </div>                
        </div>
        
    </body>
</html>
