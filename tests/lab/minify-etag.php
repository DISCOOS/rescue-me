<?php
require __DIR__ . '/../../src/min/lib/HTTP/ConditionalGet.php';
$options = array('lastModifiedTime' => 1798722827, 'isPublic' => true, 'encoding' => 'gzip');
$first = new HTTP_ConditionalGet($options);
$headers = $first->getHeaders();
foreach (array($headers['ETag'] => true, '"old"' => false, '"old", ' . $headers['ETag'] => true) as $tag => $expected) {
    $_SERVER['HTTP_IF_NONE_MATCH'] = $tag;
    $response = new HTTP_ConditionalGet($options);
    if ($response->cacheIsValid !== $expected) {
        throw new Exception('Incorrect cache validation for ' . $tag);
    }
}
echo "ETag validation passed\n";
