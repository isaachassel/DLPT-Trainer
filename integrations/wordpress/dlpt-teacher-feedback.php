<?php
/**
 * Plugin Name: DLPT Teacher Feedback
 * Description: Private editorial feedback inbox for the language-test teacher preview.
 * Version: 1.0.0
 * Author: DLPT Trainer project
 */
if (!defined('ABSPATH')) { exit; }

function dlpt_tf_table() { global $wpdb; return $wpdb->prefix . 'dlpt_teacher_feedback'; }
function dlpt_tf_catalog() {
    static $catalog;
    if ($catalog === null) { $catalog = json_decode(file_get_contents(__DIR__ . '/catalog.json'), true); }
    return is_array($catalog) ? $catalog : array('items' => array(), 'categories' => array(), 'recommendations' => array());
}
function dlpt_tf_install() {
    global $wpdb;
    require_once ABSPATH . 'wp-admin/includes/upgrade.php';
    $table = dlpt_tf_table();
    $collation = $wpdb->get_charset_collate();
    dbDelta("CREATE TABLE $table (
        id varchar(36) NOT NULL,
        item_id varchar(100) NOT NULL,
        created_at datetime NOT NULL,
        updated_at datetime NOT NULL,
        status varchar(20) NOT NULL DEFAULT 'open',
        body_hash char(64) NOT NULL,
        payload longtext NOT NULL,
        notes text NOT NULL,
        history longtext NOT NULL,
        PRIMARY KEY  (id),
        KEY item_id (item_id),
        KEY created_at (created_at),
        KEY status (status)
    ) $collation;");
}
register_activation_hook(__FILE__, 'dlpt_tf_install');

function dlpt_tf_error($status = 400) {
    return new WP_Error('feedback_not_saved', 'Feedback could not be saved. Check the form or try again later.', array('status' => $status));
}
function dlpt_tf_uuid($id) { return is_string($id) && preg_match('/^[a-f0-9]{8}-[a-f0-9]{4}-[45][a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/D', $id); }

function dlpt_tf_validate($data, $catalog) {
    if (!is_array($data)) { return false; }
    $keys = array('item_id','content_version','content_sha256','language','skill','submission_id','target','category','recommendation','comment','reviewer');
    if (count($data) !== count($keys)) { return false; }
    foreach ($keys as $key) {
        if (!array_key_exists($key, $data) || ($key !== 'content_version' && !is_string($data[$key]))) { return false; }
    }
    if (!dlpt_tf_uuid($data['submission_id']) || !isset($catalog['items'][$data['item_id']])) { return false; }
    $item = $catalog['items'][$data['item_id']];
    foreach (array('content_version','content_sha256','language','skill') as $key) {
        if ($data[$key] !== $item[$key]) { return false; }
    }
    if ($data['target'] !== 'passage' && !isset($item['questions'][$data['target']])) { return false; }
    if (!in_array($data['category'], $catalog['categories'], true) || !in_array($data['recommendation'], $catalog['recommendations'], true)) { return false; }
    $data['comment'] = trim($data['comment']); $data['reviewer'] = trim($data['reviewer']);
    if (mb_strlen($data['comment'], 'UTF-8') < 5 || mb_strlen($data['comment'], 'UTF-8') > 3000 || mb_strlen($data['reviewer'], 'UTF-8') > 80) { return false; }
    if (preg_match('/[\x00-\x08\x0B\x0C\x0E-\x1F]/', $data['comment'] . $data['reviewer'])) { return false; }
    $ordered = array();
    foreach ($keys as $key) { $ordered[$key] = $data[$key]; }
    return $ordered;
}

function dlpt_tf_submit($request) {
    if (strlen($request->get_body()) > 20000) { return dlpt_tf_error(413); }
    $data = dlpt_tf_validate($request->get_json_params(), dlpt_tf_catalog());
    if ($data === false) { return dlpt_tf_error(); }
    global $wpdb;
    $table = dlpt_tf_table();
    $id = $data['submission_id'];
    $payload = wp_json_encode($data, JSON_UNESCAPED_UNICODE);
    $hash = hash('sha256', $payload);
    // One lock serializes the bounded public inbox, including retries and rate checks.
    $lock = 'dlpt_tf_' . substr(hash('sha256', $table), 0, 32);
    if ((string)$wpdb->get_var($wpdb->prepare('SELECT GET_LOCK(%s, 2)', $lock)) !== '1') { return dlpt_tf_error(503); }
    try {
        $prior = $wpdb->get_var($wpdb->prepare("SELECT body_hash FROM $table WHERE id = %s", $id));
        if ($prior !== null) {
            if (!hash_equals($prior, $hash)) { return dlpt_tf_error(409); }
        } else {
            // Global cap is shared by direct API calls and all Gradio sessions; no IPs stored.
            $recent = $wpdb->get_var($wpdb->prepare("SELECT COUNT(*) FROM $table WHERE created_at >= %s", gmdate('Y-m-d H:i:s', time() - 3600)));
            if ($recent === null) { return dlpt_tf_error(503); }
            if ((int)$recent >= 180) { return dlpt_tf_error(429); }
            $now = gmdate('Y-m-d H:i:s');
            $saved = $wpdb->insert($table, array('id'=>$id, 'item_id'=>$data['item_id'], 'created_at'=>$now,
                'updated_at'=>$now, 'status'=>'open', 'body_hash'=>$hash, 'payload'=>$payload, 'notes'=>'', 'history'=>'[]'));
            if ($saved !== 1) { return dlpt_tf_error(503); }
        }
        $response = new WP_REST_Response(array('saved'=>true, 'submission_id'=>$id), 200);
        $response->header('Cache-Control', 'no-store');
        return $response;
    } finally { $wpdb->get_var($wpdb->prepare('SELECT RELEASE_LOCK(%s)', $lock)); }
}
add_action('rest_api_init', function() {
    register_rest_route('dlpt-review/v1', '/feedback', array(
        'methods'=>'POST', 'callback'=>'dlpt_tf_submit', 'permission_callback'=>'__return_true'
    ));
});

