# Public teacher preview

Published November 27, 2026, at https://isaachassel.com/language-test/.
Implementation branch: `codex/teacher-preview`, based on the completed authentic
reading/listening imports. This release adds public material review; it does not
approve drafts for scoring or change the existing 66-item assessment bank.

## Teacher workflow

1. Open the website and expand **Teacher preview · reading and listening materials**
   at the top of the embedded app.
2. Choose a reading or listening passage, then click **Open teacher preview**.
3. Review the passage/transcript, suggested instructional level, questions,
   correct answers, evidence and distractor reasoning. Listening recordings can
   be replayed freely. Source links and separate audio/caption licenses appear
   beneath each review.
4. Send corrections to the project owner with the item reference and question
   number. There is no submission form or approval button in this first version.

The catalog contains six Russian reading drafts (18 questions) and six Russian
listening drafts (17 questions). It deliberately focuses on the new authentic
pilot materials, not the existing synthetic bank. Keys and transcripts are public
by the owner's request. Levels remain uncalibrated and all twelve drafts still
require teacher review. Browsing a preview never changes their approval status.
Public passage-family IDs are remembered in the same browser to avoid presenting
previewed families as fresh assessment material if they are approved later.
This is best-effort browser memory, not an account or proctoring control.

## Local and release workflow

```powershell
.venv\Scripts\python.exe scripts/prepare_teacher_preview.py
.venv\Scripts\python.exe app.py
.venv\Scripts\python.exe scripts/package_demo.py
```

The preparation script validates the two explicitly selected content packs and
their recordings, then builds ignored `data/teacher_preview/catalog.json` and
six checksum-named MP3s. The original content packs remain authoritative.
The package builder includes this separate public snapshot; it never inserts
drafts into `data/assessment/bank.json`. Source archives, learner data and secrets
remain excluded. The raw catalog and original source packs are blocked from file
serving, while the public review UI and its recordings are available without login.
No API credentials, generation or new ElevenLabs credits are required.

Source attributions are rendered beside the reviews and retained in the release's
`SOURCE_CREDITS.html`. Prior import documentation describing drafts as excluded
from deployment refers to the older scored-assessment-only package; this explicit
public review snapshot supersedes that restriction for these two selected packs.

## Release and verification

- Hugging Face commit: `0eef2cb2f2c56cbbab81d2f9a3a734d32099706d`.
- Archive SHA-256: `9fae9527b8e2948b2de604f20a12401ba5e5e0f02ecfc35f662e9a47a254f1ca`.
- Package: 38 existing scored recordings plus six authentic preview recordings;
  all 66 scored items remain approved, with no draft promotion.
- 124 Python regression tests passed (demo, reporting, adaptive routing,
  import, licensing, hosted safeguards and teacher preview).
- Both JavaScript audio/timer lifecycle checks passed.
- Browser verified local reading/listening review, then hosted review through
  the WordPress iframe: answers, credits, full 18-second recording playback and
  replay. A hosted reading smoke test progressed through six passages and
  produced the 12-answer report with an end reason.
- WordPress page 892 now explains the teacher workflow and distinguishes
  assessment-generated recordings from authentic preview audio; the iframe URL
  and independent-practice disclosures remain in place.
- Local proof: `storage/exports/teacher-preview-live.jpg`; before/after WordPress
  markup is saved beside it. These local artifacts are ignored by Git.

Rollback: restore the previous Hugging Face deployment commit
`357f45f11eea2b2e5befb6ba7487f734f0701a0c` and WordPress page revision 897.
No GitHub push or main merge was performed for this release.
