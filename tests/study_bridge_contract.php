<?php
// Run with php -n tests/study_bridge_contract.php. No WordPress site or mail is touched.
define('ABSPATH', __DIR__ . '/');
define('HOUR_IN_SECONDS', 3600);
$options = array('ales_bridge_secret' => str_repeat('a', 64));
$actions = array(); $routes = array(); $transients = array(); $mails = array(); $ssl = true;
function register_activation_hook($file, $callback) {}
function add_action($name, $callback) { $GLOBALS['actions'][$name] = $callback; }
function register_rest_route($namespace, $route, $args) { $GLOBALS['routes'][$route] = $args; }
function get_option($key, $default='') { return $GLOBALS['options'][$key] ?? $default; }
function add_option($key, $value, $deprecated='', $autoload=false) {
    if (array_key_exists($key, $GLOBALS['options'])) { return false; }
    $GLOBALS['options'][$key] = $value; return true;
}
function is_ssl() { return $GLOBALS['ssl']; }
function wp_next_scheduled($hook) { return true; }
function wp_schedule_single_event($when, $hook) {}
function get_transient($key) { return $GLOBALS['transients'][$key] ?? false; }
function set_transient($key, $value, $expiry) { $GLOBALS['transients'][$key] = $value; }
function is_email($value) { return filter_var($value, FILTER_VALIDATE_EMAIL); }
function wp_mail($to, $subject, $body) { $GLOBALS['mails'][] = array($to, $subject, $body); return true; }
class WP_Error { function __construct(public $code, public $message, public $data) {} }
class WP_REST_Response { function __construct(public $data) {} function header($name, $value) {} }
class Request {
    public $headers;
    function __construct(public $route, public $body, $stamp=null) {
        $stamp = (string)($stamp ?? time()); $nonce = bin2hex(random_bytes(16));
        $this->headers = array('x-ales-time'=>$stamp,'x-ales-nonce'=>$nonce,
            'x-ales-signature'=>hash_hmac('sha256', $stamp."\n".$nonce."\n".basename($route)."\n".hash('sha256',$body), str_repeat('a',64)));
    }
    function get_header($name) { return $this->headers[$name] ?? ''; }
    function get_route() { return '/ales-study/v1'.$this->route; }
    function get_body() { return $this->body; }
    function get_json_params() { return json_decode($this->body, true); }
}
require __DIR__ . '/../wordpress/ales-study-bridge/ales-study-bridge.php';
$actions['rest_api_init']();
$checks = 0;
function check($value, $label) {
    if (!$value) { throw new Exception('Failed: '.$label); }
    $GLOBALS['checks']++;
}
foreach ($routes as $route) {
    check($route['methods'] === 'POST' && $route['permission_callback'] === 'ales_bridge_permission', 'authenticated POST only');
}
$r = new Request('/state', '{}');
check(ales_bridge_permission($r) === true, 'valid signature');
check(ales_bridge_permission($r) instanceof WP_Error, 'replay blocked');
$r = new Request('/state', '{}'); $r->body = '{"changed":true}';
check(ales_bridge_permission($r) instanceof WP_Error, 'tampered body blocked');
$r = new Request('/state', '{}'); $r->route = '/save';
check(ales_bridge_permission($r) instanceof WP_Error, 'signature bound to route');
check(ales_bridge_permission(new Request('/state', '{}', time()-121)) instanceof WP_Error, 'expired request');
$ssl = false;
check(ales_bridge_permission(new Request('/state', '{}')) instanceof WP_Error, 'TLS required');
$ssl = true;
check(($routes['/save']['callback'])(new Request('/save', '{"revision":0,"state":"bm90IGEgc25hcHNob3Q="}')) instanceof WP_Error, 'invalid database blocked');
check(($routes['/mail']['callback'])(new Request('/mail', json_encode(array('email'=>"x@example.com\r\nBcc: y@example.com",'code'=>str_repeat('x',43),'purpose'=>'reset')))) instanceof WP_Error, 'mail header injection blocked');
check(($routes['/mail']['callback'])(new Request('/mail', json_encode(array('email'=>'x@example.com','code'=>str_repeat('x',43),'purpose'=>'arbitrary')))) instanceof WP_Error, 'fixed purpose only');
$r = new Request('/mail', json_encode(array('email'=>'x@example.com','code'=>str_repeat('x',43),'purpose'=>'reset','body'=>'DO NOT SEND','url'=>'https://bad.example')));
for ($i=0; $i<6; $i++) { check(($routes['/mail']['callback'])($r) instanceof WP_REST_Response, 'mail accepted'); }
check(($routes['/mail']['callback'])($r) instanceof WP_Error, 'mail rate limit');
check(count($mails)===6 && !str_contains($mails[0][2], 'DO NOT SEND') && !str_contains($mails[0][2], 'bad.example'), 'no arbitrary mail content');
echo "$checks bridge contract checks passed\n";
