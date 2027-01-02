# Teacher feedback implementation checkpoint

The local teacher-preview UI supports comments about a passage or a specific
question. Comments retain the exact content hash and version, category,
recommendation, optional self-reported initials, and a retry-safe receipt ID.
They do not approve or modify content. Failed saves retain the form text.

`integrations/wordpress/dlpt-teacher-feedback.php` implements a private WordPress
administrator inbox, correction states, owner notes/history, and JSON export.
Its public POST endpoint only accepts the packaged catalog's item/question IDs
and versions. There is no public read/update endpoint. Comments live in a
dedicated WordPress database table, not ephemeral Hugging Face Space storage.
The inbox applies a global 180-new-submissions/hour limit without storing IPs.

Build the ZIP with `python scripts/package_teacher_feedback.py`. Activate it via
WordPress Plugins. Updates to reviewed content require a rebuilt plugin catalog.
Default submit URL: `https://isaachassel.com/wp-json/dlpt-review/v1/feedback`;
`TEACHER_FEEDBACK_URL` can point an isolated development server at a fixture.

Checkpoint: the plugin was installed and WordPress displayed “Plugin activated”.
The subsequent inbox navigation was blocked by Codex's usage-limit approval
review failure. End-to-end submission/inbox verification and publishing the
Gradio feedback form remain unfinished. The existing live teacher preview has
not received the form. Do not describe this feature as fully deployed.

Validation completed: 42 Python checks and 28 standalone PHP contract checks,
plus PHP syntax validation. PHP checks use stubbed WordPress/database functions;
they do not replace a real WordPress integration check. Portable PHP is confined
to ignored `storage/tools/`; no system installation or credentials were added.