function dlpt_tf_statuses() { return array('open'=>'Open','in_progress'=>'In progress','resolved'=>'Resolved','dismissed'=>'Dismissed'); }
function dlpt_tf_admin_url($args = array()) { return add_query_arg(array_merge(array('page'=>'dlpt-teacher-feedback'), $args), admin_url('admin.php')); }
add_action('admin_menu', function() {
    add_menu_page('Teacher Feedback', 'Teacher Feedback', 'manage_options', 'dlpt-teacher-feedback', 'dlpt_tf_admin', 'dashicons-feedback', 26);
});

function dlpt_tf_admin() {
    if (!current_user_can('manage_options')) { wp_die('Administrator access required.'); }
    global $wpdb;
    $table = dlpt_tf_table(); $statuses = dlpt_tf_statuses();
    echo '<div class="wrap"><h1>Teacher Feedback</h1><p>Private editorial suggestions from the public teacher preview. Names are self-reported. Resolving feedback does not approve materials or change the assessment bank.</p>';
    $id = isset($_GET['feedback_id']) ? sanitize_text_field(wp_unslash($_GET['feedback_id'])) : '';
    if ($id && dlpt_tf_uuid($id)) {
        $row = $wpdb->get_row($wpdb->prepare("SELECT * FROM $table WHERE id = %s", $id), ARRAY_A);
        if (!$row) { echo '<p>Feedback not found.</p></div>'; return; }
        $data = json_decode($row['payload'], true);
        echo '<p><a href="' . esc_url(dlpt_tf_admin_url()) . '">Back to feedback list</a></p><h2>' . esc_html($data['item_id'] . ' · ' . $data['target']) . '</h2>';
        echo '<table class="widefat striped"><tbody>';
        foreach ($data as $key=>$value) {
            echo '<tr><th scope="row">' . esc_html(ucwords(str_replace('_', ' ', $key))) . '</th><td style="white-space:pre-wrap;overflow-wrap:anywhere">' . esc_html((string)$value) . '</td></tr>';
        }
        echo '<tr><th>Received (UTC)</th><td>' . esc_html($row['created_at']) . '</td></tr></tbody></table>';
        echo '<form method="post" action="' . esc_url(admin_url('admin-post.php')) . '"><input type="hidden" name="action" value="dlpt_tf_update"><input type="hidden" name="feedback_id" value="' . esc_attr($id) . '">';
        wp_nonce_field('dlpt_tf_update_' . $id);
        echo '<p><label for="dlpt-status">Correction status</label> <select name="status" id="dlpt-status">';
        foreach ($statuses as $key=>$label) { echo '<option value="' . esc_attr($key) . '" ' . selected($row['status'], $key, false) . '>' . esc_html($label) . '</option>'; }
        echo '</select></p><p><label for="dlpt-notes">Owner notes / correction made</label></p><textarea id="dlpt-notes" name="notes" rows="5" maxlength="5000" class="large-text">' . esc_textarea($row['notes']) . '</textarea>';
        submit_button('Save feedback status'); echo '</form><details><summary>Status history</summary><pre style="white-space:pre-wrap">' . esc_html($row['history']) . '</pre></details></div>';
        return;
    }
    $status = isset($_GET['status']) ? sanitize_key($_GET['status']) : 'open';
    if ($status !== 'all' && !isset($statuses[$status])) { $status = 'open'; }
    $item = isset($_GET['item']) ? sanitize_text_field(wp_unslash($_GET['item'])) : '';
    $page = isset($_GET['paged']) ? max(1, absint($_GET['paged'])) : 1;
    echo '<form method="get"><input type="hidden" name="page" value="dlpt-teacher-feedback"><label for="filter-status">Status </label><select id="filter-status" name="status">';
    foreach (array('all'=>'All statuses') + $statuses as $key=>$label) { echo '<option value="' . esc_attr($key) . '" ' . selected($status,$key,false) . '>' . esc_html($label) . '</option>'; }
    echo '</select> <label for="filter-item">Passage reference </label><input id="filter-item" name="item" value="' . esc_attr($item) . '"> <button class="button">Filter feedback</button></form>';
    $where = '1=1';
    if ($status !== 'all') { $where .= $wpdb->prepare(' AND status = %s', $status); }
    if ($item !== '') { $where .= $wpdb->prepare(' AND item_id = %s', $item); }
    $total = (int)$wpdb->get_var("SELECT COUNT(*) FROM $table WHERE $where");
    $rows = $wpdb->get_results($wpdb->prepare("SELECT * FROM $table WHERE $where ORDER BY created_at DESC, id DESC LIMIT 50 OFFSET %d", ($page-1)*50), ARRAY_A);
    echo '<p>' . esc_html($total) . ' matching submissions. <a href="' . esc_url(wp_nonce_url(admin_url('admin-post.php?action=dlpt_tf_export'), 'dlpt_tf_export')) . '">Download all feedback (JSON)</a></p>';
    echo '<table class="widefat striped"><thead><tr><th>Passage / question</th><th>Feedback</th><th>Recommendation</th><th>Status</th><th>Received (UTC)</th></tr></thead><tbody>';
    foreach ($rows as $row) {
        $data = json_decode($row['payload'],true);
        echo '<tr><td><a href="' . esc_url(dlpt_tf_admin_url(array('feedback_id'=>$row['id']))) . '">' . esc_html($data['item_id'] . ' · ' . $data['target']) . '</a><br>' . esc_html($data['language'] . ' · ' . $data['skill'] . ' · version ' . $data['content_version']) . '</td><td><strong>' . esc_html($data['category']) . '</strong><br>' . esc_html(mb_substr($data['comment'],0,160,'UTF-8')) . '</td><td>' . esc_html($data['recommendation']) . '</td><td>' . esc_html($statuses[$row['status']]) . '</td><td>' . esc_html($row['created_at']) . '</td></tr>';
    }
    if (!$rows) { echo '<tr><td colspan="5">No feedback matches this filter.</td></tr>'; }
    echo '</tbody></table><p>';
    foreach (array($page-1=>'Previous page', $page+1=>'Next page') as $number=>$label) {
        if ($number >= 1 && ($number-1)*50 < $total) { echo '<a class="button" href="' . esc_url(dlpt_tf_admin_url(array('paged'=>$number,'status'=>$status,'item'=>$item))) . '">' . esc_html($label) . '</a> '; }
    }
    echo '</p></div>';
}

