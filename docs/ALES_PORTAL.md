# ALES in the private trainer

## Practice

Sign in with the trainer account and choose **ALES vocabulary**. The portal
uses the private supplement containing 119 original dialogues and 474 word
senses. These practice materials have provisional questions and pronunciation.

- Start a reading or listening check of 2–15 passages. Five is the default.
  Each dialogue checks three or four senses. Mark guesses or choose
  **I don’t know**. Listening plays twice with a beep. Submit after playback.
- Each check starts at internal stage 2 of 3. At least 80% recognized without
  guessing raises the stage. At most 50% lowers it. These are vocabulary
  difficulty groups, independent of ILR. Selection favors unseen targets,
  reserving every third opportunity for shaky words. A dialogue appears at
  most once per check.
- Pause to resume from the last submission. One open session per skill follows
  the account between sign-ins. Unsubmitted selections and audio position
  reset on a reload. Finishing early publishes only submitted passages.
- Results separate confident recognition from missed, unknown and guessed
  words. A first confident answer is due tomorrow. A miss or guess is due
  immediately. Existing longer schedules are brought forward on a miss.
- **Daily review** offers up to 20 due cards. **Targeted practice** can revisit
  shaky cards early. The report can limit this to the last check. Browse the
  glossary to practice any individual word in either modality.
- Recall the meaning in a new reading sentence or the recorded dialogue.
  Reveal it and rate Again, Hard, Good or Easy. The shared scheduler uses
  UTC dates. Well known requires a 30-day or longer interval and successful
  recall on at least three separate days.

## Progress and isolation

My progress → Vocabulary mastery shows coverage, latest check recognition
by skill, mastery counts, daily activity, upcoming reviews, frequent misses
and 30 days of self-rated recall. A word studied in both skills counts once
toward coverage but has two schedules. Time on submitted screens is estimated
from browser visibility, capped at 30 minutes per submission. Listening time
uses the recording length twice for submitted passages and rated cards.
Replays, incomplete cards and time away are not measured precisely.

Migration `0008_vocabulary_study` adds VocabularyCard, VocabularyObservation
and VocabularyReview to the existing Django database. Activities use mode
`ales` and classification `practice`. PassageLog retains the submitted answers.
Card changes and answer publication happen atomically on completion. The
activity version protects against stale submissions. ALES has its own metrics
and stays out of authentic accuracy, skill recommendations, simulation and
weekly benchmarks. No studio accounts or prior local card histories are imported.

## Local verification and packaging

Use an isolated `PORTAL_DATA` folder with a private copy of the trainer database,
or start with a fresh local account. Run `python manage.py migrate` and
`python manage.py runserver 127.0.0.1:7881 --noreload` in the project virtual
environment. Keep the database and the supplement out of Git. The feature needs
private training enabled and the existing `storage/private_content/ales-supplement`
directory with passages.json, audio.json and the hash-checked MP3 files.
Use `python manage.py test portal` to run the regression suite.

The private code package includes the Django app and core/study_scheduler.py.
The public package excludes both. The hosted trainer uses its existing private
supplement and database checkpoints. A later approved release should verify
a restorable pre-upgrade checkpoint and update code only. Do not replace the
owner seed or live database with a preview copy.
