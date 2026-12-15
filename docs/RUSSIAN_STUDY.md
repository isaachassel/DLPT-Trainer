# Local Russian training and evaluation

The December 14, 2026 private update adds **Russian study** to the local menu. The existing language test and public teacher preview remain separate. The new queue is private. No instructor decision deploys content or establishes an official score.

## Using it

* Double-click **Start SLS Trainer.cmd**. Choose **Russian study → Training**, select 2, 2+ or 3, and start. Listen or replay, answer the complete set and submit. The review includes the original recording, transcript, answers, explanations and source credit. Repeat the recording or choose another activity. **My progress** counts repeats separately from evaluation results.
* **Targeted drill** suggests the level and skill with the most recorded misses, or you can choose a skill. The nine offline examples are fixed, introductory exemplars. These drills never add evaluation evidence. The SLS source labels most questions generically, so finer skill labels are heuristic. The underlying question and original skill label remain intact.
* Double-click **Review Russian Passages.cmd** for the private instructor interface on http://127.0.0.1:7875/. Set a temporary password at the console and sign in as **instructor**. Select a collection, then a passage. Opening an item makes it ineligible for fresh assessment on the same profile. Use a separate profile only for a different learner. The public Teacher preview button cannot access this queue.
* The new evaluation pool starts empty for learners. After approval, launch a signed-in pilot from the project folder with the command below. Use the username **learner** and the temporary password you set. Open **Russian study → Fresh evaluation**. Select one skill and starting level. Previously viewed or abandoned material stays excluded. If no unseen eligible content remains the activity stops without assigning a level from insufficient evidence.

~~~powershell
.venv\Scripts\python.exe scripts/preview_sls_demo.py --pilot --profile student01 --port 7874 --open-browser
~~~

Each process serves one local profile. The default is local. Supply the same stable profile name to review and study for the same person. This is a single-machine development environment with loopback binding and temporary access credentials. Multiuser authentication, cross-device history, and protection against someone with filesystem access are outside this local implementation. Keep the machine and working directories private.

## Instructor decisions

Approval requires a named reviewer, notes, confirmed rights and credit, language and translation review, independent key verification, level and evidence review, an overlap check and instructor sign-off. The historical newspaper advertisement requires separate clearance. Listening pilots require aural and transcript checks plus a positive measured time for a complete English rendition. The same applies to releasing practice variants. Approved SLS recordings retain their existing training exemption. Reading uses the complete English word count. Original Russian duration is a separate measurement.

| ILR | English reading words | English monologue seconds | English dialogue seconds |
|---|---:|---:|---:|
| 0+ | Unspecified | Unspecified | Unspecified |
| 1 | 60 | 30 | 45 |
| 1+ | 90 | 45 | 60 |
| 2 | 250 | 60 | 80 |
| 2+ | 300 | 80 | 100 |
| 3 | 400 | 100 | 120 |

Mark an item **Needs revision** or **Reject** to remove it from eligibility. A revision flag preserves immutable source material. Actual source edits require a new verified release. Recheck full English length after edits. Earlier holds take precedence. Reviewers can link confirmed parallels by entering the other item IDs before saving. These links persist across reimports. Check prior FSI, SOLT, Tatoeba and other outside study manually. Text comparisons cannot identify all semantic paraphrases or unknown speakers.

Offline evaluation review exports are optional. Import only the exported notes JSON. The importer verifies hashes, option IDs and recommendations and reserves the entire exported set for the reviewing profile because the offline file does not reliably identify every passage viewed. Recommendations never grant pilot access.

~~~powershell
.venv\Scripts\python.exe scripts/russian_update.py notes --profile local --notes "path\to\review.json"
~~~

## Private import and rollback

Use the project virtual environment. Extract the trusted ZIP under the Git-ignored storage/private_content folder, preserving the Russian_Trainer_Update directory. Put FFmpeg on the current shell's PATH for validation. Run these commands from the project root.

