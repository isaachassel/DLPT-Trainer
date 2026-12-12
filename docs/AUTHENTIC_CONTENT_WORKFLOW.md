# Authentic content import and review

Implemented on `codex/authentic-assessment-expansion`. Nothing in this workflow publishes to Hugging Face, WordPress, or GitHub.

## What changed

- Imported `ru-authentic-revision-2026-12-04`: six Russian reading passages, six original listening recordings, 36 questions. MP3, original OGA, source snapshots, SRT/VTT, translations, per-option reasoning, evidence and differing licenses are retained under the immutable `versions/v1` directory.
- All twelve new items remain native `draft` (the supplied `draft_teacher_review` value is retained in provenance and the original record). They are not diagnostic-eligible. Technical validation is not teacher approval or empirical calibration.
- At Isaac's explicit request on December 12, all twelve original Russian pilot passages are **retired**, absent from current teacher selection, and excluded from assessment selection. Their source files and exact pre-retirement package snapshots remain archived. The instructor praised the content and requested longer higher-level context; this retirement is the owner's replacement decision, not a recorded teacher rejection.
- Chinese content and all 66 previously approved bundled passages are preserved. Teacher preview now contains 24 drafts / 71 questions: 12 Russian replacements and 12 Chinese pilots. The scored bank remains 66 passages / 156 questions until explicit review and snapshot building.
- Central English-basis maximums live in `data/specs/passage_limits.json`. Levels 0 and 0+ retain their existing generation specifications. Original-language counts and actual source-audio duration remain separate from English translation words and English-rendition duration.
- Assessment routing prefers authentic original material **within the nearest eligible difficulty band**, keeps passage question groups intact, and estimates reading/listening/answering time before selecting another passage. Profile history is no longer silently discarded to refill an exhausted diagnostic.
- Completed reviews include full text/transcript, translation, highlighted evidence, original option explanations after shuffling, timestamp replay and credits. No completed-review HTML is returned while a test is active.
- Responses now retain language, skill, ILR, topic, question category, text length, audio duration, listening format and authenticity. Profile histories receive a passage-level practice schedule; old histories load with defaults. Missed reviews are due in one day, successful reviews at 3/7/14/30 days. This is a simple practice heuristic, not Anki SM-2 or calibrated learning prediction. Previously exposed material stays excluded from fresh diagnostic evidence.

## Run locally

