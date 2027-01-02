# Russian learner portal · integrity release

## Public test exclusions · January 2027

Keep `data/specs/public_allocations.json` append-only. It tracks public test
IDs, source families, content fingerprints, recording hashes and source URLs
even after retirement. Deploy the updated ledger to the private trainer before
publishing new test material. Restart the service to reload the ledger.
The twelve transferred daily recordings keep their original rows for history
and idempotent batch imports. Eligibility excludes matching and linked sources
from fresh, repeat and weekly Assessment. No learner records are deleted.
The public test package carries no weekly or instructor recordings.
The ledger contains the original 48 authentic allocations, including 12
superseded beginner items, plus 12 practice-only everyday scenarios. The
five spoken English introductions are shared interface assets with no
assessment identity. Scenario identifiers, script fingerprints and audio
hashes remain excluded even if the public practice bank changes again.


The [signed-in trainer](https://isaachassel-dlpt-trainer.hf.space/) is separate from the public demo, Mandarin and the instructor approval tools. These rules apply to the Django portal. The existing WordPress sign-in link continues to point to the protected Space.

## What changes for a learner

* **Simulation** uses original approved SLS recordings with all three original questions in source order. The 89 eligible passages include 29 at level 2, 30 at 2+ and 30 at 3. No eligible reading currently exists. Exercise 22 stays held, the duplicate at 35 remains collapsed and exercise 65 question 3 keeps the instructor's written-feedback key. The other evaluation collections remain reserved for the existing private approval process. Their approval decisions alone do not establish professional question provenance.
* The account sees only remaining counts, estimated capacity and starting levels. Opening a passage reserves the entire source even before playback. Two listens within the same assignment, resuming it and reviewing a submitted answer remain possible. Ended or abandoned assignments never replenish stock. Use **Heard a recording outside the trainer?** with an exercise number to exclude an additional source permanently for that account.
* A timed simulation begins at the selected level, then selects unseen professional items close to the estimated ability. The existing Bayesian estimator integrates a shared passage difficulty offset and a 1 in 4 guessing probability. Labels are provisional. Every report recalculates using valid items once per family. The target is 12 questions, with a 30-minute limit and earlier stopping on exhaustion or sufficient precision. With fewer than three contributing passages there is no level estimate. The 90% interval reflects model uncertainty only. This is independent practice and does not reproduce official scoring.
* **Assessment** launched daily listening with five independent archival VOA reports (two at 1+ and three at 2). Reading awaits independent approval. The 20 old Sprint excerpts share 17 SLS parents and remain in submitted history only. Each new listening passage plays twice at original speed with a beep in between. Both plays count as a single assignment. Evidence, translations and sources appear during review. Repeat rounds are assisted. The inventory excludes active queues, previous exposure, missing or damaged media and invalidated questions. Aim for 15 spares after today's five.
* **Drill** supports five-passage blocks or individual practice. The 80 fixed examples cover 13 focuses. Event status, cause and effect, and scope and qualifiers each have ten examples. The remaining focuses each have five. These examples have fixed difficulty. AI writing uses the requested level. New recordings require opt-in speech use.
* Starting a drill or advancing a block excludes previous assignments for that learner, including unfinished attempts across levels and both skills. The trainer compares source identifiers, normalized scripts and a question with its choices in any order. It can still miss a complete paraphrase. Resuming a block keeps its current passage. **Practice again** explicitly repeats an approved saved recording without provider calls.
* When writing or review fails, only unseen, validated alternatives are eligible. Before opening a block, the trainer checks whether unseen alternatives plus the remaining writing budget (three requests per new item) could fill five slots. Generation, validation or speech can still fail mid-block. Submitted answers are retained. Old unverified attempts remain historical and cannot drive a diagnosis.

## Exposure, reporting and corrections

Migration 0003 creates private source versions, exposures, validation records, reports and decisions. It backfills the signed-in owner's passage assignments including unfinished attempts. The earliest system did not record every listen, historical preview or individual replay. Only a recorded start or a saved reflection is used to infer those events. No anonymous histories are merged. Future assignments, opening reading material, first and second play, review, expanding transcripts, evidence playback and teacher preview are tracked. Browser playback events are best effort. Assignment is the durable exclusion even when an event is lost.

Use one stable exposure_family_id for the underlying report across all clips, re-encodings, modalities, edits, translations, and IDs. Include source_passage_id when derived. Explicit family and parent links, source URLs, database identities, normalized text, overlapping text spans and audio hashes form a transitive group across old and new content versions. This is not acoustic fingerprinting. A short edited clip with changed text and missing lineage can escape matching. Reject uncertain provenance at intake. The hosted process has one serial worker and SQLite IMMEDIATE transactions. Do not scale replicas against independent copies of these checkpoints.

In **Answer review**, choose **Report a problem**, select a category and optionally explain it. Reporting preserves the score and private reflection. Only authorized staff on a private installation see /editorial/. Teacher Preview has no editorial privileges. The single-owner hosted pilot keeps its learner account non-staff. Reports persist there but adjudication requires secure staff access on a private installation with the relevant database and media. No account was elevated.

1. Open the version group, compare the original text, audio, choices, evidence, key, learner selection, validation and related reports. A new report is pending until decided.
2. Record a reason with PENDING_REVIEW, CONFIRMED_VALID, CONFIRMED_DEFECTIVE or RETIRED. Suspected SLS problems go to the instructor. Never replace the original key or invent questions.
3. Defective, retired and corrected versions lose that question from both the numerator and denominator, estimates and recommendations. Questions with no valid observations show no score. Repeated decisions do not subtract twice. Raw answers, exposure and notes remain in place. An invalid question also prevents future assignment of its entire passage.
4. For internal material, change the source package, retain the stable ID and family, repeat both reviews and approve the new digest before marking the old question CORRECTED. Historical answers use the original version. An unfinished outdated activity closes or moves submitted answers into review.

## Validation

Format checks include four unique choices, IDs, key, explanation, literal quotes, fact references, timestamps where applicable and content consistency. Targeted logical checks cover timely service versus any service, population shares, by versus to, modality, negation, chronology and attribution. These are guardrails against common mistakes, not a complete Russian parser.

A separate solve sees only Russian, the English question and the four choices. It must identify one supported answer with evidence and explain each alternative. An editorial pass reviews the entire item including rationale, facts, translation, blind findings, plausible distractors and cross-question clues. Both must agree. A failed check withholds the item. The cached decision is tied to an immutable canonical JSON digest and policy ru-qc-1. Generated speech is stored separately with a byte hash. Text checks do not certify synthesized pronunciation.

New AI drills use separate requests to the same configured model. There is one drafting attempt per new question, with no automatic retries. Each of drafting, solving and editing reserves a writing request before calling. Failures count. Only original synthetic content may enter these calls. Never send private material, account data, learner notes or instructor files. Separate model calls can share errors. Fixed drills have a frozen answer-text and Russian evidence ledger from shuffled solving, plus a check against the exact reviewed explanation and question. This is a Codex review, without a second human or model. Two wording fixes concern a train departure and a route via a market.

The temporary single-owner ceiling is 20,000 speech input characters per rolling 24 hours until January 2, 2027 at 19:00 UTC. The default returns to 3,000. PORTAL_VOICE_SPRINT_UNTIL=0 ends the exception early. The independent writing cap remains 10 requests per rolling 24 hours. With less than three remaining the trainer can use existing exercises.

## Weekly news review

Deploy the reservation-aware worker before adding weekly bundles to the private bucket. Verify the updated assessment screen first. Stage a complete set of four 1+ and six level 2 reports. In a temporary copy, check the ten unseen recordings appear in the benchmark, the daily count stays the same, and the same bundle adds zero on repeat import. Never start a live learner attempt for testing.

Only independent news can qualify. Prefer lesser-known local reports whose outcome is hard to predict. Avoid iconic events, prominent international incidents and stories whose resolution is widely known. Write four equally credible choices per question. Vary a particular actor, location, action or timing while keeping the setting realistic. Reject implausible combinations, mismatched scale, giveaway absolutes and clues between questions. Apply the usual audio, rights, evidence and blind solving requirements first.

1. Run `python manage.py import_practice private/batch/package.json --weekly-packet private/batch/weekly` with the original private package. Supply a new output directory. Keep the two files separate and private.
2. Give only `cold.json` to a fresh reviewer who has never seen the source, keys, transcript, audio or previous reviews. Use someone other than the author, solver and editor. Ask them to fill each response without research. They must explain each of the eight options from a general listener's perspective. One easily eliminated option, recognizable incident or answer inferable from general knowledge or another choice fails the passage. A lucky guess alone is insufficient evidence of a clue.
3. Give `editor.json` and the source package to the editor. The ordinary editor may do this part. Require the rationale for the story's obscurity, a decisive recorded detail for each question, and an independent realism check on the alternatives. Each reviewer fills in their identity, booleans and reasons. Keep the tickets unchanged. These are reviewer attestations. The software cannot verify what a listener knows.
4. Run `python manage.py import_practice private/batch/package.json --weekly-results private/batch/weekly` after ordinary approval. A failed weekly review leaves existing ordinary practice intact. Set `weekly_only` to true on a dedicated benchmark record before staging. It stays out of practice even if review fails and cannot be released without a passing weekly decision. An incomplete packet cannot pass. The decision is bound to the exact source version and policy. Correct a rejected item by revising it and repeating review. Existing practice batches do not acquire weekly approval automatically.
5. Export the batch normally. The protected importer rechecks reviewer separation, tickets and decisions. Reimporting a matching item does not add a second passage. The setup page counts only unseen, reviewed news matching the length and question rules. Check availability before Sunday.

## Private listening delivery

Use the full local private catalog for overlap detection. Stage and obtain both exact-version decisions as described below. Keep the batch, review files and all media under ignored private storage. Do not include any of them in the Space application archive. Local activation alone does not change hosted inventory.

1. After approval, run `python manage.py export_listening private/batch/package.json private/out` with the same PORTAL_DATA. Use an existing empty private destination. Export only explicit options in the exact approved record format. Export requires the recorded rights and media decisions, current validation policy, eligible family and two reviewed listening questions. The export contains just the selected authorized records, review evidence and MP3s. Verify the contents before transfer.
2. With authorization, upload only the new `listening-<sha256>.json` to the root of the trainer's **private** mounted bucket. Keep the filename. The private bucket is a trusted administrator boundary. The checksum detects corruption, it does not authenticate reviewers. Do not share write access or add a public upload route. Never replace the account seed or any checkpoint.
3. On the next authorized startup the protected single worker restores progress, syncs protected identities, then validates and installs new batches before saving a checkpoint. A malformed bundle rolls back its database changes. An identical current version can receive a first weekly review without changing content or progress. Retired records stay retired. Conflicting versions cannot silently replace earlier answers. Retain the batch and source MP3s in private backups. For corrections use the ruling and version workflow, never erase history or mint a fresh family.
4. Verify the signed-in setup counts without beginning a learner passage. Test actual playback and full review using an isolated test installation. Record new, active, assigned and remaining counts separately. Keep account-specific information outside Git.

## Future imports

Use [the two complete examples](../examples/practice-1.json) as a UTF-8 JSON template. They are intentionally fictional, stageable and barred from activation. A package is an object with schema **practice-1** and a nonempty **items** array. The management command runs on a private installation. The original source importers continue to work for their own collections. They do not approve new Assessment questions automatically.

* Each item needs id, exposure_family_id, optional source_passage_id, activity (assessment or drill), source_collection, language ru, skill (reading or listening), provisional_ilr, source, facts and questions. Use independent_reading, independent_listening or independent_news for new authentic content. Include the source title, HTTPS url, attribution, origin independent and rights_status cleared_private only after actual clearance. Supply a faithful english_translation. No original SLS items or derivatives. No invented news or unlicensed reposts. A reading item uses body. An imported drill has a body and one question.
* Listening assessment uses transcript with text and verified true. Supply audio with path relative to the package folder, sha256 of original MP3 bytes and duration_seconds. For every question include evidence as an array of objects with start_seconds, end_seconds and quote_ru matching the exact supporting evidence. Verify timestamps against the recording. Include reporting_style, environment, ambient_category (background noise), estimated_wpm and session (set number) for news. Prefer natural speech around 150–190 wpm as appropriate. News requires two independent questions.
* For [weekly benchmarks](LEARNER_PORTAL.md#weekly-russian-listening-benchmark), target authentic recordings around 40 seconds at 1+ (minimum 35) and 55 seconds at 2 (minimum 45). Use one distributed factual question followed by one focused detail question. Set the record's `listening_format` to `dialogue` only for an actual exchange. Supply `english_rendition_seconds` only if measured in English. Otherwise the benchmark estimates the duration from `english_translation`. Shorter clips remain useful for daily practice.
* Each fact requires id, category, quote_ru, interpretation, numbers_units, qualifiers and related (array of IDs). Optional timing is [start, end] in seconds. Use exact contiguous quotes, original units and separate factual claims. Each question has a stable id, skill (one of the labels in Drill), English stem, question_type, correct_option_id A through D and rationale. Supply either four design entries as shown in the examples or four options with id, text, fact_ids and, on each wrong choice, distractor_type and optional secondary_distractor_type. With explicit options, provide evidence_ru matching the key fact quote. Designs use fact_id and a paraphrase for each altered fact. The key can use the fact interpretation directly. The importer expands designs before validation.
* Use the exact codes from CLASS in [quality.py](../portal/quality.py). For distributed_factual use at least three independent fact quotes and two error types. Vary actor, number binding, chronology, scope and event status across choices. Include a second complementary question with a different quote. Check that one question never reveals another. Reserve single-number sets for drills. The default long-run targets are 55% distributed_factual, 15% main_idea and 10% each inference, relationship and focused_detail. Override ASSESSMENT_MIX in Django settings with all five keys totaling 100. Small pools use available items. On a wrong answer the selected distractor determines the potential weakness. A single mistake is insufficient for a diagnosis.

### Offline review handoff

Run in the repository root with the correct private PORTAL_DATA configured. Use new output filenames. Keep all working files private.

~~~powershell
$py = ".venv\Scripts\python.exe"
& $py manage.py import_practice examples/practice-1.json --blind storage/private_content/example-blind.json
& $py manage.py import_practice storage/private_content/news/package.json --blind storage/private_content/news/blind.json
& $py manage.py import_practice storage/private_content/news/package.json --answers storage/private_content/news/answers.json --edits storage/private_content/news/edits.json
~~~

Give only the blind file to an authorized solver. A second authorized editor needs the package, source audio and the blind findings. Both responses are JSON objects keyed by the exact ticket string. A new version gets new tickets. The solver value has reviewer and result. The result contains outcome ONE_CORRECT_ANSWER, key, and findings for all four letters. Each finding has id, verdict (SUPPORTED, CONTRADICTED, NOT_STATED or AMBIGUOUS), quote (exact Russian) and reason. Reject NO_CORRECT_ANSWER, MULTIPLE_CORRECT_ANSWERS, INSUFFICIENT_EVIDENCE or AMBIGUOUS_QUESTION. The editor supplies a different reviewer, rights_checked and media_checked booleans plus result with explanation_correct, translation_faithful, facts_grounded, coherent, plausible_distractors, no_cross_clues, uniquely_justified and notes. All checks must pass. Names are attestations, not cryptographically authenticated identities. Approval is per passage. A later item failing does not undo earlier approvals.

For ChatGPT or a contributor, supply the example and schema above. Ask for draft JSON only, no fabricated sources or review decisions. Review the lineage and rights locally before sharing any material. Do not include private learner or instructor records. Prepare real content on the intended private installation. A local import does not synchronize to the Space. Never overwrite live checkpoints with a local learner database.

## Audit and migration runbook

Stop local writers and keep the original environment and source media. For local use, make a private backup of the entire configured PORTAL_DATA directory including the SQLite database, secret and teacher data, plus PORTAL_RECORDINGS and the course catalog. With writers stopped, verify that a restored copy opens and passes SQLite integrity_check. Keep backups outside Git. Do not use a live database file copy during writes.

~~~powershell
$py = ".venv\Scripts\python.exe"
& $py manage.py migrate --noinput
& $py manage.py integrity_audit --sync --output storage/private_content/audit.json --flags storage/private_content/flags.json
& $py manage.py integrity_audit --user ACCOUNT_NAME
& $py manage.py test portal --noinput
& $py -m pytest tests
~~~

The launcher also performs migration and sync. The audit defaults to a new account, makes zero external calls and writes no files without output options. Use fresh paths on a repeat run. Sync reloads private eligibility and retains prior exposures. Flags are candidates for review, never key changes. Counts of structural successes are basic field, option and mapping checks. Full approval additionally checks facts, evidence and independent signoffs. Null semantic findings mean unknown.

For an application-only release, run scripts/package_learner.py without --private. Deploy only the verified application bundle to the protected learner Space. On upgrade the single worker verifies the latest checkpoint, makes a read-back verified pre-integrity-v1.zip in the same private bucket when absent, applies migrations, refreshes source eligibility and saves a new checkpoint. Keep separate private backups of the two rotating checkpoints, signing material, course files and recordings. A backup in the same bucket does not protect against bucket loss.

For rollback stop traffic and the worker first. Preserve the current database, both current generations, any post-upgrade answers and media separately. Restore the pre-upgrade application and its matching verified database into an isolated environment. Verify sign-in, current generation, assignment counts, and audio. For hosted rollback restore the matching pre-upgrade snapshot into its original parity slot (even generation A, odd B) with no higher generation present, then restart the matching prior code. Do not silently discard post-upgrade progress. Reconcile it before reopening or prefer a forward fix. Reversing 0003 drops the new tables. Never do that on the only copy of reports or exposure data. The source catalog is not rewritten by the migration.

### December 19 release check

The following inventory used the local private course installation and an isolated account database. It includes separate source versions and review collections. These are not counts of distinct eligible simulation families. Live learner attempts and archived online generated drills were not exported or semantically reviewed.

| Collection | Passages | Questions | Disposition |
| --- | ---: | ---: | --- |
| SLS | 89 | 267 | Original professional mappings, audio and instructor metadata checked |
| Reserved reading and listening | 72 | 156 | Existing private approval workflow |
| Sprint 01 | 20 | 40 | Archive, 17 SLS parents |
| Previous Russian presets | 38 | 88 | Withheld |
| Russian Teacher Preview | 12 | 36 | Separate review |
| ALES | 119 | 474 | Supplemental archive |
| Fixed drills | 65 | 65 | Offline solve and wording checks |
| Total | 415 | 1,126 | All passed basic structure |

The 794 awaiting semantic review include retired, restricted and preview items. No independent human or external provider validation was run. The 267 professional questions retain their original source approval. 65 fixed questions passed the local content checks. Zero newly quarantined versions were found in this local snapshot. There were 108 quotation matching flags and 11 possible single-detail distractor sets. The ALES and built-in authoring keys concentrate on one position before display shuffling. Incorrect keys, missing or multiple defensible answers, incorrect evidence, poor diversity and contradictory rationales in the pending pool remain undetermined. A theoretical two-call check for all 794 would require 1,588 requests before retries. This is a dry run, not permission to send private sources to providers. Actual costs depend on provider and prompt size.

The five unlinked local exposure tokens refer to one anonymous source and remain separate. The local pre-upgrade account had no linked assignments. Hosted migration and inventory must be verified on the account's simulation setup page. Do not put learner identifiers, history or per-account inventory into the repository.

Regression coverage includes the 15-of-120 service example, targeted logic contrasts, both import examples, stale digests, option-level validation failures, migration, concurrent assignment, source reuse, reports, staff boundaries and score adjustments. Local browser checks used an isolated account to inspect choices, early stop, answer review, issue reporting and progression. The deployed package hash was verified against the protected Space. No live learner attempt or paid provider test is needed for those checks.
