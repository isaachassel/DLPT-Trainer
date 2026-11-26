<?php
/**
 * Plugin Name: ALES Study Bridge
 * Description: Private revision-checked study storage and limited account emails for the separate ALES app.
 * Version: 1.0.0
 * Author: Isaac Hassel
 */
if (!defined('ABSPATH')) { exit; }

function ales_bridge_activate() {
    global $wpdb;
    require_once ABSPATH . 'wp-admin/includes/upgrade.php';
    $table = $wpdb->prefix . 'ales_study_state';
    dbDelta("CREATE TABLE $table (
        id int NOT NULL,
        revision bigint NOT NULL DEFAULT 0,
        state longtext NOT NULL,
        PRIMARY KEY (id)
    ) " . $wpdb->get_charset_collate() . ';');
    $wpdb->query("INSERT IGNORE INTO $table (id, revision, state) VALUES (1, 0, '')");
    if (!get_option('ales_bridge_secret')) {
        add_option('ales_bridge_secret', bin2hex(random_bytes(32)), '', false);
    }
}
register_activation_hook(__FILE__, 'ales_bridge_activate');

function ales_bridge_permission($request) {
    $secret = get_option('ales_bridge_secret', '');
    $stamp = $request->get_header('x-ales-time');
    $nonce = $request->get_header('x-ales-nonce');
    $signature = $request->get_header('x-ales-signature');
    $route = basename($request->get_route());
    if (!is_ssl() || strlen($secret) < 40 || !ctype_digit($stamp)
        || abs(time() - intval($stamp)) > 120 || !preg_match('/^[a-f0-9]{32}$/D', $nonce)
        || !preg_match('/^[a-f0-9]{64}$/D', $signature) || strlen($request->get_body()) > 11000000) {
        return new WP_Error('ales_auth', 'Unauthorized.', array('status' => 401));
    }
    $message = $stamp . "\n" . $nonce . "\n" . $route . "\n" . hash('sha256', $request->get_body());
    if (!hash_equals(hash_hmac('sha256', $message, $secret), $signature)) {
        return new WP_Error('ales_auth', 'Unauthorized.', array('status' => 401));
    }
    // Atomic insert prevents replay, including parallel requests. Expired entries
    // are removed by the scheduled cleanup; they are never autoloaded.
    if (!add_option('ales_nonce_' . $nonce, time(), '', false)) {
        return new WP_Error('ales_replay', 'Request already used.', array('status' => 401));
    }
    if (!wp_next_scheduled('ales_nonce_cleanup')) {
        wp_schedule_single_event(time() + 600, 'ales_nonce_cleanup');
    }
    return true;
}
add_action('ales_nonce_cleanup', function() {
    global $wpdb;
    $wpdb->query($wpdb->prepare("DELETE FROM {$wpdb->options} WHERE option_name LIKE %s AND CAST(option_value AS UNSIGNED) < %d",
        $wpdb->esc_like('ales_nonce_') . '%', time() - 600));
});

