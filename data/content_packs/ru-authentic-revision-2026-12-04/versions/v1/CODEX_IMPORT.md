# Codex import task

Import this Russian authentic-material package into the existing adaptive DLPT trainer. Inspect the repository, its AGENTS.md and current content model first; adapt the package to the app rather than assuming a framework or replacing the existing bank.

## Required result

1. Import all 12 items and 36 questions from `bank.json` using stable package IDs. Make import idempotent: update a matching ID deliberately, never create duplicates on repeat. Preserve existing Russian, Chinese and lower-level content.
2. Copy bundled MP3s to the app's normal static-asset or object-storage path; rewrite paths in the adapter. Do not hotlink the source files or generate replacement audio. Keep original OGA and source/transcript provenance available to maintainers.
3. Preset assessment and practice playback must work for a user with no ElevenLabs account and no API key. Do not initialize an ElevenLabs client merely to play a preset file. Optional generation belongs behind a distinct creator workflow using the creator's own account and server-side credentials.
4. Map passage, questions, four options, correct option, rationale, option-level explanations, paragraph/cue evidence, source attribution, licenses, dates, provisional level and review state. All questions use English stems and options; reading passages and authentic audio use Russian.
5. Keep `bank.json`, keys, translations, rationales, listening transcripts, descriptive source titles and evidence on the trusted review/grading side until the learner submits the relevant passage. `learner_preview.json` illustrates the assessment payload. Hidden HTML panels or client-side JSON do not protect answers. The supplied `TEACHER_REVIEW.html` deliberately contains everything and must not be deployed as a learner test.
6. For listening assessment, hide captions, transcript, translation and answer-bearing source descriptions until submission. Show appropriate source/author credit and make full license attribution accessible without presenting transcript text as assessment help. For practice review, allow replay, captions, transcript and evidence highlights. Use original speed; replay policy should follow the app's explicit assessment configuration.
7. Import all entries as `draft_teacher_review`; keep teacher practice previews usable. Preserve `diagnostic_eligible=false` until the teacher approves the item and its measurement assumptions. Do not silently promote provisional levels to calibrated difficulty or invent IRT parameters.
8. Reading maxima are applied to the bundled full English translations. Store their reproducible count and the guide limits. Listening duration is the actual original recording length; the table’s English-rendition timing is unresolved. Preserve that uncertainty and the Pochinok advisory overrun. Do not auto-truncate clips, alter speed, pad text or relabel difficulty to satisfy length.
9. Treat each passage and its three questions as a testlet. Keep the passage intact when adapting the test and avoid presenting related questions after revealing an earlier answer. Include playback and reading time in the existing session budget; do not assume this 12-passage pack alone can support a calibrated 30-minute placement test.
10. Add an instructor review view if the app lacks one: level/rationale, source, complete passage/audio, captions, translation, questions, evidence, length status and editable approval state. Distinguish technical import success, content approval and psychometric calibration.

## Acceptance checks

- Package validation passes; imported counts are 6 reading / 6 listening / 36 questions; repeated import adds zero duplicate IDs.
- Six audio assets decode and play from the app with ElevenLabs disconnected. No generation request or charge occurs during preset playback.
- One reading and one listening testlet render correctly; all option IDs remain paired with the correct key after any option shuffling.
- Assessment responses and client-delivered files do not expose keys, translations or listening transcripts before submission; post-submission evidence works.
- Existing content still loads; teacher review flags, attribution and differing source licenses survive import.
- Report what changed, what was actually tested and any unresolved app-specific mapping. Do not publish or deploy unless the user has authorized that separately.
