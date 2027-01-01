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
        <script src="js/index.js?v=<?=substr(hash_file("sha256", __DIR__ . "/js/jquery.min.js"), 0, 16)?>"></script>
    </head>

    <body>
        <div class="container-narrow">
            <div class="masthead">
                <ul class="nav nav-pills pull-right">
                <? 
                    
                    if(isset_get($_SESSION, 'logon', false)) {
                        
                 ?>
                    <li id="start"><a href="<?= ADMIN_URI ?>start"><?= START ?></a></li>
                    <li id="logout"><a data-toggle="modal" data-backdrop="false" href="#confirm"><?= LOGOUT ?></a></li>
                <? 
                        insert_dialog_confirm("confirm", CONFIRM, DO_YOU_WANT_TO_LOGOUT, ADMIN_URI."logout");
                    
                    } else {
                        
                 ?>  
                    
                    <li id="logout"><a href="<?= ADMIN_URI."user/new" ?>"><?=DONT_HAVE_AN_ACCOUNT?> <?=SIGN_UP_HERE?></a></li>
                    <li id="logout"><a href="<?= ADMIN_URI ?>"><?= LOGIN ?></a></li>
                    
                <?php 
                    
                    }
                        
                 ?>                               
                </ul>
            </div>
            <?
                require('gui/about.gui.php');
                if(is_file(realpath('footer.php'))) {
                    require('footer.php');
                }
            ?>
        </div>
    <script>
        $(document.documentElement).find('[rel="tooltip"]').tooltip();
    </script>
    </body>
</html>