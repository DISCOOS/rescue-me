<?php
    require('config.php');
    
    set_system_locale(DOMAIN_ADMIN);
    
?>

<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        <title><?= TITLE ?></title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="apple-mobile-web-app-title" content="<?=TITLE?>" >
        <link rel="shortcut icon" href="img/favicon.ico" >
        <link rel="apple-touch-icon" href="<?=APP_URI?>img/rescueme-non-trans.png" >
        <link href="css/index.css" rel="stylesheet">
        <script src="js/index.js?v=<?=substr(hash_file("sha256", __DIR__ . "/js/jquery.min.js"), 0, 16)?>-<?=substr(hash_file("sha256", __DIR__ . "/js/public.js"), 0, 16)?>"></script>
    </head>

    <body>
        <div class="container-narrow">
            <div class="masthead">
                <ul class="nav nav-pills pull-right">
                <? 
                    
                    if(isset_get($_SESSION, 'logon', false)) {
                        
                 ?>
                    <li id="start"><a href="<?= ADMIN_URI ?>start"><?= START ?></a></li>
                    <li id="logout"><a href="#confirm" aria-haspopup="dialog" aria-controls="confirm"><?= LOGOUT ?></a></li>
                <?
                    } else {
                        
                 ?>  
                    
                    <li id="logout"><a href="<?= ADMIN_URI."user/new" ?>"><?=DONT_HAVE_AN_ACCOUNT?> <?=SIGN_UP_HERE?></a></li>
                    <li id="logout"><a href="<?= ADMIN_URI ?>"><?= LOGIN ?></a></li>
                    
                <?php 
                    
                    }
                        
                 ?>                               
                </ul>
            </div>
            <? if (isset_get($_SESSION, 'logon', false)) { ?>
            <dialog hidden id="confirm" aria-labelledby="confirm-label" aria-describedby="confirm-message"
                    style="width: 560px; max-width: 90%; box-sizing: border-box; padding: 0; border: 0; border-radius: 6px">
                <div class="modal-header">
                    <button type="button" class="close" aria-label="<?= CANCEL ?>">×</button>
                    <h3 id="confirm-label"><?= CONFIRM ?></h3>
                </div>
                <div class="modal-body" id="confirm-message"><?= DO_YOU_WANT_TO_LOGOUT ?></div>
                <div class="modal-footer">
                    <a class="btn btn-primary" href="<?= ADMIN_URI ?>logout"><?= YES ?></a>
                    <button type="button" class="btn" autofocus><?= NO ?></button>
                </div>
            </dialog>
            <? } ?>
            <?
                require('gui/about.gui.php');
                if(is_file(realpath('footer.php'))) {
                    require('footer.php');
                }
            ?>
        </div>
    </body>
</html>