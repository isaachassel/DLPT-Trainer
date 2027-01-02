# Russian learner portal

See [Phone refresh and the private GitHub Inbox](TRAINER_INBOX.md) for the optional listening importer and the handoff for ChatGPT.

**Private online pilot.** Choose **Sign in to DLPT Trainer** on [Language Test](https://isaachassel.com/language-test/) or [open the portal directly](https://isaachassel-dlpt-trainer.hf.space/). Use the original learner username and password. The protected Space serves a standalone login page because the portal blocks framing. The public Russian test runs separately. Teacher Preview requires sign-in online. Mandarin is paused in the portal.

See [Integrity, validation and import guide](PORTAL_INTEGRITY.md) for current eligibility, audit results, release procedures and the private package format.

### Online access and persistence

- The initial account transfer included one user ID, username, email and Argon2 hash. Local sessions, verification codes and prior activity were excluded. All devices using the online portal share progress. The local app remains independent, including local password changes. Registration and email reset are disabled online. New drill writing and speech each require their own Space secret.
- The Space uses free CPU Basic and can take time to wake. It runs a single Waitress worker and one replica. Keep that limit. A [private storage bucket](https://huggingface.co/docs/hub/spaces-storage) mounted at `/data` holds the learner seed, 89 SLS simulation recordings, 20 retired News Sprint clips, ALES and rotating progress snapshots. The deployment excludes the reserved evaluation collection and instructor decisions. Teacher Preview uses a separate review snapshot.
- SQLite runs on the container disk. After database changes, the worker writes a closed snapshot to the next slot and checks its bytes before returning the response. Startup validates the snapshots and uses the newest generation. The first hosted restart restored generation 1 and saved generation 2. The two slots share a failure domain. Keep independent private backups before changing the deployment. Treat the snapshots as sensitive credentials, including session data and the signing secret. Never publish, commit or share them.
- On storage failure, stop traffic, preserve both snapshots and check their integrity offline. If either is corrupt, restore a verified backup with the Space paused before restart. Never remove both files to fix a startup problem. With neither present the app starts from the initial account seed.
- For code updates, run `.venv\Scripts\python.exe scripts/package_learner.py`. Only deploy the three files under `storage/private_content/learner-release/space` to the **protected** Docker Space `isaachassel/dlpt-trainer`. The initial release was `76ef778a`. The separate `--private` option prepares an owner-specific transfer in the sibling `bucket` directory. It requires explicit authorization. Never put this directory in the Space repository. Do not overwrite the private bucket for routine code changes.

## Try the local build

1. Double-click **Start Learner Portal.cmd** and keep its console open. Visit [the practice menu](http://127.0.0.1:7880/). If the server is already running just open the link.
2. Select **Create account**, enter an email address and request a code. With no SMTP host configured, open the newest log in `storage/private_content/accounts/outbox/` on this computer. Use its eight-digit code in the requesting browser. This local mailbox simulates delivery and cannot prove real email ownership. Keep it private.
3. Choose a username (3–40 letters, digits, dots, hyphens or underscores) and a password of at least 12 characters. Sign in. Use the recovery link on the sign-in screen to change a lost password using another code.
4. Open **DLPT simulation** to see your account’s remaining inventory. Begin only when ready. Questions appear first, the audio plays twice with a beep, and choices unlock after listening.
5. For repeatable practice, open **Drill** and clear generation to practice offline reading examples. **Report a problem** is available in answer review. **My progress** links to submitted work. Assessment offers independent material only after approval.

For a fresh environment, install the project and portal dependencies in the virtual environment. See the [Russian study guide](RUSSIAN_STUDY.md) for the separate private content installation. The launcher runs migrations before binding to loopback.

~~~powershell
.venv\Scripts\python.exe -m pip install -r requirements-portal.txt
.venv\Scripts\python.exe manage.py migrate --noinput
.venv\Scripts\python.exe manage.py integrity_audit --sync --sync-only
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:7880 --noreload
~~~

The optional command `.venv\Scripts\python.exe scripts/portal_ales.py` stages 119 supplemental dialogues and 474 vocabulary questions from local Git revision `15024a3d4da1f1e699447ff19d5ce5abf85aebb2`. It verifies the audio, copies no profiles and needs that revision available locally.

## What each section measures

- **DLPT simulation** uses professional, original questions on unseen sources. Current inventory is listening only at levels 2, 2+ and 3. The simulation lasts up to 30 minutes and aims for 12 questions. Estimated practice levels are uncalibrated.
- **Assessment** accepts reviewed independent reading and listening. News Sprint 01 is retired because it overlaps SLS. Previous submissions remain available for review.
- **[ALES vocabulary](ALES_PORTAL.md)** uses the private supplement for personal vocabulary study only. Its provisional questions remain outside independent assessment and simulation.
- **Drill** defaults to five different passages on one focus. Each passage has one question. Review the answer and explanation, then select **Next passage**. The skill, focus and requested level stay the same. Each of the 13 focuses has at least five fixed examples. Inference has fifteen. Select **1 passage** for a quick drill. Saved individual recordings still open as single drills.

### Weekly Russian listening benchmark

Use **Assessment → Weekly listening benchmark** once per week. The benchmark week starts Sunday at midnight Pacific time and is assigned at the start. Confirm a quiet place, headphones and full attention. The server enforces a 30-minute deadline including playback. There is no minimum completion time.

Form 2 keeps two rounds of 1+, 2, 1+, 2, 2. Each of ten unseen recordings has exactly two multiple-choice questions, one distributed factual question followed by one focused detail question. Completed and running Form 1 benchmarks retain their original 12–36 second configuration and 20-minute limit. Earlier results stay out of the new trend. The first longer benchmark establishes a new baseline for the week-to-week comparison. Both versions remain visible in history.

| Level | Russian target | Russian minimum | Monologue maximum | Dialogue maximum |
| --- | ---: | ---: | ---: | ---: |
| 1+ | 40 s | 35 s | 45 s | 60 s |
| 2 | 55 s | 45 s | 60 s | 80 s |

The guide's maxima apply to English renditions. When English timing is unavailable the trainer estimates it from the translation at 150 words per minute. Only explicitly identified dialogues get the dialogue allowance. For scheduling, the trainer also caps Russian playback at the same maxima and selects recordings near the targets. The entire set must fit 660 seconds per play, leaving at least eight minutes for beeps, transitions and responses after two plays.

The benchmark draws only from independent news that has passed both ordinary review and [extra weekly review](PORTAL_INTEGRITY.md#weekly-news-review). One reviewer sees just the questions and choices. A separate editor checks that the news is obscure and both answers depend on the recording. Familiar stories or implausible options disqualify a passage for weekly use. Ordinary practice remains available under its existing rules. Source family exclusions still apply. It reserves the queue at start and permanently excludes opened sources. Setup displays shortages and never substitutes repeats, drills, unreviewed Inbox items or simulation recordings. Weekly-approved recordings are reserved. Daily practice, filtered practice and retries cannot draw from this supply.

Read the choices before playback. Listen twice at normal speed with a beep between plays. Keep the screen awake and the tab visible. A reported tab exit, playback interruption, missing second play, early exit or timeout excludes the attempt. If the browser closes without contacting the trainer, the pending attempt expires at its saved deadline. Browser signals and self-confirmation cannot verify real-world listening conditions.

The last submission stores the timestamp, configuration and raw question accuracy overall and by level. Review is optional and cannot change the score. **My progress → Measured performance** compares consecutive valid submissions in percentage points. These are practice indicators only. Retiring a scored question excludes the entire affected form. If a distraction went undetected, open the dated result, choose **Testing conditions compromised?** and move the attempt to practice. This preserves answers and source exposure and releases the weekly slot. The move is permanent.

**Training exposure** includes completed Russian listening practice, drills, repeats and personal exercises. The six weekly bars count passages. Time is estimated from recording durations and completed plays, specified publisher segments or optional self-reports. It excludes idle time and review replays. Missing durations remain unknown. Optional context tags stay with the account.

Migration 0006 follows the Inbox migration and runs through the regular Django migrate step. Back up the private database before upgrading. Existing news and daily listening sessions and drills count as practice. Other old assessments and simulations stay historical. Older listening assessment reports allow an explicit move to practice. No old record has a verified benchmark start, so none can be promoted to a controlled result. Historical recording durations use saved versions and playback events where available. Inbox completions are read directly. New personal set submissions persist independently of the browser session. Older browser-only answers remain in their original sessions without inventing completion dates.

### Checking progress after a block

Select **View results** after passage five. The trainer looks for fresh independently validated passages matching the focus, skill and level. Without a match the report explains the shortage. Otherwise the progress check compares up to five distinct matching earlier sources against up to five new ones. Treat small samples cautiously.

- **Teacher Preview** is separate from all three learner activities. Signed-in users can comment on a passage or individual question from the existing public Russian preview collection. Comments include the username and go to a separate editorial database. This is open feedback, with no instructor privileges, access to private review queues, learner notes or publication controls. Keep the [private instructor workflow](RUSSIAN_STUDY.md) for approval decisions.

## How practice suggestions work

Reading shows the passage alongside its choices. Listening shows all choices first. Assessment, simulation and drills play the recording twice at original speed with a beep in between. Choose answers after the second listen. Keep the playback tab open. Outside weekly benchmarks, reopening an interrupted attempt lets you continue after the playback interval without requesting the audio again. Review audio remains replayable. The earlier standalone Gradio News Sprint has its own rules.

For daily practice, open [Language Test](https://isaachassel.com/language-test/), select **Sign in to DLPT Trainer**, then **Assessment → Daily listening**. The daily block prefers three level 2 and two level 1+ reports. It can fill gaps from either level or run a shorter block. Each has two questions. Resume from the practice menu. Previously encountered recordings belong in assisted review. Check the reserve count before planning another day. See [private batch release](PORTAL_INTEGRITY.md#private-listening-delivery) for installation.

Each account gets a UUID. Assigning a passage records exposure even if the learner leaves. Completed activities retain answers, result tags, optional reasons and private notes. The server checks the owner and activity version so another account cannot open the report and stale submissions cannot grade a later passage.

- The raw score counts correct answers. For the next step, correct answers marked as guesses do not count toward the default 80% goal (`PORTAL_ASSESSMENT_THRESHOLD=0.80`). Below the goal the report suggests a drill. Specific learner explanations get extra weight when choosing the focus. Above or at the goal it suggests another assessment. The learner can always choose.
- **My progress → Explore practice, simulation and historical results** charts up to 12 completed Russian sessions for the selected mode, modality, passage level and skill. This descriptive chart excludes controlled benchmarks. Tap a dot for its time in UTC and a link to the report. Sessions are equally spaced in practice order. Each skill row uses its own matching sessions. Skill comes from the question's primary focus, falling back to its saved target for older records. The wrong option's error category still informs practice suggestions.
- Trends average question accuracy within each passage and give each passage equal weight. They use the first independent attempt per source family in each modality, excluding invalidated and unverified questions, marked guesses, assisted sessions, ALES and drills. A change compares equally many recent and preceding sessions, with at least three passages in each group. For an odd session count the oldest point stays visible but is left out of the comparison. The difference between displayed percentages describes this sample. It does not establish a proficiency level change.
- **Strengths and areas to practice** looks at the latest eight distinct source families for each skill and focus, counting the first independent attempt. All relevant answers on a source must be correct without a marked guess. Two or more missed sources and at least 40% misses suggest practice. At least three sources and at least 80% success indicate a strength. Other results need more evidence.
- Repeated explanations on missed questions from at least two of the last eight independent assessment sources can take priority as a self-reported difficulty. Free text stays private and is never sent to a model. Assisted rounds, ALES and drills count in history but do not drive these cross-session signals. Earlier preview scores keep their original flags. Seeing the choices is standard for new attempts. Tags on generic SLS questions are heuristic. These thresholds guide study and have no role in official testing.

## Configuration and storage

Keep credentials in an untracked local environment or host secret store. Restart after changes.

- The default `PORTAL_DATA` is `storage/private_content/accounts/`. Protect `portal.sqlite3` (accounts, sessions, progress, private notes and drills), `local.secret`, `teacher/feedback.sqlite3` and the test outbox. Stop the service before copying the databases. Back up the secret separately and preserve the matching private content and media for later reviews. Keep test mail out of shared backups. Never serve this directory as static files. Existing local study databases and WordPress accounts are independent. No automatic identity matching or historical imports occur.
- Passwords use Argon2. Registration and recovery use separate single-use codes valid for ten minutes with five guesses. Replacement codes invalidate previous ones. The database stores keyed digests. Sign-in and mail requests are throttled. Reset requires a fresh sign-in and invalidates prior sessions. Sessions last seven days. See [Django session invalidation](https://docs.djangoproject.com/en/5.2/topics/auth/default/#session-invalidation-on-password-change) and [OWASP recovery guidance](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html).
- Configure `PORTAL_SMTP_HOST`, `PORTAL_SMTP_USER`, `PORTAL_SMTP_PASSWORD`, `PORTAL_FROM` and optionally `PORTAL_SMTP_PORT` (587 STARTTLS by default, 465 for implicit TLS). Test registration and reset with a real inbox before launch.

### Listening drills and credits

1. Select **Drill**, a focus, length, **Listening** and a target level. Leave **Generate new passages** checked for new AI writing or clear it for built-in examples. Confirm speech use for the selected length. A block can prepare five texts together. Migration 0007 adds a private pool of reviewed, unassigned text per learner. Recording and assignment happen one passage at a time. Unseen reviewed texts can be used later even when writing is off. If generation fails or the budget runs out, resume from the current review later or end early. Previously submitted answers are preserved. Check generated material for errors.
2. To repeat a saved item, use **Saved listening drills → Practice again**. Each retry has its own history and uses neither provider, even when generation is offline. New writing still counts if the resulting passage already has a recording. Identical text with the same owner, voice, model and format reuses verified audio.
3. The holiday pilot temporarily allows 20,000 speech characters until January 2, 2027 at 19:00 UTC. One writing batch covers up to five passages in three requests for drafting, blind solving and editorial review. A single generated drill still needs three. Each item must pass separately. The single-owner Space and local app each default to at most 10 writing requests and 3,000 speech input characters over the preceding 24 hours, shared across that installation. Reduce or disable with `PORTAL_AI_DAILY` and `PORTAL_VOICE_DAILY`. Other production installations default to zero. The app reserves usage before sending a request, including failed attempts. No automatic retries. These counters exclude usage outside the installation and do not measure monetary cost.

Use [Space secrets](https://huggingface.co/docs/hub/spaces-sdks-docker) for `PORTAL_HF_INFERENCE_TOKEN` (fine-grained, only Make calls to Inference Providers) and `ELEVENLABS_API_KEY`. Keep both out of source, release files and logs. Hugging Face routes [structured writing](https://huggingface.co/docs/inference-providers/guides/structured-output) to Qwen via Nebius. Only exercise instructions, target and level go to the writer. Local development can fall back to `GENERATION_PROVIDER`. Only the new Russian text goes to [speech synthesis](https://elevenlabs.io/docs/api-reference/text-to-speech/convert), capped at 800 characters. Override the voice with `PORTAL_VOICE`.

Migration `0002_saved_drills` adds the library and usage ledger. Hosted startup applies migrations after restoring the database. Include the private bucket's `drill-*.mp3` files alongside database checkpoints in backups. Locally, preserve `PORTAL_RECORDINGS` (defaults to `PORTAL_DATA/recordings`). Older activities with embedded audio still play. Missing or corrupt recordings fail without automatically spending credits.

## Validation and wider release checklist

~~~powershell
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.venv\Scripts\python.exe manage.py test portal --noinput
.venv\Scripts\python.exe -m pytest tests
~~~

Use FFmpeg and FFprobe on the process PATH for the full suite. Some integration tests skip without local content. Portal tests use substitute providers to check writing, speech, request limits and recording reuse. Verify external service availability separately. Real mailbox delivery remains unverified.

The hosted pilot additionally passed the closed-account access test, 44 demo checks, a clean package exercise with a temporary user, public HTTPS redirects, form validation and a hosted restart. The account holder must verify their own password and cross-device activity. Before opening registration to additional learners:

The deployment check with placeholder host and mail settings raised two warnings, W005 and W021. The portal sets HSTS for its own host in production. Subdomain coverage and preload are deliberately off pending a review of the real domain and its HTTPS configuration.

1. Choose a single persistent host with a production WSGI server serving `portal.wsgi:application`, HTTPS, reliable backups and a restore test. Configure trusted proxy handling for the correct scheme and client IP. Run migrations and `manage.py check --deploy` in that environment. Load-test SQLite and plan a database migration before scaling across hosts.
2. Set `PORTAL_ENV=production`, `PORTAL_HOST` (hostname only), a strong random `PORTAL_SECRET` of at least 50 characters, private persistent `PORTAL_DATA` and SMTP settings. Link to the service as a top-level page from WordPress. Framing is blocked. Keep the development server and file mailbox local.
3. Confirm data retention, access, mail delivery and provider budgets. Test sign-in, recovery, isolation and resume on two devices. Never upload local accounts, outbox messages or private training packages to the public demo.
4. Hosted private collections require the explicit owner ID, sign-in-only mode and private training flag. Keep these restrictions until access controls and permissions for additional learners have been reviewed. Revisit authenticated course access, the database and request throttling before expanding beyond the single-owner pilot.

## Personal reading from ChatGPT

Open [My articles](https://isaachassel-dlpt-trainer.hf.space/articles/) after signing in through [Language Test](https://isaachassel.com/language-test/). Choose **Connect ChatGPT**. Copy the example request to a regular chat with [cloud browser access](https://help.openai.com/en/articles/20001280-using-cloud-browser-in-chatgpt). Availability depends on plan, region and workspace. If ChatGPT offers a Work tab, use that tab.

> Use your cloud browser to open https://isaachassel-dlpt-trainer.hf.space/contribute/ first. Find three recent Russian news articles about transportation at level 2. Follow the submission instructions there. If needed, request a connection and show me the pairing code. Wait for approval, then check the connection. Find the sources, prepare the exercises and submit them yourself. Report the number actually saved without giving away the answers.

Approve only a request you initiated. Enter the code from ChatGPT in **My articles** within ten minutes. Tell ChatGPT to continue. Never give it your learner password. Once the trainer confirms receipt, refresh the library on any signed-in device. Reuse that conversation for later requests. If ChatGPT loses the browser cookie, pair again. Each new approval replaces the previous connection. Disconnect at any time in **My articles**. The browser can submit for up to 30 days. It has no permission to retrieve articles, review answers or modify scores.

The submission form accepts one object or up to five at a time. Stay below the 64 KB request limit including form overhead. Send shorter batches if necessary. It checks the format, URL syntax, duplicate sources, literal evidence and selected contradictions. It does not fetch links, verify rights, authenticate reporting or independently approve the answers. The sender must check those details. An original summary is labeled separately from an excerpt. Duplicate submissions cannot overwrite answers. Invalid batches roll back. A browser without cloud automation can submit the same form when signed in.

The trainer saves each personal article and the learner’s first submitted answers in its private database and existing checkpoints. Opening a passage records exposure. Archive hides an article without deleting progress. Personal reading never populates the approved Assessment or simulation catalogs, recommendations, Teacher Preview or the public demo. No inference or speech provider is called by this importer. Deploy the regular learner code package only. Migration 0004 adds the article and connection tables.
