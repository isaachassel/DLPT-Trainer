<?php
// Standalone contract tests; WordPress/database hooks are stubbed, not a WP integration test.
define('ABSPATH', __DIR__);
$hooks = array(); $routes = array();
function add_action($name, $callback) { global $hooks; $hooks[$name] = $callback; }
function register_activation_hook($file, $callback) {}
function register_rest_route($namespace, $route, $args) { global $routes; $routes[$namespace.$route] = $args; }
function wp_json_encode($value, $flags = 0) { return json_encode($value, $flags); }
function current_user_can($capability) { return false; }
function wp_die($message, $title = '', $args = array()) { throw new RuntimeException($message); }
class WP_Error { public $status; function __construct($code,$message,$data) { $this->status=$data['status']; } }
class WP_REST_Response { public $data; function __construct($data,$status) { $this->data=$data; } function header($key,$value) {} }
class FakeRequest {
    public $data;
    function __construct($data) { $this->data=$data; }
    function get_body() { return json_encode($this->data); }
    function get_json_params() { return $this->data; }
}
class FakeDatabase {
    public $prefix='wp_', $rows=array(), $recent=0, $available=true, $insert_ok=true;
    function prepare($sql,...$args) { return array($sql,$args); }
    function get_var($query) {
        list($sql,$args)=$query;
        if (strpos($sql,'GET_LOCK') !== false) { return $this->available ? 1 : 0; }
        if (strpos($sql,'RELEASE_LOCK') !== false) { return 1; }
        if (strpos($sql,'SELECT body_hash') === 0) { return isset($this->rows[$args[0]]) ? $this->rows[$args[0]]['body_hash'] : null; }
        if (strpos($sql,'SELECT COUNT(*)') === 0) { return $this->recent; }
        throw new RuntimeException('Unexpected database query');
    }
    function insert($table,$data) { if (!$this->insert_ok) { return false; } $this->rows[$data['id']]=$data; $this->recent++; return 1; }
}
require $argv[1];
$checks=0;
function verify($condition,$message) { global $checks; if (!$condition) { throw new RuntimeException($message); } $checks++; }
$catalog=dlpt_tf_catalog();
$item=$catalog['items']['zh-r-schools'];
$data=array('item_id'=>'zh-r-schools','content_version'=>$item['content_version'],
    'content_sha256'=>$item['content_sha256'],'language'=>$item['language'],'skill'=>$item['skill'],
    'submission_id'=>'11111111-1111-4111-8111-111111111111','target'=>'passage',
    'category'=>'General feedback','recommendation'=>'Needs correction','comment'=>'请核对这个问题。','reviewer'=>'AB');
verify(dlpt_tf_validate($data,$catalog)!==false,'valid multilingual comment');
foreach (array('target'=>'unrelated-q','content_version'=>99,'content_sha256'=>str_repeat('0',64),
    'language'=>'en','skill'=>'listening','comment'=>'  ','category'=>'approve','recommendation'=>'approved',
    'submission_id'=>'bad','item_id'=>'../../.env','reviewer'=>str_repeat('x',81)) as $field=>$bad) {
    $invalid=$data; $invalid[$field]=$bad;
    verify(dlpt_tf_validate($invalid,$catalog)===false,'reject '.$field);
}
$invalid=$data; $invalid['comment']=str_repeat('字',3001);
verify(dlpt_tf_validate($invalid,$catalog)===false,'Unicode character limit');
$invalid=$data; $invalid['status']='resolved';
verify(dlpt_tf_validate($invalid,$catalog)===false,'no public status assignment');
$invalid=$data; $invalid['comment']="hello\0world";
verify(dlpt_tf_validate($invalid,$catalog)===false,'control character rejection');
$question=$data; $question['target']=array_keys($item['questions'])[1];
verify(dlpt_tf_validate($question,$catalog)!==false,'specific question');
$hooks['rest_api_init']();
verify(count($routes)===1 && $routes['dlpt-review/v1/feedback']['methods']==='POST','no public read or update endpoint');
foreach (array('admin_post_dlpt_tf_update','admin_post_dlpt_tf_export') as $hook) {
    $denied=false;
    try { $hooks[$hook](); } catch (RuntimeException $e) { $denied=strpos($e->getMessage(),'Administrator')!==false; }
    verify($denied,'anonymous admin operation denied');
}
$denied=false;
try { dlpt_tf_admin(); } catch (RuntimeException $e) { $denied=true; }
verify($denied,'anonymous inbox denied');
$wpdb=new FakeDatabase();
$first=dlpt_tf_submit(new FakeRequest($data));
verify($first instanceof WP_REST_Response && $first->data['saved']===true,'confirmed durable insert');
verify(count($wpdb->rows)===1 && current($wpdb->rows)['status']==='open','all feedback starts open');
$second=dlpt_tf_submit(new FakeRequest($data));
verify($second instanceof WP_REST_Response && count($wpdb->rows)===1,'idempotent retry');
$conflict=$data; $conflict['comment']='Different comment';
verify(dlpt_tf_submit(new FakeRequest($conflict))->status===409,'UUID conflict cannot overwrite feedback');
$wpdb->recent=180;
$other=$data; $other['submission_id']='22222222-2222-4222-8222-222222222222';
verify(dlpt_tf_submit(new FakeRequest($other))->status===429,'global rate cap');
verify(dlpt_tf_submit(new FakeRequest($data)) instanceof WP_REST_Response,'known retry still succeeds at cap');
$wpdb->recent=1; $wpdb->insert_ok=false;
verify(dlpt_tf_submit(new FakeRequest($other))->status===503,'insert failure not acknowledged');
$wpdb->available=false;
verify(dlpt_tf_submit(new FakeRequest($other))->status===503,'lock failure not acknowledged');
echo "$checks WordPress feedback contract checks passed.\n";
