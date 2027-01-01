<?
    // Import class loaders
    require('vendor/autoload.php');
    
    // Load common resources
    require('inc/common.inc.php');
    
?>

<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        <title>RescueMe</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link href="css/index.css" rel="stylesheet">
        <script src="js/index.js?v=<?=substr(hash_file("sha256", __DIR__ . "/js/jquery.min.js"), 0, 16)?>-<?=substr(hash_file("sha256", __DIR__ . "/js/public.js"), 0, 16)?>"></script>
    </head>
    <body>
        <div class="container-narrow">
        <div class="masthead">
            <span class="lead muted"><b>RescueMe</b></span>
            <h3>Configuration Wizard</h3>
            <?insert_alert("Kommer snart");?>
        </div>
    </body>
</html>
