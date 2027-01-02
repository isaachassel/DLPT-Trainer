# Verification record — December 12, 2026

## Data and regression checks

- Supplied validator: **728 assertions, schema validated, all six MP3s decoded, 12 passages / 36 questions, no errors**. Output retained in `supplied-validator-result.json`. Its generic `not_validated` list describes the standalone source script, not the destination-app checks below.
- Full project regression suite: **507 passed, 5 skipped in 84.77 seconds**, including the final dedicated workbench and durable local-feedback tests.
- Targeted checks cover schema/evidence rejection, ZIP traversal, deliberate version updates, idempotent reimport preserving human decisions, shuffled stable option IDs and explanations, English-basis length checks, draft isolation, stale reviewer updates, profile-history compatibility, practice scheduling, independent modality evidence, same-family exclusions, authentic-first routing within band and the complete-testlet time budget.
- Existing strong / weak / mixed / borderline posterior and sparse-bank stopping tests remain green. This is implementation verification, not psychometric validation.
- All 102 unique current/archive passage records audited; source audio decoded separately from English rendition timing. Native archived versions are excluded from the count. No source wording, playback speed or ILR was altered to satisfy a length flag.
- `compileall` and `git diff --check` passed. Deployment archive and matching WordPress feedback catalog were built locally; no uploads performed.
- Imported version archives disable Git newline conversion. All 65 non-LFS files in the new source archive were checked byte-for-byte against the Git index; MP3s retain the existing LFS policy. The staged credential-pattern scan passed.

## Browser checks

Local demo, instructor workbench and a separately labeled temporary QA bank were used. ElevenLabs credentials were disabled, and no generation calls were made.

- Main menu and automatic Russian teacher selection render the replacement pack. The twelve original Russian pilot items are absent from public selection and remain explicitly labeled retired in the maintainer archive.
- Instructor practice renders **all three questions**, requires the full answer set, and reports 3/3 for correct answers. A browser check caught an incomplete dynamic Radio render; wrapping each Radio in a stable group corrected it and was reverified.
- Native MP3 loaded with browser-reported 63.843265-second duration. Timestamp replay sought to 13.3 seconds and advanced while playing. The post-answer view includes highlighted original cues, the complete English translation, all option explanations and source/caption/translation licenses.
- At a 390×844 viewport, the workbench showed 12 answer radios and no horizontal overflow (document width 375px). This is narrow-screen browser testing, not physical iOS/Android device certification.
- The actual assessment interface was exercised with temporary, clearly labeled QA approvals outside the real bank: Russian listening at ILR 2 played **both complete listens** under the existing beep/replay sequence; submission stayed disabled until both completed. The transcript, English translation and key were absent during the active test.
- The listening fixture completed at 3/3 with an explicit insufficient-multiple-passages result; it did not invent a stable level. After completion, transcript/translation/evidence appeared, and the 27.7-second cue button started playback at 27.78 seconds.
- The Russian reading fixture displayed the original passage on the left and questions on the right. All three correct answers graded 3/3; the translation and complete review became available after completion.
- Temporary QA approval records never touched the real bank, teacher decisions or live deployment.

Screenshots are under `storage/exports/authentic-proof/`: `assessment-reading-active.jpg`, `assessment-listening-active.jpg`, `assessment-listening-report.jpg`, `listening-review.jpg`, and `mobile-listening-review.jpg`. They are local review artifacts, not deployment files.

## Remaining content and release work

All twelve new Russian entries still require teacher review, including bilingual translation checks and listening audition. Actual source duration does not resolve the instructor's English-rendition timing rule. The Pochinok source-duration overrun remains advisory and visible. No empirical difficulty calibration or official-DLPT equivalence is established.

Production feedback plugin installation/round-trip and hosted playback were not changed or retested: this task does not authorize publishing. On a future authorized release, update the plugin's exact-version catalog along with the Space. No live WordPress changes, purchases, API generation, GitHub pushes or merges were performed.