~~~powershell
$env:PYTHONUTF8 = "1"
$python = (Resolve-Path .venv\Scripts\python.exe).Path
Push-Location storage\private_content\Russian_Trainer_Update
try { & $python validate.py --decode } finally { Pop-Location }
if ($LASTEXITCODE -ne 0) { throw 'Package validation failed' }
& $python scripts/russian_update.py import
& $python scripts/russian_update.py import
~~~

The importer pins this release's manifest and checksum list. Only the five specified feeds are ingested. A different release needs a new integrity review. All IDs, source records, declared tiers, evidence, original flags and provisional levels remain on the server. The catalog reuses the six December recordings by source ID and hash and 89 previous SLS files where installed. No download or speech synthesis fallback exists.

A single SQLite transaction installs the five feeds in storage/private_content/russian-study.sqlite3. Tables store installation state, source items and questions, content-addressed media, exposure identities, profile exposures, attempts, review revisions, recommendations and a quarantine log. The active SLS projection sets diagnostic eligibility to false. Its original permission snapshot and old checkpoints stay intact for history. Even a directly loaded legacy SLS manifest cannot enter the diagnostic selector. Active old forms containing SLS are retired. There is no migration of existing user JSON files.

Run **.venv\Scripts\python.exe scripts/russian_update.py rollback** to disable this release. This is a logical rollback. It keeps files, reviews, exposure, and attempts. Reimport to enable again. Restart the local server after changing installation state. Reimport preserves instructor decisions. A conflict rejects the transaction and logs quarantine separately. A damaged asset fails closed. Store the original private delivery, SQLite database, and linked media securely. The earlier encrypted SLS GitHub snapshot does not contain this update or the new progress database.

## Delivery and scoring

The instructor page is available only on a separate authenticated server. The learner receives a neutral presentation with four English options and Russian text or inline audio. No file path is sent. Gradio server state associates the displayed choices with stable IDs. Training retains source order. Pilot options shuffle by option ID. The server requires complete answers, rechecks eligibility, and rejects duplicate tickets. The final pilot report gives aggregate skill results and attribution, with no answer key.

Exposure is committed before delivery. Identity links include explicit family IDs, original/alternate IDs, normalized Russian text across skills, source URLs and media hashes. The selector avoids shared known speakers within a form and balances domain and skill near the target difficulty. All questions from one passage enter one Bayesian update using the existing guessing floor and shared passage offset. Separate skills use separate estimates. The local pilot stops at six passages, exhaustion, or posterior SD at most 0.55 after four passages across at least two levels. The last two conditions on length and level variety also gate the rough estimate and its 90% model range. This is an uncalibrated study estimate.

Optional AI drills require --enable-drills plus provider settings in the launching process environment. The local launcher disables dotenv loading and ordinary generation. Explicit AI requests receive only a validated skill and level with fixed instructions. Local text matching rejects obvious overlap after generation. There is no bank search, retrieval or evaluation-based prompting. Synthetic outputs still need human quality review.

## Release inventory

Counts below are passages / questions. No private pilot content was activated at import.

| Bank | 0+ | 1 | 1+ | 2 | 2+ | 3 | First import | Repeat skipped |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| Reading evaluation | 6/6 | 6/12 | 6/12 | — | — | — | 18 added | 18 |
| Listening evaluation 01 | — | 6/12 | 6/12 | 6/18 | 6/18 | 6/18 | 30 added | 30 |
| Listening evaluation 02 | 6/6 | 6/12 | 6/12 | — | — | — | 18 added | 18 |
| SLS listening training | — | — | — | 29/87 | 30/90 | 30/90 | 89 updated | 89 |
| Alternate listening practice | — | — | — | 1/3 | 3/9 | 2/6 | 6 added | 6 |

All five feeds had zero quarantines. The 66 evaluation drafts have 138 questions in 63 families. All 48 listening evaluations need English timing. All six alternates remain private pending review. Reading coverage ends at 1+ in this update. Training lacks lower-level SLS and reading material. Exercise 22 stays held, 35 is unique, and the missing marker exception on 65 retains the documented source key.
