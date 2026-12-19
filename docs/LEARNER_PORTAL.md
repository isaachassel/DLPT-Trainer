# Russian learner portal

**Local pilot.** The Django app is a separate entry point alongside the existing Gradio demo. It keeps the learner identity in the signed-in session and progress in a database on the host. It does not change the live website, migrate existing profiles or publish training files. Mandarin is paused here. The original applications and their histories remain in place.

## Try the local build

1. Double-click **Start Learner Portal.cmd** and keep its console open. Visit [the practice menu](http://127.0.0.1:7880/). If the server is already running just open the link.
2. Select **Create account**, enter an email address and request a code. With no SMTP host configured, open the newest log in `storage/private_content/accounts/outbox/` on this computer. Use its eight-digit code in the requesting browser. This local mailbox simulates delivery and cannot prove real email ownership. Keep it private.
3. Choose a username (3–40 letters, digits, dots, hyphens or underscores) and a password of at least 12 characters. Sign in. Use the recovery link on the sign-in screen to change a lost password using another code.
4. Choose **Assessment → News Sprint → Level 2**. Leave previews and repeats unchecked for a new attempt. Listen once per clip and submit both answers. A full block has five clips and ten questions. Filters and past exposure may shorten a block.
5. Review each choice, replay the evidence and optionally explain your reasoning. Try “I mixed up when the action happened” for a genuine tense error. Save the review and follow the suggestion to a drill or another block. **My progress** links back to reports, reviewed answers and unfinished work.

For a fresh environment, install the project and portal dependencies in the virtual environment. See the [Russian study guide](RUSSIAN_STUDY.md) for the separate private content installation. The launcher runs migrations before binding to loopback.

~~~powershell
.venv\Scripts\python.exe -m pip install -r requirements-portal.txt
.venv\Scripts\python.exe manage.py migrate --noinput
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:7880 --noreload
~~~

The optional command `.venv\Scripts\python.exe scripts/portal_ales.py` stages 119 supplemental dialogues and 474 vocabulary questions from local Git revision `15024a3d4da1f1e699447ff19d5ce5abf85aebb2`. It verifies the audio, copies no profiles and needs that revision available locally.

## What each section measures

- **DLPT simulation** uses the existing Russian preset bank and adaptive estimator. Choose reading or listening and a 1+ or 2 start. The shortened simulation lasts up to 30 minutes and targets up to 12 questions. Listening plays twice with a beep. The timer continues between visits. Familiar passages require opting in. Results are approximate practice estimates. The preset levels are provisional and the result is unofficial. The instructor-gated evaluation pool stays separate.
- **Assessment** uses the local News Sprint collection (20 clips from 17 parent recordings, draft questions at 1+ and 2) or full SLS listening material at 2 through 3. SLS retains its original questions, so five recordings can give 15 questions. ALES is an optional reading/listening supplement. Answer keys and progress breakdowns wait until review or completion. Refreshing during a controlled listen consumes that play. Retry missed news by detail across sets, or explicitly allow familiar material.
- **Drill** offers a short Russian passage, one question and an explanation. Action status rotates four built-in examples covering planned, ongoing and completed events. Other focuses have one fixed example apiece. The chosen level guides new AI writing. Built-ins have fixed difficulty. Return to assessment to check the skill on authentic material.
- **Teacher Preview** is separate from all three learner activities. Signed-in users can comment on a passage or individual question from the existing public Russian preview collection. Comments include the username and go to a separate editorial database. This is open feedback, with no instructor privileges, access to private review queues, learner notes or publication controls. Keep the [private instructor workflow](RUSSIAN_STUDY.md) for approval decisions.

## How practice suggestions work

Each account gets a UUID. Assigning a passage records exposure even if the learner leaves. Completed activities retain answers, result tags, optional reasons and private notes. The server checks the owner and activity version so another account cannot open the report and stale submissions cannot grade a later passage.

- The raw score counts correct answers. For the next step, correct answers marked as guesses do not count toward the default 80% goal (`PORTAL_ASSESSMENT_THRESHOLD=0.80`). Below the goal the report suggests a drill. Specific learner explanations get extra weight when choosing the focus. Above or at the goal it suggests another assessment. The learner can always choose.
- The dashboard looks at the latest eight distinct source families for each skill and focus, counting the first independent attempt. All relevant answers on a source must be correct without a marked guess. Two or more missed sources and at least 40% misses suggest practice. At least three sources and at least 80% success indicate a strength. Other results need more evidence.
- Repeated explanations on missed questions from at least two of the last eight independent assessment sources can take priority as a self-reported difficulty. Free text stays private and is never sent to a model. Assisted rounds, ALES and drills count in history but do not drive these cross-session signals. Tags on generic SLS questions are heuristic. These thresholds guide study and have no role in official testing.

## Configuration and storage

Keep credentials in an untracked local environment or host secret store. Restart after changes.

- The default `PORTAL_DATA` is `storage/private_content/accounts/`. Protect `portal.sqlite3` (accounts, sessions, progress, private notes and drills), `local.secret`, `teacher/feedback.sqlite3` and the test outbox. Stop the service before copying the databases. Back up the secret separately and preserve the matching private content and media for later reviews. Keep test mail out of shared backups. Never serve this directory as static files. Existing local study databases and WordPress accounts are independent. No automatic identity matching or historical imports occur.
- Passwords use Argon2. Registration and recovery use separate single-use codes valid for ten minutes with five guesses. Replacement codes invalidate previous ones. The database stores keyed digests. Sign-in and mail requests are throttled. Reset requires a fresh sign-in and invalidates prior sessions. Sessions last seven days. See [Django session invalidation](https://docs.djangoproject.com/en/5.2/topics/auth/default/#session-invalidation-on-password-change) and [OWASP recovery guidance](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html).
- Configure `PORTAL_SMTP_HOST`, `PORTAL_SMTP_USER`, `PORTAL_SMTP_PASSWORD`, `PORTAL_FROM` and optionally `PORTAL_SMTP_PORT` (587 STARTTLS by default, 465 for implicit TLS). Test registration and reset with a real inbox before launch.
- New AI writing uses the existing `GENERATION_PROVIDER` configuration and a matching provider key such as `GEMINI_API_KEY` or `GROQ_API_KEY`. Only exercise instructions, target and level go to the writer. Listening drills require `ELEVENLABS_API_KEY` and an explicit credit checkbox. Only the short drill text goes to [speech synthesis](https://elevenlabs.io/docs/api-reference/text-to-speech/convert), capped at 800 characters. Override the voice with `PORTAL_VOICE`. Review generated material for errors.
- Local defaults are `PORTAL_AI_DAILY=10` writing requests and `PORTAL_VOICE_DAILY=2000` speech input characters per account per 24-hour window from first use. Shared limits are five and three times those respective values. Failed requests can consume reservations. Both budgets default to zero in production. Provider billing may differ from these internal limits.

## Validation and release checklist

~~~powershell
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.venv\Scripts\python.exe manage.py test portal.tests --noinput
.venv\Scripts\python.exe -m pytest tests
~~~

Use FFmpeg and FFprobe on the process PATH for the full suite. Some integration tests skip without local content. The local pilot passed 14 portal tests and 554 existing regression tests. Browser checks included registration, reset, listening and progression, evidence review, mobile drill navigation and separate teacher selection. Provider calls used test substitutes. Real mailbox delivery, paid generation and a production deployment remain unverified.

Before any public launch:

The deployment check with placeholder host and mail settings raised two warnings, W005 and W021. The portal sets HSTS for its own host in production. Subdomain coverage and preload are deliberately off pending a review of the real domain and its HTTPS configuration.

1. Choose a single persistent host with a production WSGI server serving `portal.wsgi:application`, HTTPS, reliable backups and a restore test. Configure trusted proxy handling for the correct scheme and client IP. Run migrations and `manage.py check --deploy` in that environment. Load-test SQLite and plan a database migration before scaling across hosts.
2. Set `PORTAL_ENV=production`, `PORTAL_HOST` (hostname only), a strong random `PORTAL_SECRET` of at least 50 characters, private persistent `PORTAL_DATA` and SMTP settings. Link to the service as a top-level page from WordPress. Framing is blocked. Keep the development server and file mailbox local.
3. Confirm data retention, access, mail delivery and provider budgets. Test sign-in, recovery, isolation and resume on two devices. Never upload local accounts, outbox messages or private training packages to the public demo.
4. Production intentionally disables the private collections even if `PORTAL_PRIVATE=1`. Confirm permissions, review status and a protected delivery path before enabling any authentic assessment bank online. This needs a separate release change. The existing public demo remains unchanged.