PowerShell from the repository:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-content-import.txt
.venv\Scripts\python.exe scripts/prepare_teacher_preview.py
$env:GRADIO_SERVER_NAME='127.0.0.1'
$env:GRADIO_SERVER_PORT='7873'
.venv\Scripts\python.exe app.py
```

The main menu keeps Language test and Teacher preview separate. Teacher preview opens the chosen passage automatically. Draft answers are intentionally public within this development preview; exposure families are remembered in the same browser. This anonymous memory is not cross-device identity or a secure anti-cheating mechanism.

The trusted instructor workbench runs separately on loopback:

```powershell
.venv\Scripts\python.exe instructor_app.py --reviewer "Isaac Hassel" --port 7875
```

This is a local maintainer tool, not a hosted role-based login system. It is not included in the deployment ZIP. Do not proxy it publicly; a future shared reviewer service needs authentication and authorization. Its callbacks are private in Gradio's API listing, which by itself is not an access-control boundary.

1. Select a passage (retired items are labeled for archival inspection).
2. Inspect the source, proposed level, measurement warning, translation, questions and licenses. For an exercise, choose **Load practice without answers**, answer the whole passage, then submit. The key already viewed in instructor preview makes this exposed practice; it never updates a proficiency estimate.
3. Under **Record review decision**, set draft / pending review / approved practice / approved diagnostic / needs revision / retired. Edit provisional ILR, authenticity, mono/dialogue format and a measured English-rendition duration when available.
4. Add notes. Approval requires named content/rights review; diagnostic approval additionally requires measurement review, including a documented exception if an English listening rendition has not been timed. No automatic releveling, truncation, slower playback or text padding occurs.
5. Save. Exact before/after records are stored in the package's `reviews/<item-id>/` directory. A stale tab cannot overwrite a newer decision. Reimporting unchanged source preserves these human decisions.
6. **Build local diagnostic snapshot** explicitly merges only approved diagnostics into the local assessment manifest and applies revocations from these review packs. Restart the local demo to load it. This does not publish anything.

Local teacher comments are stored in `storage/teacher_feedback/feedback.sqlite3` (Git-ignored); they are never sent to production from a local preview. Hosted comments still use the existing WordPress inbox. Editorial comments and content approval remain distinct.

## Future packages

Use the supplied `1.0.0` interchange format: `bank.json`, `schema.json`, `MANIFEST.json`, stable passage/question/option IDs, complete English translations, source and license URLs, evidence units, and local audio with hashes. Keep every item an uncalibrated `draft_teacher_review` with `diagnostic_eligible=false`. The current supplied schema specifies Russian; an equivalent schema can support the native `zh-CN` language code. Keep single-speaker / dialogue format explicit and leave unknown English timing null.

```powershell
$env:PYTHONUTF8='1'
.venv\Scripts\python.exe scripts/import_authentic_package.py "C:\path\new-package.zip"
.venv\Scripts\python.exe scripts/prepare_teacher_preview.py
.venv\Scripts\python.exe scripts/audit_content.py
```

The importer checks archive paths and checksums, JSON schema, English counts, stable relationships, all option explanations, exact evidence references, cue bounds and decoded audio duration. It stages validation before replacing the native manifest. The archive's Python/HTML files are preserved as source artifacts, not executed by the importer or shipped to learners. The default destination registers the pack in `data/specs/review_packs.json`; restart running apps to reload the catalog.

Repeat imports of the same version return the existing package without changing review decisions. A changed source requires an explicit `--version 2` (or higher); the earlier source and native version are retained and the new version returns to draft. Use the same package and item IDs for an intentional revision. Unknown fine-grained question skills remain in `comprehension_skill`; review the coarse routing-category mapping before approving a new taxonomy.

## Measurement and audit

The instructor's table is working guidance, not independently verified official DLPT policy. Values are **maximums**, not target lengths or minimums. Reading uses reproducible English word tokenization. Listening reports actual original recording seconds but remains unresolved until an English rendition is measured or a reviewer records an explicit interpretation/exception.

The audit flags higher-level passages below half the applicable numerical maximum as a local context-depth heuristic. A short flag does not fail an item or change its ILR. Missing English translations and unknown listening format/timing are explicit, never estimated into compliance. The Pochinok recording is about 61 seconds, above the table's numerical 60-second monologue value; its English-based compliance is still unresolved.

See [the audit and inventory](reports/authentic-expansion-2026-12-12/CONTENT_AUDIT.md), with machine-readable CSV/JSON alongside it. Counts exclude duplicate archived versions, but explicitly include retired pilots. Shared source URLs can be collection landing pages; related-source flags are not proof of duplicated wording. Source families already protect related Chinese clips from repeated diagnostic exposure.

## Scoring and study limitations

The existing provisional Bayesian engines are retained. Reading/listening estimates stay separate. Four-choice guessing is modeled, and passage-shared evidence is discounted (simulation) or integrated over a shared difficulty offset (assessment mode). ILR labels seed difficulty; they are not calibrated item parameters. Conditional uncertainty does not capture unknown systematic labeling error. A single passage cannot establish a stable band, and no result represents official DLPT/ODA scoring.

The approximately 30-minute demo budgets original reading time, the actual two listens, and question-answering time. These scheduling estimates are intentionally separate from the instructor's English-basis compliance rules. Timer expiry and content exhaustion remain explicit. Practice schedules are stored for profiles supported by the existing storage layer; this branch does not introduce new hosted accounts or merge the separate vocabulary app.

## Release preparation (not deployment)

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts/package_demo.py
.venv\Scripts\python.exe scripts/package_teacher_feedback.py
```

The deployment ZIP allowlists app code, specifications, approved bank audio and the explicit public teacher catalog. It excludes source archives, the workbench, local feedback, profile histories, secrets and original answer-bearing contributor HTML. On a separately authorized release, update the WordPress feedback plugin's catalog together with the Space: new passage IDs and content hashes otherwise fail the production inbox's exact-version checks. Keep existing source-credit disclosures and independent-practice limitations.

For technical browser QA without approving real content:

```powershell
.venv\Scripts\python.exe scripts/preview_authentic_demo.py --port 7876
```

This visibly labeled fixture uses a temporary bank, local audio, one complete passage per test and temporary session storage. Choose Russian / level 2. It never modifies the real approval records or live demo.

## Next acquisition priorities

Review the 12 replacement Russian items and the 12 Chinese drafts first. Acquire additional independent source families across all bands, particularly authentic beginner content and extended higher-level monologues/dialogues that support inference and competing viewpoints. Add complete English translations to older items and agree on listening measurement interpretation. Then pilot with representative learners, inspect question/distractor behavior and compare with external proficiency evidence. There is no passage-count shortcut to a validated proficiency estimate.