function ales_bridge_response($data) {
    $response = new WP_REST_Response($data);
    $response->header('Cache-Control', 'no-store, private, max-age=0');
    return $response;
}
add_action('rest_api_init', function() {
    register_rest_route('ales-study/v1', '/state', array(
        'methods' => 'POST', 'permission_callback' => 'ales_bridge_permission',
        'callback' => function() {
            global $wpdb;
            $row = $wpdb->get_row("SELECT revision,state FROM {$wpdb->prefix}ales_study_state WHERE id=1", ARRAY_A);
            if (!$row) { return new WP_Error('ales_storage', 'Storage unavailable.', array('status' => 503)); }
            return ales_bridge_response(array('revision' => intval($row['revision']), 'state' => $row['state']));
        }
    ));
    register_rest_route('ales-study/v1', '/save', array(
        'methods' => 'POST', 'permission_callback' => 'ales_bridge_permission',
        'callback' => function($request) {
            global $wpdb;
            $data = $request->get_json_params();
            if (!is_array($data) || !isset($data['revision'], $data['state']) || !is_int($data['revision'])
                || $data['revision'] < 0 || !is_string($data['state'])) {
                return new WP_Error('ales_input', 'Invalid snapshot.', array('status' => 400));
            }
            $decoded = base64_decode($data['state'], true);
            if ($decoded === false || strlen($decoded) > 8000000 || substr($decoded, 0, 16) !== "SQLite format 3\0") {
                return new WP_Error('ales_input', 'Invalid snapshot.', array('status' => 400));
            }
            $count = $wpdb->query($wpdb->prepare("UPDATE {$wpdb->prefix}ales_study_state SET state=%s,revision=revision+1 WHERE id=1 AND revision=%d",
                $data['state'], $data['revision']));
            if ($count === false) { return new WP_Error('ales_storage', 'Storage unavailable.', array('status' => 503)); }
            if ($count !== 1) { return new WP_Error('ales_conflict', 'Revision changed.', array('status' => 409)); }
            return ales_bridge_response(array('revision' => $data['revision'] + 1));
        }
    ));
    register_rest_route('ales-study/v1', '/mail', array(
        'methods' => 'POST', 'permission_callback' => 'ales_bridge_permission',
        'callback' => function($request) {
            $data = $request->get_json_params();
            if (!is_array($data) || !isset($data['email'], $data['code'], $data['purpose'])
                || !is_string($data['email']) || !is_email($data['email']) || strlen($data['email']) > 254
                || !is_string($data['code']) || !preg_match('/^[A-Za-z0-9_-]{43}$/D', $data['code'])
                || !in_array($data['purpose'], array('verify', 'reset'), true)) {
                return new WP_Error('ales_input', 'Invalid mail request.', array('status' => 400));
            }
            // Bounded, fixed-template mail only. No caller-supplied URL, subject,
            // content, attachment or arbitrary header can turn this into a relay.
            $key = 'ales_mail_' . hash('sha256', strtolower($data['email']) . gmdate('YmdH'));
            $count = intval(get_transient($key));
            if ($count >= 6) { return new WP_Error('ales_limit', 'Try later.', array('status' => 429)); }
            set_transient($key, $count + 1, HOUR_IN_SECONDS);
            $action = $data['purpose'] === 'verify' ? 'Complete registration' : 'Reset password';
            $body = "Your ALES Study email code is:\n\n" . $data['code'] . "\n\n"
                . "Open https://isaachassel.com/ales-study/ and choose '$action'. Paste this code and choose your password.\n\n"
                . "This code expires in 30 minutes and works once. Never share it. If you did not request this, ignore this email.\n\nIsaac Hassel - ALES Study";
            $ok = wp_mail($data['email'], 'ALES Study - ' . $action, $body);
            if (!$ok) { return new WP_Error('ales_mail', 'Email unavailable.', array('status' => 503)); }
            return ales_bridge_response(array('accepted' => true));
        }
    ));
});

add_action('admin_menu', function() {
    add_options_page('ALES Study Bridge', 'ALES Study Bridge', 'manage_options', 'ales-study-bridge', function() {
        if (!current_user_can('manage_options')) { return; }
        echo '<div class="wrap"><h1>ALES Study Bridge</h1><p>Private storage for the separate ALES app. Existing WordPress users and the adaptive demo are unchanged.</p>';
        echo '<p>Endpoint: <code>' . esc_html(rest_url('ales-study/v1')) . '</code></p>';
        echo '<label for="ales-secret">Shared secret (store only in the study Space secrets)</label><br>';
        echo '<input id="ales-secret" type="password" readonly style="width:42em" value="' . esc_attr(get_option('ales_bridge_secret')) . '">';
        echo '<p>Study accounts are separate from WordPress administrator accounts. Deactivating this plugin stops online saves but preserves the study table.</p></div>';
    });
});
