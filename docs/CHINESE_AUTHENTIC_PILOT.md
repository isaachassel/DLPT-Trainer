# Chinese authentic teacher-review pilot

Imported November 28, 2026 from `Chinese_Pilot_01.zip`, following its
`CODEX_IMPORT.md`. The standalone supplied `chinese_review.html` matches the
ZIP's HTML byte-for-byte. Neither HTML file is executed or used as the live
assessment engine.

## What is available

Choose **Teacher preview → Chinese** in the main menu at
https://isaachassel.com/language-test/. Russian remains available in the same
selector. Each language has six reading and six listening drafts: 24 passages
and 70 questions across both languages. Chinese adds 17 reading questions and
18 listening questions, six original MP3 clips, and 138 published transcript cues.

All Chinese records remain teacher-review drafts with `diagnostic_eligible: false`.
The approved 66-item scored bank is unchanged. `PresetBank` also rejects explicitly
diagnostic-ineligible records even if a local review status is later approved.
No provider credentials, generated speech, ElevenLabs credits or learner-data
migration are required. Public keys/transcripts are intentional for the review
screen, as authorized by the owner; these records never enter the learner test.

## Preservation and mapping

- The authoritative combined JSON, source manifest, selected research rows,
  corpus license, review document, and import instructions are retained under
  `data/content_packs/chinese-authentic-pilot-01/versions/v1/`.
- Native `package.json` retains every original item in `authoring_record`:
  IDs, families, questions, keys, all evidence, provenance and script variants.
- Mandarin `cmn` and script `Hans` map to the existing application's `zh-CN`
  identifier. This is compatibility with its Chinese content tokenizer and UI,
  not an assertion about country of origin or speaker accent. Original tags
  remain in provenance and source records. No pinyin appears beside passages.
- Simplified reading is presented alongside expandable original-script text.
  The second paragraph of `zh-r-schools` becomes a semantic four-column table,
  including the exact qualifiers 不早于, 按5月18日准备 and 尚未发布. Original
  source data retains the supplied literal newline escapes and pipe separators.
- Recordings are copied byte-for-byte; existing clip boundaries and normal speed
  are retained. No second cropping, re-encoding, denoising or TTS takes place.
  Evidence and transcript times use clip-relative seconds, not original offsets.
  Teachers can seek/replay using the timeline and shown cue times. SRT/VTT are
  preserved in `transcripts/` for later approved learner use.
- Natural source repetitions are retained. Generated-content padding checks still
  apply to synthetic passages. Markup exceptions are limited to documented,
  four-column authentic tables; rendering escapes all source text.
- Legacy numeric provisional difficulty fields use the project's existing label
  mapping only to satisfy its schema. They are not fitted parameters and these
  drafts are excluded from scoring. Listening targets originate from transcript
  review, not a completed auditory rating. Family IDs preserve three listening
  story groups, each with two clips; one family per test and intact testlets are
  covered by regression tests.

## Sources and verification

Reading comes from Chinese Wikinews, with supplied fixed revision/history links
and CC BY 4.0 attribution. Listening comes from
[Multi-CAST Mandarin v2211](https://zenodo.org/records/14859162), credited to Maria
Vollmer with Haig and Schnell as editors, under CC BY 4.0. Both the article
attributions and full corpus citation are shown in the review and packaged credits.
Source authors and institutions do not endorse these questions.

All six MP3s passed full decoding and checksum/duration checks. All 138 supplied
cue texts and original times matched the public v2211 corpus CSV after converting
its milliseconds to seconds. Direct HTTP requests to Wikinews were rejected;
primary article bodies, the school table and license information were inspected
using the web reader instead. This is source inspection, not independent rights-
chain or pedagogical certification. See `source_verification.json` for exact scope.
Teacher audition of intelligibility, boundaries, alignment and level remains pending.

## Reviews and revisions

The public preview remains read-only. Teachers send the item reference, question
number, requested edits and review decision to the owner. A trusted local operator
can retain the decision without changing scored eligibility:

```powershell
.venv\Scripts\python.exe scripts/review_content.py --package data/content_packs/chinese-authentic-pilot-01/package.json --item zh-r-schools --reviewer "Teacher name" --decision changes_requested --notes "Specific feedback"
```

Decisions may be `changes_requested`, `approved_for_pilot`, or `rejected`. Each
creates a new file linked to the prior decision hash, exact content/version and
named reviewer. These internal audit files are not shipped to the public app.
Approval records do not promote to diagnostic use. For wording changes, revise
the portable pack and re-import with a higher `--version`; prior records remain.
A separately reviewed future release would be needed for learner pilot practice.

```powershell
.venv\Scripts\python.exe scripts/import_chinese_pack.py C:/Users/isaac/Downloads/Chinese_Pilot_01.zip --output data/content_packs/chinese-authentic-pilot-01/package.json
.venv\Scripts\python.exe scripts/prepare_teacher_preview.py
.venv\Scripts\python.exe scripts/package_demo.py
```

Verification: 180 regression checks passed across imports, exact evidence, audio,
family exclusion, native validation, review audit, packaging, hosted safeguards,
and existing demo behavior. Local browser verified the school table, Chinese
playback with dotenv disabled, and language switching that clears old content/audio.
Release archive SHA-256:
`fb593ab7280393211514b4c650915f2feec0894d9757e5c2585735a102430213`.

Published to the existing Hugging Face Space in commit
`aadbfc0a821d3ca01dd229df859ac74f351b908e`. Verified through the WordPress embed:
Chinese reading table and source credits render correctly; Chinese Listening 2
plays at normal speed (elapsed time advanced to 0:06); switching to Russian
clears the old review and audio; returning to the main menu hides teacher review.
Local screenshot evidence is saved under `storage/exports/` as
`chinese-teacher-preview-live.jpg` and `chinese-listening-preview-live.jpg`.
The WordPress page itself needed no changes. No ElevenLabs credits were used.