add_action('admin_post_dlpt_tf_update', function() {
    if (!current_user_can('manage_options')) { wp_die('Administrator access required.', '', array('response'=>403)); }
    $id = isset($_POST['feedback_id']) ? sanitize_text_field(wp_unslash($_POST['feedback_id'])) : '';
    check_admin_referer('dlpt_tf_update_' . $id);
    $status = isset($_POST['status']) ? sanitize_key($_POST['status']) : '';
    if (!dlpt_tf_uuid($id) || !isset(dlpt_tf_statuses()[$status])) { wp_die('Invalid feedback status.'); }
    $notes = isset($_POST['notes']) ? sanitize_textarea_field(wp_unslash($_POST['notes'])) : '';
    if (mb_strlen($notes,'UTF-8') > 5000) { wp_die('Owner notes must be at most 5,000 characters.'); }
    global $wpdb; $table = dlpt_tf_table();
    $row = $wpdb->get_row($wpdb->prepare("SELECT status, history FROM $table WHERE id = %s", $id), ARRAY_A);
    if (!$row) { wp_die('Feedback not found.'); }
    $history = json_decode($row['history'],true);
    $history[] = array('at'=>gmdate('c'),'owner_user_id'=>get_current_user_id(),'from'=>$row['status'],'to'=>$status,'notes'=>$notes);
    $result = $wpdb->update($table, array('status'=>$status,'notes'=>$notes,'updated_at'=>gmdate('Y-m-d H:i:s'),'history'=>wp_json_encode($history,JSON_UNESCAPED_UNICODE)), array('id'=>$id));
    if ($result === false) { wp_die('Status was not saved. Please try again.'); }
    wp_safe_redirect(dlpt_tf_admin_url(array('feedback_id'=>$id))); exit;
});

add_action('admin_post_dlpt_tf_export', function() {
    if (!current_user_can('manage_options')) { wp_die('Administrator access required.', '', array('response'=>403)); }
    check_admin_referer('dlpt_tf_export');
    global $wpdb; $table = dlpt_tf_table();
    nocache_headers(); header('Content-Type: application/json; charset=utf-8');
    header('Content-Disposition: attachment; filename="teacher-feedback.json"');
    // Stream in bounded batches without truncating the owner's export.
    echo '['; $offset = 0; $first = true;
    do {
        $rows = $wpdb->get_results($wpdb->prepare("SELECT * FROM $table ORDER BY created_at, id LIMIT 100 OFFSET %d",$offset),ARRAY_A);
        foreach ($rows as $row) {
            $row['payload'] = json_decode($row['payload'],true); $row['history'] = json_decode($row['history'],true);
            if (!$first) { echo ','; } echo wp_json_encode($row,JSON_UNESCAPED_UNICODE); $first = false;
        }
        $offset += 100;
    } while (count($rows) === 100);
    echo ']'; exit;
});
