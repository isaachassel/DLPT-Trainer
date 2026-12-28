# Russian listening sources · December 26, 2026

Neither source enters the hosted assessment bank. The owner's **Practice → My listening** menu provides five short interview excerpts and five news exercises that link to the publisher for playback. These sets use the current signed-in browser session for resume and review. Completed passages persist in **Training exposure** only. They create no benchmark scores or daily inventory.

## Personal study pilot

The standalone file is `storage/private_content/personal-listening-01/Russian-listening.html`. Keep it out of Git and deployment packages. Only the separate data file named `personal-<sha256>.json` belongs in the owner's private recording storage. The application checks its pinned digest before use. A missing or invalid package hides the menu entry. The trainer sends one passage at a time and keeps the key server-side until review. Interview audio already contains two original-speed plays separated by a tone. News questions were checked against the publisher's written material. The linked player controls the news listening experience.

Treat Russian Radio Show episodes 100, 114, 117, 136 and 155 and the five linked news stories as potential prior exposure when considering future imports. The standalone file has no account connection. Do not assume the learner has completed the exercises.

## Russian Radio Show

Start with [episode 155, an interview with textbook authors](https://podcasts.apple.com/ca/podcast/a2-b1-meet-the-authors-of-a-new-russian-textbook-ep-155/id1548767287?i=1000805730393). The publisher lists 18 minutes and A2–B1. The [transcript index](https://russianradioshow.com/pdf) groups episodes 100–199 together and lists adapted news separately. Verify the individual transcript against the recording. The [podcast page](https://russianradioshow.com/podcasts) reserves rights. I found no public grant covering excerpting and hosting in the trainer.

Ask for a pilot covering five different interviews. Select a self-contained exchange where understanding who did what, why or when matters. Skip teaching prompts, vocabulary explanations, background music and passages that require earlier context. Check whether the conversation is spontaneous or scripted for learners. Keep simplified reports and teaching segments in supplemental practice. Assign a provisional level only after listening. The publisher's CEFR labels do not determine ILR difficulty.

### Draft permission request (unsent)

To russianradioshow@gmail.com

Subject — Permission to use short interview excerpts for Russian listening practice

Hi Sergey,

I’m building a private, noncommercial Russian listening trainer for my own study. Would you allow me to use one short excerpt from each of five interviews, starting with episode 155? I’d appreciate suggestions for four other episodes with natural conversation.

I'd like to store the clips on a sign-in-only Hugging Face trainer, play each twice at original speed, and offer short evidence replays after answering. I'd also like to include the matching transcript excerpts, my English translations and original comprehension questions in review. Two separate ChatGPT reviewers would check the material privately for accuracy. I would credit you and link each episode after the exercise.

Could you confirm which episodes and guest contributions you can authorize, how to obtain the recordings, any duration or hosting limits, and your preferred credit? I would exclude music, ads and third-party inserts. I would ask again before expanding access.

Thank you,
Isaac

## Daily Learner News

[Lingualism explains](https://russian.dailylearnernews.com/about-daily-learner-news/) that it generates audio and adapts the articles automatically. [Its guide](https://russian.dailylearnernews.com/how-to-use-this-site/) describes two articles per day with approximate CEFR labels. Use them for unscored practice and discovery. Generated audio stays outside the independent pool even if permission to copy it is granted.

* After review, offer an optional link to the [Russian archive](https://russian.dailylearnernews.com/). For missed numbers, try a sports report and separate the score, number of wins and dates. For sequencing, retell what happened first and what is still planned. Listen before checking the text and translation. The external site controls playback and may show the answers immediately.
* For sourcing, follow the publisher's references. For example, the [Intermediate article](https://russian.dailylearnernews.com/russian/traktor-beats-barys-five-straight-wins/) points to a [KHL roundup](https://www.khl.ru/news/2026/12/25/576384.html). The [Easy article](https://russian.dailylearnernews.com/russian/amur-beats-admiral-fourth-time/) covers another game. These are leads only. Locate and clear an independent original Russian recording before creating a question set. Seek [Lingualism permission](https://lingualism.com/pages/contact) before copying its materials.

## Pilot acceptance

1. Follow the [portal release checks](PORTAL_INTEGRITY.md). Retain permission and source records privately. Use an episode-specific source URL and one exposure family across its clips, transcript, translations and other versions. A shared podcast homepage can incorrectly link unrelated episodes in the overlap check.
2. Keep learner-facing links separate from pending assessment sources. An outside visit is invisible to current exposure tracking. If the learner already knows a story, exclude related material from fresh practice. Never preview a pending assessment in the supplemental links.
3. Use independent_listening for qualifying interviews. The existing [daily selector](../portal/practice.py) accepts it alongside independent_news. Favor two 1+ and three level 2 passages across the full block. Keep two original questions per passage with separate timestamped evidence. Require a blind solve and a separate editorial and audio check on each final version.
4. On a disposable account, check visible options, two plays at original speed with a beep, source credit and evidence after submission, exclusion from subsequent fresh blocks and preservation of earlier results. Keep external study outside scored trends, the fresh reserve and simulation.
