# Separate online ALES study

The online app runs independently of `study_app.py` and the adaptive demo.
Development branch: `codex/ales-online`, based on the completed bank at `15024a3`.
The deployment package contains 119 dialogues, their licensed recordings and
474 target senses reconstructed from authored passages. No private course CSV,
workbook, local profile database, generation credentials or adaptive test bank
is included. The existing local studio and live adaptive demo remain separate.

## Hosting and durable storage

`ales_app.py` runs on the separate Hugging Face Space `isaachassel/ales-study`.
Only its MP3 directory is allowed for file serving. Storage, manifests, glossary,
Git metadata and environment files are blocked. Private Gradio events and
server-held state preserve the existing profile/attempt authorization checks.

The small-cohort WordPress plugin in `wordpress/ales-study-bridge` owns one new
`{prefix}ales_study_state` table. It does not modify WordPress user accounts or
the adaptive demo's data. The Python app reads a complete SQLite snapshot into
memory for each transaction and commits changes with a compare-and-swap revision.
The WordPress SQL update increments that revision atomically. A stale writer gets
an error and must retry; it cannot overwrite another device's saved changes.
No study database is persisted on ephemeral Space disk. Network errors fail
closed rather than returning a false save confirmation. An ambiguous network
timeout can mean a write was committed; the next action reads the authoritative
snapshot. Existing review/check idempotency guards handle repeat submissions.

This is intentionally a small-cohort design: at most 100 accounts and an 8 MB
database snapshot. Every transaction transfers the snapshot. Migrate to a
dedicated transactional database before expanding beyond personal/small-group
use. Existing website database backups should include the new table. Deactivating
the plugin preserves data; uninstall does not delete it automatically.

The bridge uses HTTPS and HMAC-SHA256 over timestamp, nonce, route and body hash.
Requests expire after two minutes and nonce insertion prevents replay. State is
not exposed through an unauthenticated endpoint or through WordPress Media.
The shared secret is stored in a non-autoload WordPress option and in Hugging
Face runtime secrets, never in the repository. WordPress administrators can read
the study data, as can the authorized app; this is not end-to-end encryption.

## Accounts and email

New profiles start fresh, with no import or deletion of old local progress.
Display name, email and review-day timezone form the basic profile. Passwords
use the existing salted scrypt hash; online passwords require 12–128 characters.
Registration requires proof of email ownership before login. Verification and
reset codes are 256-bit random values, stored only as hashes, single use and
valid for 30 minutes. Users paste the code into the recovery form, avoiding a
credential in URLs, referrer headers, analytics or browser history.

Completing registration always sets a fresh password, so someone pre-registering
another person's email cannot retain a password when that person verifies it.
Password reset revokes all login sessions and outstanding review attempts.
Registration/reset responses avoid disclosing whether an account exists.
Persistent per-address and global rate limits bound mail and login attempts.
Account deletion currently requires contacting the site owner; no email-change
or self-service deletion workflow is advertised.

WordPress `wp_mail` sends only fixed verification/reset templates. Callers cannot
choose arbitrary content, links, attachments, subjects or headers. Mail-server
acceptance is not inbox delivery; verify actual receipt before advertising reset
email as fully tested. No new mail subscription is required by the code.

## Build and deploy

Run `.venv/Scripts/python.exe -m scripts.package_ales_online`. The allowlisted
output is `storage/exports/ales-online` (ignored). Upload only these five files
to the separate Space: `ales-app.zip`, `launch_ales.py`, `requirements.txt`,
`README.md`, `LICENSE`. The sixth file, `ales-study-bridge.zip`, is a WordPress
plugin and must not be uploaded to the Space. Configure runtime secrets:

- `ALES_BRIDGE_URL`: `https://isaachassel.com/wp-json/ales-study/v1`
- `ALES_BRIDGE_SECRET`: the value in WordPress Settings → ALES Study Bridge.

Publish a separate `/ales-study/` WordPress page with the app iframe and a
direct-app link for mobile browsers. Do not edit `/language-test/` or upload to
`isaachassel/dlpt-adaptive-demo`. Keep the shared secret out of page content.

## Validation

`tests/test_study_online.py` covers email ownership, fresh profiles, persistence
across app instances, profile isolation, one-time/expired codes, session
revocation, rate limits, failed saves, concurrent revision conflicts, signing,
and a 474-entry/119-recording standalone package/UI smoke check. Existing local
vocabulary and ALES suites protect the original studio behavior.

The PHP CLI contract harness (`tests/study_bridge_contract.php`) checks 20
conditions, including valid signatures, tampering, route binding, expiration,
nonce reuse, TLS requirements, invalid snapshots, header injection, fixed mail
templates and email rate limits. It stubs WordPress functions and does not send
email. PHP syntax validation also passes. Actual WordPress database integration
and inbox delivery still require verification after the approved installation.

The isolated local online preview at port 7865 uses an in-memory fake bridge
and a disposable QA account; it is not durable production storage. Browser QA
played a complete listening recording, advanced to the next passage, stopped
early and saved one recognized and three missed/guessed senses, then scheduled
a missed word for a ten-minute retry. Glossary and answer-manifest file-serving
requests returned HTTP 403. This preview is separate from port 7864.

Deployment status: the separate protected ALES Space has been created, but no
app files, secrets or learner records have been uploaded. The WordPress plugin
has not been installed and the new website page has not been published.
`wordpress/ales-study-page.html` contains the prepared page content. Bridge
installation and secret provisioning await the requested access confirmation.

Local validation completed: eight online Python tests passed, alongside the
previously passing 51 local vocabulary/ALES regression tests; 20 PHP contract
checks and PHP syntax validation passed. The final deployment archive also
loaded independently of the checkout (474 entries / 119 listening passages).
The profile form now loads the signed-in account's saved display name and zone.
Local screenshot: `storage/exports/ales-online-profile-preview.jpg` (ignored).
