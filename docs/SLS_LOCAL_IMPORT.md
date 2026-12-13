# SLS Russian listening collection — local integration

This additive import runs on `codex/authentic-assessment-expansion`. It does not publish the SLS materials, alter the public assessment manifest, move the earlier drafts into testing, or reset existing learner progress.

## Imported inventory

| Instructor level | Passages | Questions |
|---|---:|---:|
| 2 | 29 | 87 |
| 2+ | 30 | 90 |
| 3 | 30 | 90 |
| Total | 89 | 267 |

The 89 original MP3s have distinct SHA-256 hashes and decode successfully. Each has its matching Russian transcript and three original English questions. Recorded source durations range from 61.048 to 170.919 seconds. Source levels, punctuation, options, keys, explanations, full source feedback, and recordings are preserved. Choices retain source order so embedded letter references remain correct. Original Roman-numbered stems are retained in metadata alongside the supplied display stems.

With the local collection enabled, the approved bank has **155 passages / 423 questions**, including **113 Russian listening passages**. The existing 66 scored passages, 24 teacher-review drafts, retired archives, Chinese content, profile histories and session files remain in place. The restricted SLS collection is not included in the public teacher-preview catalog.

## Approval and exceptions

Approval and trainer-use permission are recorded as **reported by Isaac Hassel from Dr. Zhang**, not as an independently verified public license or official score certification. These items are enabled for diagnostic and practice use locally. The code's MIT license does not cover the supplied materials.

- Exercise 22 stays in the private instructor archive, unscored and unplayable. The source linked exercise 21's recording to a different transcript. A verified replacement and explicit new import decision are needed; no retrieval or synthetic substitution occurs.
- Exercise 35 occurs once in the active bank despite its duplicate source index entry.
- Exercise 65, question III retains the supplied answer supported by the written explanation. Its UI marker was absent. The key stays in the private collection.
- No English translations, English rendition timings or timestamp-aligned evidence were supplied. They remain unavailable. Speaker format remains unknown; an interview title is not used to infer it.
- Teacher approval preserves the original lengths and wording. The private receipt records missing evidence-span checks on all 89 items, source transcript notation on 10, one answer-wording heuristic and one legacy listening word-limit exception. Structural IDs, four unique choices, key consistency, original hashes, transcript linkage and operational status still have to validate.

The approximately 30-minute budget uses actual source duration, configured playback count and response time. A group of three questions remains one testlet; the existing correlated-evidence/guessing treatment remains in place. ILR labels are instructor-assigned provisional difficulty inputs, not calibrated IRT parameters. This does not create official DLPT estimates.

## Private files and repeat imports

The original ZIP remains in Downloads. The extracted archive, instructor files, raw answer data, native manifest and import receipt are under Git-ignored `storage/private_content/sls/`. Only `source/bank.json` is read as an active item feed. Other JSON files are never enumerated as potential items.

Approved recordings are copied byte-for-byte to Git-ignored `data/assessment/audio/private_sls/`, using opaque hash filenames. Neither private directory is included in the deployment allowlist. The public packager also rejects restricted items accidentally inserted into the public manifest. Keep a private backup of the source ZIP; cloning Git alone cannot restore this collection.

After extracting the source safely into the private source directory:

```powershell
.venv\Scripts\python.exe storage/private_content/sls/source/validate_package.py
.venv\Scripts\python.exe scripts/import_sls_package.py storage/private_content/sls/source
```

The importer checks checksums, relationships, declared approvals, the three exceptions, transcripts and decoded durations before installing the manifest. A repeat import verifies integrity and returns the existing bank without overwriting local review edits or revocations. Changed source requires an explicit future version migration; it cannot silently replace the bank. The importer never calls a network service or ElevenLabs.

## Run locally

On Windows, double-click **Start SLS Trainer.cmd** in the project folder after a restart.
It opens the trainer in your default browser when ready. Keep the console open while
studying and press Ctrl+C there to stop the server. If the server is already running,
just visit the local URL below. A bookmark alone cannot restart a stopped server.

For a terminal launch without opening a browser automatically, run

```powershell
.venv\Scripts\python.exe scripts/preview_sls_demo.py --port 7873
```

Open `http://127.0.0.1:7873/`, choose **Language test → Russian → Listening → Advanced practice · Level 2**. The ordinary adaptive selector prefers approved authentic content within the eligible band; lower-band existing passages remain available when needed.

The launcher opts in with `DLPT_LOCAL_SLS=1`, binds to loopback and disables Gradio sharing. Hosted mode ignores the private collection and blocks its recordings. Normal `app.py` without that environment variable uses the unchanged public bank. No account, browser login, API key, remote fetch or TTS fallback is needed for original preset playback.

Gradio keeps answer-bearing state on the server. Before submission the learner sees neutral instructions, prompts/options and playable media, not source titles, transcripts, keys, explanations or links. The existing assessment policy continues to withhold feedback until the whole test ends, which is stricter than releasing it after an individual testlet. Completed review then includes the original transcript, every option explanation, complete source feedback and source links. Exposure is recorded when a passage is shown and retained with profile history where the existing profile layer supports it. This anonymous demo does not add cross-device accounts or secure anti-cheating guarantees.

Private source folders, the bank manifest, histories and checkpoints are blocked from the file-serving route. Local files remain accessible to the computer's owner. This is server-side answer protection, not a client-only hidden-key design.

## Verification

The supplied validator passed: 89 playable / 267 scored; 1 held / 3 unscored; 90 archived transcripts; 270 source keys; 269 corroborating source markers. A second native import reported unchanged, with zero duplicates. Tests use invented fixtures in Git; additional real-content checks run only when the private collection is present.

On December 12, 2026, the full suite passed with 526 tests passed and 5 skipped. The local practice and assessment selectors each returned all 89 SLS passages. A four-passage run through the demo callbacks graded 12 questions and returned all 12 instructor feedback sections. Separate checks exercised a real testlet at each supplied level. A browser check played the full original recording twice and graded the isolated passage 3/3. No translation or timed evidence was invented.

The browser receives opaque playback and exposure identifiers so the original widget code stays server-side. Only a fully submitted restricted passage gets a review snapshot and source credit. If time runs out between scoring and selecting the next passage, the report retains the submitted answers. Unfinished playback does not trigger automatic grading. Tests cover both cases. The public archive was checked for private audio hashes, source IDs and transcript text, and contained none of them.

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts/package_demo.py
```

For an isolated one-passage browser check with temporary progress:

```powershell
.venv\Scripts\python.exe scripts/preview_sls_demo.py --port 7876 --qa-one-passage
```

Select Russian / Listening / Level 2. This uses the actual approved source, unchanged, and does not alter real user progress or approval records. No deployment is part of this task.
