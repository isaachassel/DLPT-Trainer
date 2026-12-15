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

The [December 14 update](RUSSIAN_STUDY.md) supersedes diagnostic use of this collection. The separate 66-passage assessment manifest and 24 public review drafts remain unchanged.

## Approval and exceptions

Approval and trainer-use permission are recorded as **reported by Isaac Hassel from Dr. Zhang**, not as an independently verified public license or official score certification. These items are enabled only for local training. The code's MIT license does not cover the supplied materials.

- Exercise 22 stays in the private instructor archive, unscored and unplayable. The source linked exercise 21's recording to a different transcript. A verified replacement and explicit new import decision are needed; no retrieval or synthetic substitution occurs.
- Exercise 35 occurs once in the active bank despite its duplicate source index entry.
- Exercise 65, question III retains the supplied answer supported by the written explanation. Its UI marker was absent. The key stays in the private collection.
- No English translations, English rendition timings or timestamp-aligned evidence were supplied. They remain unavailable. Speaker format remains unknown; an interview title is not used to infer it.
- Teacher approval preserves the original lengths and wording. The private receipt records missing evidence-span checks on all 89 items, source transcript notation on 10, one answer-wording heuristic and one legacy listening word-limit exception. Structural IDs, four unique choices, key consistency, original hashes, transcript linkage and operational status still have to validate.

Training permits replay and repetition. Instructor-assigned ILR levels are provisional. The three questions are graded together for practice and do not update an evaluation estimate.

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

Use the [current update importer and launch instructions](RUSSIAN_STUDY.md). The original importer above is only for restoring the older source archive. Its historical permissions never enable diagnostic selection. The retired single-passage diagnostic fixture has been removed.
