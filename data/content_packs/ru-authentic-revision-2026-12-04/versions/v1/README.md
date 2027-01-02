# Russian authentic material package — revised selection

12 authentic passages: six reading, six listening, with 36 original English-language multiple-choice questions. Prepared 4 December 2026. This is a Russian package, not a Mandarin package.

The higher-level selections contain complete explanations, contrasts or arguments. Russian text is excerpted without rewriting; listening uses the complete, separately released broadcaster clips. The reading bank includes a developed five-paragraph level-3 candidate about the reach and enforcement of a court judgment. Shorter complete reports remain at lower provisional levels.

## Start here

1. Open `TEACHER_REVIEW.html` in a browser. It is self-contained, including playable audio, transcripts, English translations, answer keys, evidence and source links. It is an instructor document; do not deploy it as a test page.
2. Give Codex this folder or ZIP and `CODEX_IMPORT.md`. `bank.json` is the canonical structured bank; `schema.json` describes its shape. `learner_preview.json` shows an answer-free assessment payload.
3. Run `python validate_package.py`. The included `VALIDATION_REPORT.json` records the build checks. Review levels, audio/transcript correspondence and question quality with the teacher before treating items as diagnostic.

## Length guide and measurement

The user supplied a photograph headed “PASSAGE SPECS BY LEVEL AND TYPE.” It is a teacher-provided working guide, not independently verified official test specifications.

| Approximate level | Reading maximum, English words | Monologue maximum, seconds | Dialogue maximum, seconds |
|---|---:|---:|---:|
| 1 | 60 | 30 | 45 |
| 1+ | 90 | 45 | 60 |
| 2 | 250 | 60 | 80 |
| 2+ | 300 | 80 | 100 |
| 3 | 400 | 100 | 120 |

Footnote: “* based on number of words/lengths in the English translation.”

Reading checks count the full supplied English translation, excluding titles and questions. The exact reproducible counting rule is in the validator. These are maxima, not minimums or automatic difficulty labels. No Russian source text is expanded or simplified to hit a number.

For listening, the footnote does not explain how an English rendition is to be timed. This package therefore measures original Russian audio and records English-rendition duration as unknown. It does not convert a word count at an invented speaking rate or report a false compliance pass. Ask the teacher whether the listed times should actually be applied to original audio; if not, establish an English-rendition protocol. The Pochinok clip is approximately 61 seconds against the guide’s level-2 monologue figure of 60, and is explicitly flagged if original-audio timing is used. It has not been slowed, trimmed or promoted in level to conceal this.

## Inventory

| ID | Skill | Provisional ILR | Measurement | Questions |
|---|---|---|---|---:|
| ru-rev26-r-smithsonian | reading | 2 | 121 / 250 English words | 3 |
| ru-rev26-r-luxembourg | reading | 2 | 136 / 250 English words | 3 |
| ru-rev26-r-white | reading | 2+ | 187 / 300 English words | 3 |
| ru-rev26-r-workweek | reading | 2+ | 230 / 300 English words | 3 |
| ru-rev26-r-energy | reading | 2+ | 244 / 300 English words | 3 |
| ru-rev26-r-access | reading | 3 | 301 / 400 English words | 3 |
| ru-rev26-l-baunov | listening | 2+ | 63.84 s original audio | 3 |
| ru-rev26-l-pochinok | listening | 2 | 61.05 s original audio | 3 |
| ru-rev26-l-tsipko | listening | 2+ | 64.14 s original audio | 3 |
| ru-rev26-l-kolesnikov | listening | 3 | 68.57 s original audio | 3 |
| ru-rev26-l-nemtsov | listening | 2+ | 74.95 s original audio | 3 |
| ru-rev26-l-osetinskaya | listening | 3 | 49.87 s original audio | 3 |

## Review status and limitations

- All levels are editorial estimates, not psychometric calibration. Level-3 stretch candidates include explicit rationales and possible lower-level interpretations. No official DLPT score conversion is supplied.
- Original speech spans roughly 50–75 seconds. These are longer than the earlier short samples, but they are monologues extracted from interviews, not full two-speaker dialogues. A longer two-speaker bank remains a separate content need.
- Published caption text and media decoding were checked structurally. The package author has not independently auditioned the recordings; transcript correspondence, clarity, pace and speaker count require listening review. English translations also need bilingual review.
- The six audio sources all come from the Echo of Moscow archive. Topics and speakers vary, but this is not a representative sample of accents, recording conditions or listening genres.
- The material is historical. Evaluate reported claims, predictions and viewpoints as presented at the source date. Do not silently update figures or treat source claims as current advice.
- Questions test passage comprehension, not outside knowledge of Russian politics, science or law. Their plausible alternatives, difficulty and evidence sufficiency still need teacher and learner feedback.
- The bank has no beginner items. Preserve existing lower-level content in the project. Multiple questions on one passage are a testlet and should not be treated as independent proof of an ILR level.
- No claim is made that a model was trained on NFLC modules. These are new questions informed by the teacher’s stated preferences.

## Accounts and media

All six MP3 files are included for local playback. Learners need no ElevenLabs account, API key or generation credit. Any optional creator-side generation workflow should remain separate and use that creator’s account. A synthesized rendition must be labeled as such and kept distinct from the authentic-source diagnostic asset.

## Sources and reuse

`ATTRIBUTION.md` records item-by-item credits and license links. Original OGA recordings, original SRT captions and source snapshots are retained. Audio is CC BY 3.0; published Commons captions and their English translations are CC BY-SA 4.0. Reading material follows the item-specific license, with site contributions credited separately. Do not replace these with one blanket package license. No full Echo broadcast is licensed or bundled by inference from a released snippet.

The new questions, rationales and integration notes are provided for use and modification in this project without additional restrictions from this package; source-material licenses remain applicable. Keep attributions accessible in the application’s credits and review pages.
