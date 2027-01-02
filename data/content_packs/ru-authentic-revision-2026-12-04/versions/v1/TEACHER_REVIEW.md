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


# Full teacher review


## ru-rev26-r-smithsonian — Opening a museum collection

Provisional level **2**. Concrete institutional news with a distinction between present access and future expansion; primarily factual level-2 work.

Read an archived report about a cultural institution.

Смитсоновский институт (бывший Национальный музей Соединенных Штатов) передал для безвозмездного использования коллекцию из 2,8 миллионов изображений, видео и 3D-моделей. Изображения опубликованы как общественное достояние, допускающее распространение и использование в любой форме всеми без ограничений. Для доступа к коллекции запущен специальный online-сервис и API.

Изображения включают фотографии экспонатов и объектов, представленных в 19 входящих в институт музеях, 9 исследовательских центрах, 21 библиотеке, архивах и национальном зоопарке. В дальнейшем планируется непрерывно расширять коллекцию и публиковать новые изображения по мере оцифровки 155 миллионов имеющихся экспонатов. Например, в течение 2020 года рассчитывают опубликовать примерно 200 тысяч дополнительных изображений.


### English translation

The Smithsonian Institution (formerly the National Museum of the United States) has made a collection of 2.8 million images, videos and 3D models available for use free of charge. The images have been published in the public domain, allowing everyone to distribute and use them in any form without restrictions. A dedicated online service and API have been launched to provide access to the collection.

The images include photographs of exhibits and objects held in the institution's 19 museums, nine research centers, 21 libraries, archives and national zoo. The collection is to be expanded continuously, with new images published as its 155 million exhibits are digitized. For example, approximately 200,000 additional images are expected to be published during 2020.

English word count: 121. Translation review pending.


### Questions and answer evidence

**What change does the report primarily announce?**

- A. A large digital collection has become freely reusable by the public.
- B. The institution has finished digitizing all of its holdings.
- C. The institution has made visits to all its museums free.
- D. A paid service now provides access to research collections.

Answer: **A**. The first paragraph announces free use and unrestricted distribution of digital material.

- A: The first paragraph announces free use and unrestricted distribution of digital material.
- B: The text describes continued digitization, not completion.
- C: Free reuse concerns digital material; admission is not discussed.
- D: The service provides access to a collection released for unrestricted use.

Evidence:

> p1: Смитсоновский институт (бывший Национальный музей Соединенных Штатов) передал для безвозмездного использования коллекцию из 2,8 миллионов изображений, видео и 3D-моделей. Изображения опубликованы как общественное достояние, допускающее распространение и использование в любой форме всеми без ограничений. Для доступа к коллекции запущен специальный online-сервис и API.

**How does the figure of 155 million relate to the initial release?**

- A. It describes the annual number of people using the museums.
- B. It describes holdings whose continued digitization can expand the collection.
- C. It is the number of files already available through the new service.
- D. It is the number of additional images promised for 2020.

Answer: **B**. The passage distinguishes the initial release, total holdings and planned additions.

- A: The number refers to exhibits, not visitors.
- B: The passage distinguishes the initial release, total holdings and planned additions.
- C: The initial collection is 2.8 million, not 155 million.
- D: The 2020 expectation is approximately 200,000 additional images.

Evidence:

> p1: Смитсоновский институт (бывший Национальный музей Соединенных Штатов) передал для безвозмездного использования коллекцию из 2,8 миллионов изображений, видео и 3D-моделей. Изображения опубликованы как общественное достояние, допускающее распространение и использование в любой форме всеми без ограничений. Для доступа к коллекции запущен специальный online-сервис и API.

> p2: Изображения включают фотографии экспонатов и объектов, представленных в 19 входящих в институт музеях, 9 исследовательских центрах, 21 библиотеке, архивах и национальном зоопарке. В дальнейшем планируется непрерывно расширять коллекцию и публиковать новые изображения по мере оцифровки 155 миллионов имеющихся экспонатов. Например, в течение 2020 года рассчитывают опубликовать примерно 200 тысяч дополнительных изображений.

**Which action would fit the permissions described in the report?**

- A. A company could claim exclusive rights to the entire released collection.
- B. A museum could require all users to view the images only on its own website.
- C. A researcher could assume that every physical exhibit is already available online.
- D. A teacher could reuse released images in classroom materials without paying a usage fee.

Answer: **D**. Free use and unrestricted distribution support educational reuse; the other conclusions exceed the report.

- A: Permission for everyone to reuse material does not confer exclusivity.
- B: The report explicitly permits distribution and use in any form.
- C: Digitization is ongoing; unrestricted use does not imply complete coverage.
- D: Free use and unrestricted distribution support educational reuse; the other conclusions exceed the report.

Evidence:

> p1: Смитсоновский институт (бывший Национальный музей Соединенных Штатов) передал для безвозмездного использования коллекцию из 2,8 миллионов изображений, видео и 3D-моделей. Изображения опубликованы как общественное достояние, допускающее распространение и использование в любой форме всеми без ограничений. Для доступа к коллекции запущен специальный online-сервис и API.

> p2: Изображения включают фотографии экспонатов и объектов, представленных в 19 входящих в институт музеях, 9 исследовательских центрах, 21 библиотеке, архивах и национальном зоопарке. В дальнейшем планируется непрерывно расширять коллекцию и публиковать новые изображения по мере оцифровки 155 миллионов имеющихся экспонатов. Например, в течение 2020 года рассчитывают опубликовать примерно 200 тысяч дополнительных изображений.


Review notes: The article identifies the OpenNET source as CC BY without a version; this excerpt is distributed from the pinned Wikinews article under its site license. Images themselves are not bundled.

Смитсоновский институт перевёл 2.8 миллионов изображений в общественное достояние — OpenNET; Russian Wikinews contributors; excerpt from Russian Wikinews revision 1145193; source license CC-BY-4.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source](https://ru.wikinews.org/wiki/%D0%A1%D0%BC%D0%B8%D1%82%D1%81%D0%BE%D0%BD%D0%BE%D0%B2%D1%81%D0%BA%D0%B8%D0%B9_%D0%B8%D0%BD%D1%81%D1%82%D0%B8%D1%82%D1%83%D1%82_%D0%BF%D0%B5%D1%80%D0%B5%D0%B2%D1%91%D0%BB_2.8_%D0%BC%D0%B8%D0%BB%D0%BB%D0%B8%D0%BE%D0%BD%D0%BE%D0%B2_%D0%B8%D0%B7%D0%BE%D0%B1%D1%80%D0%B0%D0%B6%D0%B5%D0%BD%D0%B8%D0%B9_%D0%B2_%D0%BE%D0%B1%D1%89%D0%B5%D1%81%D1%82%D0%B2%D0%B5%D0%BD%D0%BD%D0%BE%D0%B5_%D0%B4%D0%BE%D1%81%D1%82%D0%BE%D1%8F%D0%BD%D0%B8%D0%B5) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=1145193)


## ru-rev26-r-luxembourg — A transport policy and its funding

Provisional level **2**. Concrete policy, explicit purpose, exceptions and a straightforward distinction between passenger cost and public expenditure.

Read a report published in February 2020 about a national transport policy.

В Люксембурге с 29 февраля весь общественный транспорт — железные дороги (за исключением проезда в первом классе), автобусы (кроме ряда ночных рейсов) и трамваи — стал бесплатным. Как пояснили в министерстве устойчивого развития герцогства, в структуру которого входит департамент транспорта, подобные меры ранее принимались отдельными городами, но впервые они распространились на всю территорию отдельно взятой страны.

По замыслу властей этот шаг призван разгрузить дороги от автомобилей. Ежедневно около 200 тысяч человек из Германии, Франции, Бельгии ездят на работу в Люксембург.

Перемены, которые власти назвали «важной социальной мерой», затронут почти 40 процентов домохозяйств. Обеспечение полностью бесплатного проезда потребует дополнительных расходов в размере 41 млн евро в год, которые будут получены за счет налоговых сборов.

Площадь Великого Герцогства Люксембург составляет 2590 квадратных километров. Население страны составляет 607 тысяч человек.


### English translation

From February 29, all public transport in Luxembourg—railways (except first-class travel), buses (except some night services) and trams—has become free. The duchy's Ministry of Sustainable Development, which includes the transport department, explained that individual cities had previously adopted such measures, but this was the first time they had been extended to an entire country.

The authorities intend this step to ease road congestion caused by cars. Every day, about 200,000 people travel to Luxembourg for work from Germany, France and Belgium.

The changes, which the authorities called an “important social measure,” will affect almost 40 percent of households. Providing completely free travel will require additional expenditure of 41 million euros a year, to be covered by tax revenues.

The Grand Duchy of Luxembourg covers 2,590 square kilometers. Its population is 607,000.

English word count: 136. Translation review pending.


### Questions and answer evidence

**Which journey remains an exception to the free-travel policy described?**

- A. A standard daytime bus journey.
- B. A second-class rail journey.
- C. A first-class rail journey.
- D. An ordinary tram journey.

Answer: **C**. The parenthetical exception applies specifically to first-class rail travel.

- A: The stated bus exception concerns some night services.
- B: Only first-class rail travel is excluded in the report.
- C: The parenthetical exception applies specifically to first-class rail travel.
- D: Trams are included without a stated exception.

Evidence:

> p1: В Люксембурге с 29 февраля весь общественный транспорт — железные дороги (за исключением проезда в первом классе), автобусы (кроме ряда ночных рейсов) и трамваи — стал бесплатным. Как пояснили в министерстве устойчивого развития герцогства, в структуру которого входит департамент транспорта, подобные меры ранее принимались отдельными городами, но впервые они распространились на всю территорию отдельно взятой страны.

**Why does the report mention people commuting from neighboring countries?**

- A. Their journeys provide context for the authorities’ aim of reducing road congestion.
- B. They show that the policy has already eliminated traffic delays.
- C. They identify the only passengers entitled to free travel.
- D. They explain why free transport was introduced only at the border.

Answer: **A**. Cross-border commuting contextualizes traffic pressure and the intended purpose of the policy.

- A: Cross-border commuting contextualizes traffic pressure and the intended purpose of the policy.
- B: The report states an intended effect, not a measured result.
- C: No such restriction is stated.
- D: The measure covers the country, not just border areas.

Evidence:

> p1: В Люксембурге с 29 февраля весь общественный транспорт — железные дороги (за исключением проезда в первом классе), автобусы (кроме ряда ночных рейсов) и трамваи — стал бесплатным. Как пояснили в министерстве устойчивого развития герцогства, в структуру которого входит департамент транспорта, подобные меры ранее принимались отдельными городами, но впервые они распространились на всю территорию отдельно взятой страны.

> p2: По замыслу властей этот шаг призван разгрузить дороги от автомобилей. Ежедневно около 200 тысяч человек из Германии, Франции, Бельгии ездят на работу в Люксембург.

**How will the reported policy change the financing of travel?**

- A. Transport operators will no longer incur operating costs.
- B. Neighboring governments will pay the additional annual cost.
- C. The policy will pay for itself through higher first-class fares.
- D. Passengers can travel free on covered services while taxes meet additional public costs.

Answer: **D**. The text pairs free travel with additional annual expenditure financed through taxes.

- A: Free fares do not eliminate the costs identified in the report.
- B: The text identifies tax revenue without assigning costs to neighboring governments.
- C: The report does not identify first-class fares as the funding mechanism.
- D: The text pairs free travel with additional annual expenditure financed through taxes.

Evidence:

> p3: Перемены, которые власти назвали «важной социальной мерой», затронут почти 40 процентов домохозяйств. Обеспечение полностью бесплатного проезда потребует дополнительных расходов в размере 41 млн евро в год, которые будут получены за счет налоговых сборов.


Review notes: Assess comprehension of this historical report, not current fares. The page explicitly identifies the incorporated PanARMENIAN.Net material as CC BY 3.0; Wikinews contributions have the site CC BY 4.0 license.

Люксембург сделал общественный транспорт бесплатным, чтобы разгрузить дороги от автомобилей — PanARMENIAN.Net; Russian Wikinews contributors; excerpt from Russian Wikinews revision 16133651; source license CC-BY-3.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source](https://ru.wikinews.org/wiki/%D0%9B%D1%8E%D0%BA%D1%81%D0%B5%D0%BC%D0%B1%D1%83%D1%80%D0%B3_%D1%81%D0%B4%D0%B5%D0%BB%D0%B0%D0%BB_%D0%BE%D0%B1%D1%89%D0%B5%D1%81%D1%82%D0%B2%D0%B5%D0%BD%D0%BD%D1%8B%D0%B9_%D1%82%D1%80%D0%B0%D0%BD%D1%81%D0%BF%D0%BE%D1%80%D1%82_%D0%B1%D0%B5%D1%81%D0%BF%D0%BB%D0%B0%D1%82%D0%BD%D1%8B%D0%BC%2C_%D1%87%D1%82%D0%BE%D0%B1%D1%8B_%D1%80%D0%B0%D0%B7%D0%B3%D1%80%D1%83%D0%B7%D0%B8%D1%82%D1%8C_%D0%B4%D0%BE%D1%80%D0%BE%D0%B3%D0%B8_%D0%BE%D1%82_%D0%B0%D0%B2%D1%82%D0%BE%D0%BC%D0%BE%D0%B1%D0%B8%D0%BB%D0%B5%D0%B9) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=16133651)


## ru-rev26-r-white — A coating and a proposed environmental benefit

Provisional level **2+**. Requires following an extended mechanism-to-consequence chain and distinguishing test findings from prospective benefits; possible upper level 2 pending review.

Read an archived science report about a new paint.

Группа исследователей из Университета Пердью (штат Индиана) разработала самую белую в мире краску, которая может найти широкое применение и помочь в борьбе с антропогенными изменениями климата. Статья об этой разработке была опубликована в журнале ACS Applied Materials & Interfaces.

Как пишет New Atlas, новая краска способна отражать 98,1% попадающих на нее солнечных лучей. Этот показатель существенно превосходит отражательную способность современных красок (80-90%), а также краски, созданной ранее этой же группой ученых (95,5%). Новая краска состоит из частиц сульфата бария разного размера. Применение отличающихся по размеру частиц позволяет отражать солнечный свет в широком спектре, что повышает эффективность краски. В ультрабелой краске также используется стандартный акриловый растворитель, что позволяет легко наладить ее массовое производство.

Испытания краски в уличных условиях показали, что покрытая ею поверхность имеет более низкую температуру по сравнению с соседними поверхностями. В ночное время разница температур составила 10,5 градуса по Цельсию, а под прямыми солнечными лучами - 4,5 градуса. Таким образом, применение новой краски для покрытия крыш зданий может заметно снизить их нагрев и существенно сократить затраты энергии на охлаждение при помощи кондиционеров, что означает сокращение выбросов в атмосферу.


### English translation

A group of researchers at Purdue University in Indiana has developed the world's whitest paint, which could find widespread use and help combat human-caused climate change. An article about the development was published in ACS Applied Materials & Interfaces.

According to New Atlas, the new paint can reflect 98.1 percent of the sunlight falling on it. This substantially exceeds the reflectivity of current paints (80–90 percent), as well as a paint previously developed by the same researchers (95.5 percent). The new paint consists of barium sulfate particles of different sizes. Using particles of varying sizes makes it possible to reflect sunlight across a broad spectrum, increasing the paint's effectiveness. The ultrawhite paint also uses a standard acrylic solvent, making it easy to establish mass production.

Outdoor tests showed that a surface coated with the paint had a lower temperature than neighboring surfaces. The temperature difference was 10.5 degrees Celsius at night and 4.5 degrees in direct sunlight. Thus, using the new paint on building roofs could noticeably reduce their heating and substantially cut the energy required for air conditioning, which means lower atmospheric emissions.

English word count: 187. Translation review pending.


### Questions and answer evidence

**Why does the report emphasize that the particles have different sizes?**

- A. It makes coated roofs absorb more sunlight at night.
- B. The variation helps reflect sunlight across a wider spectrum.
- C. It allows the paint to change color as temperatures rise.
- D. It replaces the need for an acrylic solvent in production.

Answer: **B**. Different particle sizes are explicitly linked to broad-spectrum reflection.

- A: The reported function is reflection, not increased absorption.
- B: Different particle sizes are explicitly linked to broad-spectrum reflection.
- C: No temperature-dependent color change is described.
- D: The report explicitly says a standard acrylic solvent is used.

Evidence:

> p2: Как пишет New Atlas, новая краска способна отражать 98,1% попадающих на нее солнечных лучей. Этот показатель существенно превосходит отражательную способность современных красок (80-90%), а также краски, созданной ранее этой же группой ученых (95,5%). Новая краска состоит из частиц сульфата бария разного размера. Применение отличающихся по размеру частиц позволяет отражать солнечный свет в широком спектре, что повышает эффективность краски. В ультрабелой краске также используется стандартный акриловый растворитель, что позволяет легко наладить ее массовое производство.

**What is the proposed connection between the paint and lower emissions?**

- A. Cooler roofs could reduce cooling demand and therefore energy use.
- B. The paint could capture pollutants emitted by nearby buildings.
- C. The paint could turn reflected sunlight directly into electricity.
- D. Cooler roofs could make buildings require no energy in any season.

Answer: **A**. The argument moves from reduced heating to less air-conditioning energy and then lower emissions.

- A: The argument moves from reduced heating to less air-conditioning energy and then lower emissions.
- B: Pollutant capture is not the proposed mechanism.
- C: The passage does not describe electricity generation.
- D: The claim concerns reducing cooling energy, not eliminating all energy needs.

Evidence:

> p3: Испытания краски в уличных условиях показали, что покрытая ею поверхность имеет более низкую температуру по сравнению с соседними поверхностями. В ночное время разница температур составила 10,5 градуса по Цельсию, а под прямыми солнечными лучами - 4,5 градуса. Таким образом, применение новой краски для покрытия крыш зданий может заметно снизить их нагрев и существенно сократить затраты энергии на охлаждение при помощи кондиционеров, что означает сокращение выбросов в атмосферу.

**Which statement describes a reported test result rather than a proposed future application?**

- A. Painted surfaces were cooler than nearby surfaces under outdoor conditions.
- B. The paint has already reduced national electricity consumption.
- C. The paint will replace air conditioners in every building.
- D. Every existing roof can now be coated at no additional cost.

Answer: **A**. Temperature differences were measured; broader building and emissions benefits are presented as possible consequences.

- A: Temperature differences were measured; broader building and emissions benefits are presented as possible consequences.
- B: No national deployment or consumption result is reported.
- C: The passage proposes reduced cooling demand, not universal replacement.
- D: The passage does not establish universal suitability or cost-free application.

Evidence:

> p3: Испытания краски в уличных условиях показали, что покрытая ею поверхность имеет более низкую температуру по сравнению с соседними поверхностями. В ночное время разница температур составила 10,5 градуса по Цельсию, а под прямыми солнечными лучами - 4,5 градуса. Таким образом, применение новой краски для покрытия крыш зданий может заметно снизить их нагрев и существенно сократить затраты энергии на охлаждение при помощи кондиционеров, что означает сокращение выбросов в атмосферу.


Review notes: Later comparison with Vantablack is excluded. Scientific claims are attributed to the report and are not independently validated here.

Ученые из США создали самую белую в мире краску — NEWSru.com; Russian Wikinews contributors; excerpt from Russian Wikinews revision 17309576; source license CC-BY-4.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source](https://ru.wikinews.org/wiki/%D0%A3%D1%87%D0%B5%D0%BD%D1%8B%D0%B5_%D0%B8%D0%B7_%D0%A1%D0%A8%D0%90_%D1%81%D0%BE%D0%B7%D0%B4%D0%B0%D0%BB%D0%B8_%D1%81%D0%B0%D0%BC%D1%83%D1%8E_%D0%B1%D0%B5%D0%BB%D1%83%D1%8E_%D0%B2_%D0%BC%D0%B8%D1%80%D0%B5_%D0%BA%D1%80%D0%B0%D1%81%D0%BA%D1%83) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=17309576)


## ru-rev26-r-workweek — The argument for a shorter working week

Provisional level **2+**. An extended argument connects technology, examples, well-being and productivity; readers must distinguish evidence, attribution and prediction.

Read an archived report discussing a proposed change in working hours.

«Технологический прогресс приводит к сокращению не только рабочих мест, но и рабочего времени, к расширению досуга. Весьма вероятно, что будущее - за четырехдневной рабочей неделей как новой основой социально-трудового контракта», - заявил премьер, которого цитирует «Интерфакс».

Глава правительства напомнил, что еще 100 лет назад американский предприниматель Генри Форд сократил на своих предприятиях рабочую неделю с 48 до 40 часов и получил в результате впечатляющий рост производительности труда.

В качестве еще одного примера Медведев привел новозеландскую управляющую компанию Perpetual Guardian, которая ввела в тестовом режиме четырехдневную рабочую неделю с сохранением полной зарплаты сотрудников и получила рост производительности в пересчете на час рабочего времени в 20%. С 1 июля четырехдневная рабочая неделя в этой компании станет нормой, так как уровень стресса работников, которых насчитывается свыше 200 человек в 16 офисах, снизился «весьма значительно». Глава компании, пойдя на эксперимент, объяснил, что «если предоставить людям шанс полностью реализовать себя вне офиса, они будут эффективнее работать в свое рабочее время».

Важность этого показателя особо отметил российский премьер Дмитрий Медведев. По его словам, постоянная погоня за успехом оборачивается системной усталостью и хроническим стрессом, а это влечет за собой снижение производительности труда, что, в свою очередь, сказывается на экономических показателях. Поэтому Медведев и считает, что вероятно, будущее за четырехдневной неделей.


### English translation

“Technological progress leads to a reduction not only in jobs but also in working time, and to an expansion of leisure. It is quite likely that the future lies with a four-day working week as the new basis of the social and labor contract,” said the prime minister, quoted by Interfax.

The head of government recalled that, a hundred years earlier, American entrepreneur Henry Ford had reduced the working week at his companies from 48 to 40 hours, obtaining impressive growth in labor productivity.

As another example, Medvedev cited the New Zealand management company Perpetual Guardian, which introduced a four-day working week on a trial basis while maintaining employees' full pay and achieved a 20 percent increase in productivity per working hour. From July 1, a four-day working week would become standard at the company, as stress among its more than 200 employees in 16 offices had fallen “very significantly.” In launching the experiment, the company's head explained that “if people are given the chance to fulfill themselves outside the office, they will work more effectively during their working hours.”

Russian Prime Minister Dmitry Medvedev particularly emphasized the importance of this indicator. He said that the constant pursuit of success leads to persistent fatigue and chronic stress, which lowers labor productivity and, in turn, affects economic indicators. This is why Medvedev believes the future probably lies with a four-day week.

English word count: 230. Translation review pending.


### Questions and answer evidence

**What role do the Ford and Perpetual Guardian examples play in the argument?**

- A. They establish that identical schedules suit every industry.
- B. They show that reduced hours require reduced employee pay.
- C. They demonstrate that technology inevitably eliminates all jobs.
- D. They support the idea that shorter working hours can accompany higher productivity.

Answer: **D**. Both examples connect fewer working hours with productivity gains.

- A: Two examples do not establish universal suitability.
- B: The Perpetual Guardian example explicitly retains full pay.
- C: The examples concern working hours and productivity, not the elimination of all jobs.
- D: Both examples connect fewer working hours with productivity gains.

Evidence:

> p2: Глава правительства напомнил, что еще 100 лет назад американский предприниматель Генри Форд сократил на своих предприятиях рабочую неделю с 48 до 40 часов и получил в результате впечатляющий рост производительности труда.

> p3: В качестве еще одного примера Медведев привел новозеландскую управляющую компанию Perpetual Guardian, которая ввела в тестовом режиме четырехдневную рабочую неделю с сохранением полной зарплаты сотрудников и получила рост производительности в пересчете на час рабочего времени в 20%. С 1 июля четырехдневная рабочая неделя в этой компании станет нормой, так как уровень стресса работников, которых насчитывается свыше 200 человек в 16 офисах, снизился «весьма значительно». Глава компании, пойдя на эксперимент, объяснил, что «если предоставить людям шанс полностью реализовать себя вне офиса, они будут эффективнее работать в свое рабочее время».

**What does the reported 20 percent figure specifically describe?**

- A. A rise in employees’ salaries during the trial.
- B. An increase in the total output of the national economy.
- C. An increase in productivity per hour worked at the company.
- D. A reduction in the company’s total number of employees.

Answer: **C**. The phrase “в пересчете на час рабочего времени” specifies the denominator and limits the claim.

- A: The text says full salaries were maintained, not increased by 20 percent.
- B: The statistic is company-level hourly productivity, not national output.
- C: The phrase “в пересчете на час рабочего времени” specifies the denominator and limits the claim.
- D: Staff reduction is not the measure associated with 20 percent.

Evidence:

> p3: В качестве еще одного примера Медведев привел новозеландскую управляющую компанию Perpetual Guardian, которая ввела в тестовом режиме четырехдневную рабочую неделю с сохранением полной зарплаты сотрудников и получила рост производительности в пересчете на час рабочего времени в 20%. С 1 июля четырехдневная рабочая неделя в этой компании станет нормой, так как уровень стресса работников, которых насчитывается свыше 200 человек в 16 офисах, снизился «весьма значительно». Глава компании, пойдя на эксперимент, объяснил, что «если предоставить людям шанс полностью реализовать себя вне офиса, они будут эффективнее работать в свое рабочее время».

**Why is life outside the office relevant to the argument presented?**

- A. Shorter hours are justified even if productivity necessarily collapses.
- B. Greater personal fulfillment and less stress may help people work more effectively.
- C. Employees are expected to complete unpaid work at home.
- D. The company intends to make leisure activities its main product.

Answer: **B**. The company head links outside fulfillment to effectiveness, and Medvedev links chronic stress to reduced productivity.

- A: The argument links shorter hours to improved effectiveness rather than accepting inevitable collapse.
- B: The company head links outside fulfillment to effectiveness, and Medvedev links chronic stress to reduced productivity.
- C: The statement concerns fulfillment outside work, not shifting unpaid tasks home.
- D: Leisure is discussed as a factor in employee effectiveness, not a product.

Evidence:

> p3: В качестве еще одного примера Медведев привел новозеландскую управляющую компанию Perpetual Guardian, которая ввела в тестовом режиме четырехдневную рабочую неделю с сохранением полной зарплаты сотрудников и получила рост производительности в пересчете на час рабочего времени в 20%. С 1 июля четырехдневная рабочая неделя в этой компании станет нормой, так как уровень стресса работников, которых насчитывается свыше 200 человек в 16 офисах, снизился «весьма значительно». Глава компании, пойдя на эксперимент, объяснил, что «если предоставить людям шанс полностью реализовать себя вне офиса, они будут эффективнее работать в свое рабочее время».

> p4: Важность этого показателя особо отметил российский премьер Дмитрий Медведев. По его словам, постоянная погоня за успехом оборачивается системной усталостью и хроническим стрессом, а это влечет за собой снижение производительности труда, что, в свою очередь, сказывается на экономических показателях. Поэтому Медведев и считает, что вероятно, будущее за четырехдневной неделей.


Review notes: Opening background paragraph and later discussion are excluded; an intervening navigation link is omitted. The excerpt begins with a complete quotation. Do not infer a current Russian legal entitlement from this 2019 report.

В России анонсировали сокращение рабочей недели до четырех дней из-за синдрома выгорания на работе. Даже назван примерный год — NEWSru.com; Russian Wikinews contributors; excerpt from Russian Wikinews revision 17916063; source license CC-BY-4.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source](https://ru.wikinews.org/wiki/%D0%92_%D0%A0%D0%BE%D1%81%D1%81%D0%B8%D0%B8_%D0%B0%D0%BD%D0%BE%D0%BD%D1%81%D0%B8%D1%80%D0%BE%D0%B2%D0%B0%D0%BB%D0%B8_%D1%81%D0%BE%D0%BA%D1%80%D0%B0%D1%89%D0%B5%D0%BD%D0%B8%D0%B5_%D1%80%D0%B0%D0%B1%D0%BE%D1%87%D0%B5%D0%B9_%D0%BD%D0%B5%D0%B4%D0%B5%D0%BB%D0%B8_%D0%B4%D0%BE_%D1%87%D0%B5%D1%82%D1%8B%D1%80%D0%B5%D1%85_%D0%B4%D0%BD%D0%B5%D0%B9_%D0%B8%D0%B7-%D0%B7%D0%B0_%D1%81%D0%B8%D0%BD%D0%B4%D1%80%D0%BE%D0%BC%D0%B0_%D0%B2%D1%8B%D0%B3%D0%BE%D1%80%D0%B0%D0%BD%D0%B8%D1%8F_%D0%BD%D0%B0_%D1%80%D0%B0%D0%B1%D0%BE%D1%82%D0%B5._%D0%94%D0%B0%D0%B6%D0%B5_%D0%BD%D0%B0%D0%B7%D0%B2%D0%B0%D0%BD_%D0%BF%D1%80%D0%B8%D0%BC%D0%B5%D1%80%D0%BD%D1%8B%D0%B9_%D0%B3%D0%BE%D0%B4) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=17916063)


## ru-rev26-r-energy — Interpreting an electricity transition

Provisional level **2+**. Integrates quantitative comparisons, replacement and demand pressures, and a qualification about the pandemic; provisional upper level 2/2+.

Read an archived report about electricity in the European Union in 2020.

По итогам 2020 года 38% потребленной в странах Евросоюза электроэнергии было получено из возобновляемых источников, тогда как на долю энергии, выработанной за счет электростанций, работающих на ископаемом топливе, пришлось 37% потребленной энергии. Таким образом, энергия, полученная за счет возобновляемых источников, впервые заняла первое место по этому показателю. Об этом говорится в отчете организации Ember, занимающейся изучением вопросов, связанных с изменениями климата, и немецкого института Agora Energiewende.

Как сообщает CNN, в отчете также указано, что на долю энергии, полученной за счет ветряных и солнечных электростанций, пришлось почти 20% выработанной в Евросоюзе энергии, тогда как доля угольных электростанций снизилась с 15,8% в 2019 году, до 13,2% в 2020-м.

"Европа опирается на ветряную и солнечную энергию, чтобы обеспечить не только поэтапный отказ от угля к 2030 году, но и поэтапный отказ от газовых электростанций и закрывающихся атомных электростанций, а также удовлетворить растущий спрос на электроэнергию для электромобилей, тепловых насосов и электролизеров", - заявил ведущий автор отчета Дэйв Джонс.

Аналитики отмечают, что пандемия коронавируса привела к снижению энергопотребления по всему миру. Например, в Евросоюзе потребление электричества в 2020 году упало на 4%, однако авторы отчета полагают, что пандемия не сказалась на развитии возобновляемой энергетики.

Напомним, в августе прошлого года в Ember сообщили, что объемы производства энергии солнечными и ветряными электростанциями по всему миру удвоились с 2015 года. Теперь на долю этих источников приходится около 10% общего объема вырабатываемой энергии, что сопоставимо с долей атомных электростанций.


### English translation

In 2020, 38 percent of the electricity consumed in European Union countries came from renewable sources, while energy produced by fossil-fuel power stations accounted for 37 percent of consumption. Energy from renewable sources thus took first place by this measure for the first time. This is stated in a report by Ember, an organization studying issues related to climate change, and the German institute Agora Energiewende.

According to CNN, the report also states that wind and solar power stations accounted for almost 20 percent of electricity generated in the European Union, while coal-fired plants' share fell from 15.8 percent in 2019 to 13.2 percent in 2020.

“Europe is relying on wind and solar energy not only to phase out coal by 2030, but also to phase out gas-fired power stations and replace closing nuclear power stations, as well as to meet growing electricity demand from electric vehicles, heat pumps and electrolyzers,” said the report's lead author, Dave Jones.

Analysts note that the coronavirus pandemic reduced energy consumption around the world. In the European Union, for example, electricity consumption fell by four percent in 2020, but the report's authors believe that the pandemic did not affect the development of renewable energy.

In August of the previous year, Ember had reported that worldwide electricity production from solar and wind power stations had doubled since 2015. These sources now account for about ten percent of total generation, comparable to the share of nuclear power stations.

English word count: 244. Translation review pending.


### Questions and answer evidence

**What conclusion follows from the reported 38 percent and 37 percent shares?**

- A. Wind and solar alone supplied 38 percent of electricity.
- B. Coal remained the largest category at 37 percent.
- C. Renewables supplied a slightly larger share than fossil fuels, without constituting a majority.
- D. Renewables supplied more electricity than every other source combined.

Answer: **C**. The figures establish a narrow lead over fossil fuels, not an absolute majority or a wind-and-solar-only share.

- A: The 38 percent figure includes renewable sources as a category; wind and solar are almost 20 percent.
- B: Thirty-seven percent refers to fossil fuels collectively, not coal alone.
- C: The figures establish a narrow lead over fossil fuels, not an absolute majority or a wind-and-solar-only share.
- D: Thirty-eight percent is below half; the comparison is with fossil fuels.

Evidence:

> p1: По итогам 2020 года 38% потребленной в странах Евросоюза электроэнергии было получено из возобновляемых источников, тогда как на долю энергии, выработанной за счет электростанций, работающих на ископаемом топливе, пришлось 37% потребленной энергии. Таким образом, энергия, полученная за счет возобновляемых источников, впервые заняла первое место по этому показателю. Об этом говорится в отчете организации Ember, занимающейся изучением вопросов, связанных с изменениями климата, и немецкого института Agora Energiewende.

> p2: Как сообщает CNN, в отчете также указано, что на долю энергии, полученной за счет ветряных и солнечных электростанций, пришлось почти 20% выработанной в Евросоюзе энергии, тогда как доля угольных электростанций снизилась с 15,8% в 2019 году, до 13,2% в 2020-м.

**Why does the quoted author mention vehicles, heat pumps and electrolyzers?**

- A. They account for all of the decline in electricity use during 2020.
- B. They are examples of power stations scheduled for closure.
- C. They show that replacing coal is the only task facing renewables.
- D. They add future electricity demand alongside the need to replace existing generation.

Answer: **D**. The quotation adds growing demand to the separate task of replacing older sources of generation.

- A: The quotation concerns growing demand, not an explanation of the pandemic decline.
- B: They are electricity-consuming technologies, contrasted with closing generation capacity.
- C: The quotation explicitly lists additional replacement and demand pressures.
- D: The quotation adds growing demand to the separate task of replacing older sources of generation.

Evidence:

> p3: "Европа опирается на ветряную и солнечную энергию, чтобы обеспечить не только поэтапный отказ от угля к 2030 году, но и поэтапный отказ от газовых электростанций и закрывающихся атомных электростанций, а также удовлетворить растущий спрос на электроэнергию для электромобилей, тепловых насосов и электролизеров", - заявил ведущий автор отчета Дэйв Джонс.

**What distinction does the final paragraph make?**

- A. The pandemic reduced renewable development while leaving consumption unchanged.
- B. Consumption rose in Europe even though it declined everywhere else.
- C. The authors attribute all renewable growth to pandemic restrictions.
- D. Electricity consumption fell, while the authors say renewable development was unaffected.

Answer: **D**. The concessive “однако” separates lower consumption from the authors’ assessment of renewable development.

- A: This reverses both parts of the stated contrast.
- B: The EU example is a four-percent decline.
- C: They say the pandemic did not affect renewable development, rather than crediting it with all growth.
- D: The concessive “однако” separates lower consumption from the authors’ assessment of renewable development.

Evidence:

> p4: Аналитики отмечают, что пандемия коронавируса привела к снижению энергопотребления по всему миру. Например, в Евросоюзе потребление электричества в 2020 году упало на 4%, однако авторы отчета полагают, что пандемия не сказалась на развитии возобновляемой энергетики.


Review notes: An embedded English social-media post is omitted; the selected Russian body paragraphs remain in order. Do not equate a largest share with a majority or electricity with all energy consumption.

В 2020 году европейские потребители впервые в истории получили наибольшую долю энергии из возобновляемых источников — NEWSru.com; Russian Wikinews contributors; excerpt from Russian Wikinews revision 17309601; source license CC-BY-4.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source](https://ru.wikinews.org/wiki/%D0%92_2020_%D0%B3%D0%BE%D0%B4%D1%83_%D0%B5%D0%B2%D1%80%D0%BE%D0%BF%D0%B5%D0%B9%D1%81%D0%BA%D0%B8%D0%B5_%D0%BF%D0%BE%D1%82%D1%80%D0%B5%D0%B1%D0%B8%D1%82%D0%B5%D0%BB%D0%B8_%D0%B2%D0%BF%D0%B5%D1%80%D0%B2%D1%8B%D0%B5_%D0%B2_%D0%B8%D1%81%D1%82%D0%BE%D1%80%D0%B8%D0%B8_%D0%BF%D0%BE%D0%BB%D1%83%D1%87%D0%B8%D0%BB%D0%B8_%D0%BD%D0%B0%D0%B8%D0%B1%D0%BE%D0%BB%D1%8C%D1%88%D1%83%D1%8E_%D0%B4%D0%BE%D0%BB%D1%8E_%D1%8D%D0%BD%D0%B5%D1%80%D0%B3%D0%B8%D0%B8_%D0%B8%D0%B7_%D0%B2%D0%BE%D0%B7%D0%BE%D0%B1%D0%BD%D0%BE%D0%B2%D0%BB%D1%8F%D0%B5%D0%BC%D1%8B%D1%85_%D0%B8%D1%81%D1%82%D0%BE%D1%87%D0%BD%D0%B8%D0%BA%D0%BE%D0%B2) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=17309601)


## ru-rev26-r-access — A judgment and the limits of enforcement

Provisional level **3**. Provisional level 3: a developed account distinguishes a judgment, its contested reach to third parties, an expert’s interpretation and uncertainty about implementation.

Read an archived report about a court judgment involving an online research repository.

Американское издательство American Chemical Society (ACS) выиграло судебный процесс против пиратского сайта Sci-Hub, являющегося самой большой в мире базой научных публикаций в открытом доступе. Суд обязал руководство проекта выплатить истцу компенсацию в 4,8 млн долларов за незаконное размещение статей ACS, нарушавшее авторские права.

Как пишет Nature, решение было вынесено еще неделю назад, 3 ноября. Суд обязал руководство Sci-Hub выплатить ACS 4,8 млн долларов США за ущерб, нанесенный нарушением авторских прав и товарных знаков. Владельцы пиратского научно-исследовательского ресурса не присутствовали на заседании.

Судья также постановил, что любая сторона, «имеющая договоренности или участвующая» в проекте Sci-Hub, должна «прекратить содействовать» доступу к этому хранилищу научных публикаций. Это означает, что ACS может запрашивать различные интернет-службы, включая провайдеров, поисковые системы и регистраторов доменных имен, отключить ссылки на Sci-Hub или заблокировать доступ к ресурсу и различным доменам, на которых он размещен.

Подобный вердикт и фраза «любая сторона, имеющая договоренности или участвующая» в проекте, оставляют огромный простор для интерпретаций, прокомментировал решение суда Майкл Кэрролл, юрист из Американского университета в Вашингтоне. «Обычно американские суды не выносят решения, которые касаются не только участников тяжбы, но и очень широкого и неопределенного круга третьих лиц, которые изначально не были частью этого процесса», - пояснил эксперт. По словам Кэррола, это случай стал исключением.

Иск ACS против Sci-Hub был подан в июне этого года в суд штата Вирджиния. В своем заявлении от 6 ноября издатель назвал вынесенный вердикт «победой закона об авторском праве и всей издательской отрасли». ACS отмечает, что теперь будет стремиться обеспечить исполнение приказа суда. Однако провайдеры, как ожидается, будут сопротивляться исполнению вердикта, воспринимая его как необоснованную цензуру. К тому же доступ к сайту Sci-Hub доступен через браузер Tor.


### English translation

The American publisher American Chemical Society (ACS) won a lawsuit against the pirate website Sci-Hub, the world's largest database of openly accessible scientific publications. The court ordered the project's management to pay the plaintiff 4.8 million dollars in compensation for unlawfully posting ACS articles in violation of copyright.

According to Nature, the ruling had been issued a week earlier, on November 3. The court ordered Sci-Hub's management to pay ACS 4.8 million US dollars for damage caused by copyright and trademark infringement. The owners of the pirate research resource did not attend the hearing.

The judge also ruled that any party “in active concert or participation” with the Sci-Hub project must “cease facilitating” access to this repository of scientific publications. This means that ACS can ask various internet services, including providers, search engines and domain-name registrars, to disable links to Sci-Hub or block access to the resource and the various domains hosting it.

Such a ruling and the phrase “any party in active concert or participation” with the project leave enormous room for interpretation, commented Michael Carroll, a lawyer at American University in Washington. “American courts do not usually issue rulings that concern not only the parties to a lawsuit but also a very broad and undefined group of third parties that were not originally part of the proceedings,” the expert explained. According to Carroll, this case was an exception.

ACS filed its lawsuit against Sci-Hub in June of that year in a Virginia court. In its November 6 statement, the publisher called the ruling “a victory for copyright law and the entire publishing industry.” ACS says it will now seek to enforce the court order. However, providers are expected to resist enforcement, viewing it as unjustified censorship. Moreover, the Sci-Hub website can be accessed through the Tor browser.

English word count: 301. Translation review pending.


### Questions and answer evidence

**What does Carroll identify as unusual about the ruling?**

- A. It postpones every decision until Sci-Hub’s owners appear in court.
- B. Its potential reach extends to a broad, undefined group beyond the original parties to the lawsuit.
- C. It compensates a publisher for copyright infringement for the first time.
- D. It requires all scientific publishers to provide free access to their articles.

Answer: **B**. The expert focuses on the unusual scope and interpretive latitude of language affecting third parties.

- A: The ruling had already been issued despite their absence.
- B: The expert focuses on the unusual scope and interpretive latitude of language affecting third parties.
- C: The expert’s objection concerns third-party reach, not a first-ever compensation award.
- D: The ruling concerns access to Sci-Hub, not a universal open-access mandate.

Evidence:

> p3: Судья также постановил, что любая сторона, «имеющая договоренности или участвующая» в проекте Sci-Hub, должна «прекратить содействовать» доступу к этому хранилищу научных публикаций. Это означает, что ACS может запрашивать различные интернет-службы, включая провайдеров, поисковые системы и регистраторов доменных имен, отключить ссылки на Sci-Hub или заблокировать доступ к ресурсу и различным доменам, на которых он размещен.

> p4: Подобный вердикт и фраза «любая сторона, имеющая договоренности или участвующая» в проекте, оставляют огромный простор для интерпретаций, прокомментировал решение суда Майкл Кэрролл, юрист из Американского университета в Вашингтоне. «Обычно американские суды не выносят решения, которые касаются не только участников тяжбы, но и очень широкого и неопределенного круга третьих лиц, которые изначально не были частью этого процесса», - пояснил эксперт. По словам Кэррола, это случай стал исключением.

**How does the report contrast the publisher’s position with the expected response of providers?**

- A. Both sides agree that the court order has already been fully implemented.
- B. Providers accept liability while the publisher offers to waive all compensation.
- C. The publisher calls the judgment a copyright victory; providers are expected to view enforcement as unjustified censorship.
- D. The publisher rejects the judgment while providers demand a larger damages award.

Answer: **C**. The final paragraph sets a celebratory statement against anticipated resistance framed in terms of censorship.

- A: The publisher plans to seek enforcement and provider resistance is anticipated.
- B: The passage does not report either concession.
- C: The final paragraph sets a celebratory statement against anticipated resistance framed in terms of censorship.
- D: Neither position is attributed to these actors.

Evidence:

> p5: Иск ACS против Sci-Hub был подан в июне этого года в суд штата Вирджиния. В своем заявлении от 6 ноября издатель назвал вынесенный вердикт «победой закона об авторском праве и всей издательской отрасли». ACS отмечает, что теперь будет стремиться обеспечить исполнение приказа суда. Однако провайдеры, как ожидается, будут сопротивляться исполнению вердикта, воспринимая его как необоснованную цензуру. К тому же доступ к сайту Sci-Hub доступен через браузер Tor.

**What does the passage suggest about the relationship between winning the case and restricting access?**

- A. Winning the case proves that every internet service has already removed access.
- B. The ruling automatically removes all uncertainty about which third parties are covered.
- C. The possibility of provider resistance means the court never issued a ruling.
- D. A favorable judgment does not by itself establish that access will be effectively blocked.

Answer: **D**. Uncertain scope, anticipated resistance and an alternative access route all qualify the practical effect of the legal victory.

- A: The report distinguishes the ruling from future enforcement and mentions an alternative access route.
- B: Carroll explicitly identifies broad room for interpretation.
- C: A ruling is reported; resistance concerns implementation rather than its existence.
- D: Uncertain scope, anticipated resistance and an alternative access route all qualify the practical effect of the legal victory.

Evidence:

> p3: Судья также постановил, что любая сторона, «имеющая договоренности или участвующая» в проекте Sci-Hub, должна «прекратить содействовать» доступу к этому хранилищу научных публикаций. Это означает, что ACS может запрашивать различные интернет-службы, включая провайдеров, поисковые системы и регистраторов доменных имен, отключить ссылки на Sci-Hub или заблокировать доступ к ресурсу и различным доменам, на которых он размещен.

> p4: Подобный вердикт и фраза «любая сторона, имеющая договоренности или участвующая» в проекте, оставляют огромный простор для интерпретаций, прокомментировал решение суда Майкл Кэрролл, юрист из Американского университета в Вашингтоне. «Обычно американские суды не выносят решения, которые касаются не только участников тяжбы, но и очень широкого и неопределенного круга третьих лиц, которые изначально не были частью этого процесса», - пояснил эксперт. По словам Кэррола, это случай стал исключением.

> p5: Иск ACS против Sci-Hub был подан в июне этого года в суд штата Вирджиния. В своем заявлении от 6 ноября издатель назвал вынесенный вердикт «победой закона об авторском праве и всей издательской отрасли». ACS отмечает, что теперь будет стремиться обеспечить исполнение приказа суда. Однако провайдеры, как ожидается, будут сопротивляться исполнению вердикта, воспринимая его как необоснованную цензуру. К тому же доступ к сайту Sci-Hub доступен через браузер Tor.


Review notes: Five consecutive body paragraphs. Treat legal statements and forecasts as claims in this 2017 report, not current legal guidance. Later unrelated personal controversy is excluded. The source typo “это случай” is retained.

Американское издательство выиграло суд о защите авторских прав против проекта Sci-Hub — NEWSru.com; Russian Wikinews contributors; excerpt from Russian Wikinews revision 17595447; source license CC-BY-4.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source](https://ru.wikinews.org/wiki/%D0%90%D0%BC%D0%B5%D1%80%D0%B8%D0%BA%D0%B0%D0%BD%D1%81%D0%BA%D0%BE%D0%B5_%D0%B8%D0%B7%D0%B4%D0%B0%D1%82%D0%B5%D0%BB%D1%8C%D1%81%D1%82%D0%B2%D0%BE_%D0%B2%D1%8B%D0%B8%D0%B3%D1%80%D0%B0%D0%BB%D0%BE_%D1%81%D1%83%D0%B4_%D0%BE_%D0%B7%D0%B0%D1%89%D0%B8%D1%82%D0%B5_%D0%B0%D0%B2%D1%82%D0%BE%D1%80%D1%81%D0%BA%D0%B8%D1%85_%D0%BF%D1%80%D0%B0%D0%B2_%D0%BF%D1%80%D0%BE%D1%82%D0%B8%D0%B2_%D0%BF%D1%80%D0%BE%D0%B5%D0%BA%D1%82%D0%B0_Sci-Hub) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=17595447)


## ru-rev26-l-baunov — An unexpected professional opportunity

Provisional level **2+**. Extended personal narrative with colloquial idioms, self-deprecating hesitation, changing confidence and an implied career opportunity.

Listen to a speaker recalling an early experience abroad.

[Play bundled audio](audio/ru-rev26-l-baunov.mp3) — 63.84 seconds

c1 (00:00:00.000–00:00:04.725): Летом на кафедру позвонили из Думы и сказали: у нас едет делегация,

c2 (00:00:04.767–00:00:08.811): и наши межпартийные, межфракционные – из нашей Думы, с Охотного ряда –

c3 (00:00:08.838–00:00:12.827): мы хотим, чтобы с нами поехал какой-то человек, который знает язык и страну.

c4 (00:00:13.311–00:00:16.228): Ну, страну я знал, язык… м-м-м...

c5 (00:00:16.265–00:00:19.306): не блестяще, но так авантюрно решился с ними поехать.

c6 (00:00:19.340–00:00:22.056): Ну, а чё там, аспирант, первый год –

c7 (00:00:22.155–00:00:26.271): во-первых, в Грецию нахаляву, во-вторых, денег заплатят.

c8 (00:00:26.539–00:00:28.240): Ну, как-нибудь, в общем, справлюсь.

c9 (00:00:28.273–00:00:30.557): Очень боялся, особенно в самолете.

c10 (00:00:30.590–00:00:32.473): Лечу и думаю: во что ж я ввязался?

c11 (00:00:32.523–00:00:35.253): Там же надо что-то будет переводить, какие-то переговоры,

c12 (00:00:35.314–00:00:37.733): я же язык знаю через пень-колоду ещё,

c13 (00:00:37.799–00:00:39.430): новогреческий,

c14 (00:00:39.469–00:00:42.002): живой великоновогреческий!

c15 (00:00:44.551–00:00:47.250): Ну, там начал с ходу справляться как-то.

c16 (00:00:47.316–00:00:50.268): И был с делегацией Лукин,

c17 (00:00:52.301–00:00:55.220): который это самое заметил и отправил дальше.

c18 (00:00:55.253–00:00:58.445): Говорит: «Какой сообразительный юноша!

c19 (00:00:58.510–00:01:01.564): Язык знает, страну знает, любит.

c20 (00:01:01.599–00:01:03.843): Вот такого бы надо сюда в посольство!»


### English translation

In the summer, someone called the department from the Duma and said: a delegation is going, our cross-party, cross-faction people—from our Duma on Okhotny Ryad—and we want someone to go with us who knows the language and the country. Well, I knew the country; the language, um, not brilliantly, but I rather adventurously decided to go with them. After all, I was a first-year graduate student: first, a free trip to Greece; second, they would pay me. Somehow I would manage. I was very frightened, especially on the plane. I was flying and thinking: what have I got myself into? I would have to interpret something, negotiations of some kind, and my command of the language was still pretty shaky—Modern Greek, living, great Modern Greek! Well, once there I somehow started managing straight away. Lukin was with the delegation; he noticed this and sent me on further. He said: “What a quick-witted young man! He knows the language, knows the country, loves it. We need someone like that here at the embassy!”

English word count: 175. Translation review pending.


### Questions and answer evidence

**Why did the speaker initially agree to accompany the delegation?**

- A. He wanted to prove that the delegation did not need an interpreter.
- B. He had already achieved complete confidence in spoken Greek.
- C. He was attracted by the trip and payment despite doubts about his language ability.
- D. He had been promised a permanent embassy job before departure.

Answer: **C**. His initial calculation combines practical benefits with an adventurous decision despite inadequate confidence.

- A: He expected to interpret and worried about doing so.
- B: He explicitly describes his language skills as weak and himself as afraid.
- C: His initial calculation combines practical benefits with an adventurous decision despite inadequate confidence.
- D: The embassy suggestion comes after his performance on the trip.

Evidence:

> c4: Ну, страну я знал, язык… м-м-м...

> c5: не блестяще, но так авантюрно решился с ними поехать.

> c6: Ну, а чё там, аспирант, первый год –

> c7: во-первых, в Грецию нахаляву, во-вторых, денег заплатят.

> c8: Ну, как-нибудь, в общем, справлюсь.

> c9: Очень боялся, особенно в самолете.

> c10: Лечу и думаю: во что ж я ввязался?

> c11: Там же надо что-то будет переводить, какие-то переговоры,

> c12: я же язык знаю через пень-колоду ещё,

**How does his experience after arrival contrast with his expectations on the plane?**

- A. He became so frightened that he returned before meeting the delegation.
- B. He refused to use Greek and asked Lukin to interpret everything.
- C. He began coping with the work despite having feared that he was unprepared.
- D. He discovered that no language work was required after all.

Answer: **C**. The anxious flight is contrasted with starting to manage the work on arrival.

- A: The narrative continues with successful participation and Lukin’s reaction.
- B: No such refusal or substitution is described.
- C: The anxious flight is contrasted with starting to manage the work on arrival.
- D: He says he began managing, not that the need disappeared.

Evidence:

> c9: Очень боялся, особенно в самолете.

> c10: Лечу и думаю: во что ж я ввязался?

> c11: Там же надо что-то будет переводить, какие-то переговоры,

> c12: я же язык знаю через пень-колоду ещё,

> c15: Ну, там начал с ходу справляться как-то.

> c16: И был с делегацией Лукин,

> c17: который это самое заметил и отправил дальше.

**What does Lukin’s reported reaction suggest?**

- A. He saw the young man’s performance and interest in the country as useful qualities for embassy work.
- B. He believed the young man should abandon languages for parliamentary politics.
- C. He regarded the young man’s willingness to travel cheaply as his only qualification.
- D. He concluded that formal credentials mattered more than practical performance.

Answer: **A**. Lukin notices how the speaker performs and then names qualities that make him an attractive embassy candidate.

- A: Lukin notices how the speaker performs and then names qualities that make him an attractive embassy candidate.
- B: The proposed destination is the embassy, with language and country knowledge praised.
- C: The praise concerns quick thinking, knowledge and affection for the country.
- D: The reaction follows observed performance; formal credentials are not cited.

Evidence:

> c15: Ну, там начал с ходу справляться как-то.

> c16: И был с делегацией Лукин,

> c17: который это самое заметил и отправил дальше.

> c18: Говорит: «Какой сообразительный юноша!

> c19: Язык знает, страну знает, любит.

> c20: Вот такого бы надо сюда в посольство!»


Review notes: 

Aleksandr Baunov voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source](https://commons.wikimedia.org/wiki/File:Aleksandr_Baunov_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=788393473)


## ru-rev26-l-pochinok — A decision to enter politics

Provisional level **2**. A chronological, concrete account with a shift from spontaneous imitation to a specific political purpose. Institutional terms add difficulty but do not alone establish a higher level.

Listen to a speaker describing how he decided to run for office.

[Play bundled audio](audio/ru-rev26-l-pochinok.mp3) — 61.05 seconds

c1 (00:00:00.000–00:00:02.175): Я иду по улице в Челябинске.

c2 (00:00:02.241–00:00:05.180): Я ещё ничего не планировал, депутатом не был

c3 (00:00:05.275–00:00:09.916): и навстречу мне мой знакомый,

c4 (00:00:09.943–00:00:12.205): тоже лектор общества «Знание».

c5 (00:00:12.835–00:00:16.578): И говорит: «Ты знаешь, я решил пойти на выборы,

c6 (00:00:16.606–00:00:19.510): баллотироваться в районный совет народных депутатов».

c7 (00:00:19.973–00:00:21.842): (Ну, его же сейчас выберут, всё!)

c8 (00:00:22.181–00:00:27.637): И я иду дальше по улице, смотрю, думаю: «Так. Нет. Ну, надо же пойти на выборы».

c9 (00:00:27.747–00:00:32.713): И пошёл подавать документы в Областной совет.

c10 (00:00:33.412–00:00:34.945): Действительно, подал.

c11 (00:00:35.012–00:00:39.627): А потом стал думать. Что ж получается?

c12 (00:00:39.677–00:00:44.185): Сейчас будет сформирован Съезд народных депутатов в Верховный совет России

c13 (00:00:44.243–00:00:48.446): и там будет решаться вопрос о Ельцине. Так?

c14 (00:00:48.486–00:00:51.064): И ему нужны будут голоса.

c15 (00:00:51.622–00:00:55.699): И я пошёл

c16 (00:00:55.729–00:00:58.596): на собрание по выдвижению кандидатов

c17 (00:00:58.648–00:01:01.048): и я сказал, что пойду поддерживать Ельцина.


### English translation

I am walking down a street in Chelyabinsk. I had not planned anything yet and was not a deputy. Coming toward me is an acquaintance, also a lecturer for the Znaniye society. He says: “You know, I have decided to run in the elections, to stand for the district council of people's deputies.” Well, they would elect him now, that was that! I walk farther down the street, look around and think: “Right. No. I really ought to run in the elections.” And I went to submit documents for the regional council. I really did submit them. Then I started thinking: what does this mean? A Congress of People's Deputies and the Supreme Soviet of Russia would now be formed, and the question of Yeltsin would be decided there. Right? And he would need votes. So I went to the meeting to nominate candidates and said that I would go to support Yeltsin.

English word count: 153. Translation review pending.


### Questions and answer evidence

**What initially prompted the speaker to consider standing in an election?**

- A. The completion of an election campaign he had already organized.
- B. A chance conversation with an acquaintance who planned to stand.
- C. A formal invitation from Yeltsin to join a campaign.
- D. An instruction from the Znaniye society to nominate candidates.

Answer: **B**. The chance encounter is followed immediately by his decision that he should run too.

- A: He says that he had not previously planned anything.
- B: The chance encounter is followed immediately by his decision that he should run too.
- C: No invitation from Yeltsin is reported.
- D: The society identifies a shared activity, not an instruction.

Evidence:

> c1: Я иду по улице в Челябинске.

> c2: Я ещё ничего не планировал, депутатом не был

> c3: и навстречу мне мой знакомый,

> c4: тоже лектор общества «Знание».

> c5: И говорит: «Ты знаешь, я решил пойти на выборы,

> c6: баллотироваться в районный совет народных депутатов».

> c7: (Ну, его же сейчас выберут, всё!)

> c8: И я иду дальше по улице, смотрю, думаю: «Так. Нет. Ну, надо же пойти на выборы».

**How did the speaker’s first application differ from his acquaintance’s stated plan?**

- A. The speaker declined to submit documents until his acquaintance withdrew.
- B. The speaker applied for a regional council; the acquaintance planned to stand for a district council.
- C. Both immediately applied for the same district council seat.
- D. The speaker applied to become a lecturer; the acquaintance applied to parliament.

Answer: **B**. The distinction is expressed by “районный” for the acquaintance and “Областной” for the speaker.

- A: He reports submitting documents and does not describe a withdrawal.
- B: The distinction is expressed by “районный” for the acquaintance and “Областной” for the speaker.
- C: The speaker names the regional council, a different body.
- D: Both were already lecturers; the applications discussed concern elected office.

Evidence:

> c5: И говорит: «Ты знаешь, я решил пойти на выборы,

> c6: баллотироваться в районный совет народных депутатов».

> c8: И я иду дальше по улице, смотрю, думаю: «Так. Нет. Ну, надо же пойти на выборы».

> c9: И пошёл подавать документы в Областной совет.

> c10: Действительно, подал.

**What changes as the speaker reflects after submitting his documents?**

- A. He decides that Yeltsin has enough support and no longer needs his vote.
- B. He concludes that elections are pointless and abandons his candidacy.
- C. He realizes that his acquaintance has already nominated him without consent.
- D. His initial decision to run acquires the specific purpose of supporting Yeltsin.

Answer: **D**. Reflection follows the initial application and supplies a political objective for his participation.

- A: He explicitly reasons that Yeltsin will need votes.
- B: He goes on to a nomination meeting and states his intention to support Yeltsin.
- C: The account describes his own decisions and applications, not unauthorized nomination.
- D: Reflection follows the initial application and supplies a political objective for his participation.

Evidence:

> c10: Действительно, подал.

> c11: А потом стал думать. Что ж получается?

> c12: Сейчас будет сформирован Съезд народных депутатов в Верховный совет России

> c13: и там будет решаться вопрос о Ельцине. Так?

> c14: И ему нужны будут голоса.

> c15: И я пошёл

> c16: на собрание по выдвижению кандидатов

> c17: и я сказал, что пойду поддерживать Ельцина.


Review notes: The speaker’s compressed institutional wording is preserved in the Russian captions; the English renders the gist of that fragment without using it to test constitutional history. The 61.05-second original slightly exceeds the guide’s 60-second level-2 monologue figure if that figure were applied directly to source audio; it is flagged, not silently relabeled.

Aleksandr Pochinok voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source](https://commons.wikimedia.org/wiki/File:Aleksandr_Pochinok_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=788397533)


## ru-rev26-l-tsipko — A retrospective encounter

Provisional level **2+**. Nested reported speech, institutional vocabulary and a contrast between suspicion and protection; historical allusions are challenging but are not tested as outside knowledge.

Listen to a speaker recalling an unexpected encounter on a street.

[Play bundled audio](audio/ru-rev26-l-tsipko.mp3) — 64.14 seconds

c1 (00:00:00.000–00:00:04.334): Мне когда-то на улице, на Ильинке лет пять назад,

c2 (00:00:04.383–00:00:08.518): встретился такой мужчина — ну, где-то моего возраста —

c3 (00:00:08.541–00:00:10.743): ко мне подошел, говорит: Ципко? — Да.

c4 (00:00:10.792–00:00:13.342): А потом говорит: «Я полковник Никифоров.

c5 (00:00:13.372–00:00:15.767): Я хочу Вам представиться.

c6 (00:00:15.801–00:00:19.704): Я 15 лет в КГБ вёл Ваше дело».

c7 (00:00:19.737–00:00:25.172): (Смеётся) А, и кстати, вот интересно. Он сказал: было 17 серьёзных доносов.

c8 (00:00:25.194–00:00:26.797): Но 2-3 я знал.

c9 (00:00:26.927–00:00:31.284): И он говорил: «Вот вам повезло в жизни.

c10 (00:00:31.334–00:00:36.282): Вы были, с нашей точки зрения, антисоветчик, веховец».

c11 (00:00:36.316–00:00:38.486): Это вот эти доносы я имею в виду.

c12 (00:00:38.533–00:00:40.482): А что такое веховец? Это белые!

c13 (00:00:40.553–00:00:42.690): Это такой либеральный русский патриотизм.

c14 (00:00:42.756–00:00:45.294): «Но Вас всегда кто-то защищал!

c15 (00:00:45.748–00:00:50.268): И мы, — говорит, — когда уже в начале,

c16 (00:00:50.303–00:00:53.207): в середине 80-х встал вопрос:

c17 (00:00:53.227–00:00:58.490): брать Вас под оперативную разработку», — такое он мне сказал.

c18 (00:00:58.524–00:01:01.477): Говорит «В это время появился Горбачёв

c19 (00:01:01.509–00:01:04.059): и Вас взял в ЦК КПСС».


### English translation

Once, about five years ago, on Ilyinka Street, I met a man roughly my age. He came up to me and said: “Tsipko?” “Yes.” Then he said: “I am Colonel Nikiforov. I would like to introduce myself. I handled your case in the KGB for fifteen years.” [Laughs.] And, incidentally, this is interesting: he said there had been seventeen serious denunciations. But I knew of two or three. He said: “You were lucky in life. From our point of view, you were anti-Soviet, a Vekhi supporter.” I mean those denunciations. And what is a Vekhi supporter? The Whites! A kind of liberal Russian patriotism. “But someone was always protecting you! And when, in the early—in the mid-eighties—the question arose of putting you under operational investigation,” that is what he said to me, “Gorbachev appeared at that time and brought you into the CPSU Central Committee.”

English word count: 147. Translation review pending.


### Questions and answer evidence

**What makes the stranger’s introduction significant to the speaker’s account?**

- A. The man says he met the speaker for the first time at a party meeting.
- B. The man introduces himself as one of the people who submitted a denunciation.
- C. The man says he had handled the speaker’s KGB case for many years.
- D. The man claims to have been the speaker’s university teacher.

Answer: **C**. The encounter becomes a retrospective disclosure of the stranger’s claimed surveillance role.

- A: The significance is his claimed prior official involvement, not a party meeting.
- B: He identifies himself as the officer handling the case, not as a denunciation writer.
- C: The encounter becomes a retrospective disclosure of the stranger’s claimed surveillance role.
- D: No university teaching relationship is described.

Evidence:

> c1: Мне когда-то на улице, на Ильинке лет пять назад,

> c2: встретился такой мужчина — ну, где-то моего возраста —

> c3: ко мне подошел, говорит: Ципко? — Да.

> c4: А потом говорит: «Я полковник Никифоров.

> c5: Я хочу Вам представиться.

> c6: Я 15 лет в КГБ вёл Ваше дело».

**What contrast does the officer draw in explaining why the speaker was “lucky”?**

- A. He knew every allegation against him but chose to ignore them all.
- B. He was viewed with suspicion but repeatedly benefited from protection.
- C. He avoided criticism because nobody had ever reported him.
- D. He was openly trusted by the KGB but rejected by every other institution.

Answer: **B**. The officer’s account juxtaposes hostile assessments and contemplated investigation with repeated protection and entry into the Central Committee.

- A: He says he knew of only two or three denunciations, and does not say he ignored them.
- B: The officer’s account juxtaposes hostile assessments and contemplated investigation with repeated protection and entry into the Central Committee.
- C: The officer reports seventeen serious denunciations.
- D: The account describes KGB suspicion and protection from elsewhere.

Evidence:

> c7: (Смеётся) А, и кстати, вот интересно. Он сказал: было 17 серьёзных доносов.

> c8: Но 2-3 я знал.

> c9: И он говорил: «Вот вам повезло в жизни.

> c10: Вы были, с нашей точки зрения, антисоветчик, веховец».

> c11: Это вот эти доносы я имею в виду.

> c14: «Но Вас всегда кто-то защищал!

> c15: И мы, — говорит, — когда уже в начале,

> c16: в середине 80-х встал вопрос:

> c17: брать Вас под оперативную разработку», — такое он мне сказал.

> c18: Говорит «В это время появился Горбачёв

> c19: и Вас взял в ЦК КПСС».

**What does the comparison of seventeen with two or three reveal?**

- A. Seventeen people were investigated, but only two or three were arrested.
- B. The speaker personally wrote seventeen reports about two or three officers.
- C. The officer claims a larger number of denunciations than the speaker had previously known about.
- D. Only two or three of seventeen allegations were found to be true.

Answer: **C**. The speaker contrasts what the officer says with the smaller number he himself knew.

- A: No such count of investigations or arrests is given.
- B: This reverses the speaker’s role and invents a different relationship between the figures.
- C: The speaker contrasts what the officer says with the smaller number he himself knew.
- D: The figures concern awareness, not findings about truth.

Evidence:

> c7: (Смеётся) А, и кстати, вот интересно. Он сказал: было 17 серьёзных доносов.

> c8: Но 2-3 я знал.


Review notes: 

Aleksandr Tsipko voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source](https://commons.wikimedia.org/wiki/File:Aleksandr_Tsipko_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=788399495)


## ru-rev26-l-kolesnikov — A view of professional development

Provisional level **3**. Level-3 stretch candidate: abstract professional values, hedged explanations and an evaluative contrast between public recognition and mastery. Could be revised to 2+ after review.

Listen to a journalist discussing changes of career within the media.

[Play bundled audio](audio/ru-rev26-l-kolesnikov.mp3) — 68.57 seconds

c1 (00:00:00.177–00:00:07.044): Очень много передо мной, на моих глазах,

c2 (00:00:07.066–00:00:11.597): журналистов, которые поработали-поработали журналистами,

c3 (00:00:12.004–00:00:15.777): какой-то свой, может быть, внутренний ресурс выработали,

c4 (00:00:15.815–00:00:17.884): а, может быть, некий внешний,

c5 (00:00:17.905–00:00:24.423): получили какую-то известность в том, что они делают,

c6 (00:00:24.512–00:00:28.013): и очень быстро с этим покончили.

c7 (00:00:28.066–00:00:32.527): Например, пишущий журналист взял и ушёл на телевидение.

c8 (00:00:33.319–00:00:38.179): И вот там начал

c9 (00:00:38.245–00:00:42.270): новую биографию, в новой профессии; на самом деле, мне кажется,

c10 (00:00:42.281–00:00:46.766): телевизионная журналистика — это просто другая профессия.

c11 (00:00:49.290–00:00:53.755): А вот то, чем человек занимался,

c12 (00:00:53.778–00:00:56.252): дело-то осталось не сделанным.

c13 (00:00:58.618–00:01:03.470): По этой газетной журналистике, я глубоко убеждён,

c14 (00:01:03.537–00:01:08.571): можно идти всю жизнь и учиться, и учиться писать


### English translation

Before me, before my own eyes, there have been many journalists who worked as journalists for a while, perhaps exhausted some inner resource—or perhaps an external one—gained a certain reputation in what they did, and very quickly put an end to it. For example, a print journalist suddenly moved into television. And there began a new life story, in a new profession. In fact, it seems to me that television journalism is simply a different profession. But the work that the person had been doing remained unfinished. In newspaper journalism, I am deeply convinced, you can keep going all your life, learning and learning how to write.

English word count: 109. Translation review pending.


### Questions and answer evidence

**How does the speaker frame a print journalist’s move into television?**

- A. As a change of profession that can leave the earlier craft unfinished.
- B. As the inevitable final stage of mastering newspaper writing.
- C. As proof that television requires no professional skill.
- D. As a temporary assignment that always leads back to newspapers.

Answer: **A**. His evaluative frame is a new profession accompanied by unfinished work in the previous one.

- A: His evaluative frame is a new profession accompanied by unfinished work in the previous one.
- B: He calls it a different profession and says the earlier work remains unfinished.
- C: Calling it a different profession does not imply that it requires no skill.
- D: The speaker describes a new professional biography, not a guaranteed temporary move.

Evidence:

> c7: Например, пишущий журналист взял и ушёл на телевидение.

> c8: И вот там начал

> c9: новую биографию, в новой профессии; на самом деле, мне кажется,

> c10: телевизионная журналистика — это просто другая профессия.

> c11: А вот то, чем человек занимался,

> c12: дело-то осталось не сделанным.

**How certain is the speaker about why some journalists leave their earlier work?**

- A. He identifies lack of public recognition as the sole proven cause.
- B. He states that every departure is required by an employer.
- C. He claims to have established the reason through a formal study.
- D. He offers possible explanations rather than one definite cause for everyone.

Answer: **D**. Repeated “может быть” hedges explanations involving inner or external resources.

- A: He mentions that they gained recognition and uses “может быть” for possible explanations.
- B: No universal employer requirement is stated.
- C: He describes personal observation and possibilities, not a study.
- D: Repeated “может быть” hedges explanations involving inner or external resources.

Evidence:

> c1: Очень много передо мной, на моих глазах,

> c2: журналистов, которые поработали-поработали журналистами,

> c3: какой-то свой, может быть, внутренний ресурс выработали,

> c4: а, может быть, некий внешний,

> c5: получили какую-то известность в том, что они делают,

> c6: и очень быстро с этим покончили.

**Which belief best explains his criticism of leaving newspaper journalism behind?**

- A. Public recognition does not mean that a writer has finished developing the craft.
- B. A successful journalist should stop learning once a reputation is established.
- C. Changing media is the only way to improve one’s writing.
- D. Professional development is possible only before a journalist becomes well known.

Answer: **A**. Recognition is followed by departure, but the speaker insists that the craft remains unfinished and can be developed throughout life.

- A: Recognition is followed by departure, but the speaker insists that the craft remains unfinished and can be developed throughout life.
- B: The final sentence explicitly describes lifelong learning.
- C: He says newspaper journalism itself offers a lifetime of learning.
- D: The contrast with unfinished work and lifelong learning rejects such an endpoint.

Evidence:

> c5: получили какую-то известность в том, что они делают,

> c11: А вот то, чем человек занимался,

> c12: дело-то осталось не сделанным.

> c13: По этой газетной журналистике, я глубоко убеждён,

> c14: можно идти всю жизнь и учиться, и учиться писать


Review notes: 

Andrej Kolesnikov voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source](https://commons.wikimedia.org/wiki/File:Andrej_Kolesnikov_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=795279837)


## ru-rev26-l-nemtsov — Explaining a public concern

Provisional level **2+**. Extended causal account with colloquial evaluation, technical references and a shift from private research to public explanation; source claims must remain attributed.

Listen to a speaker recalling a family conversation and his response.

[Play bundled audio](audio/ru-rev26-l-nemtsov.mp3) — 74.95 seconds

c1 (00:00:00.000–00:00:03.260): Мама у меня врач, заслуженный врач, она врач-педиатр детский.

c2 (00:00:05.226–00:00:08.462): Врач лаборант, она выдающийся человек, я ею очень горжусь.

c3 (00:00:08.720–00:00:13.839): И она, будучи врачом, а огромное количество детей поступало с лейкозами,

c4 (00:00:14.758–00:00:17.492): с такими новообразованиями, прямо грудные дети.

c5 (00:00:17.541–00:00:21.040): И мать безумно боялась, что эта атомная станция,

c6 (00:00:21.089–00:00:25.505): которая есть не что иное, как экспериментальная ядерная котельная,

c7 (00:00:25.538–00:00:27.871): вы должны понимать, это не электростанция,

c8 (00:00:27.920–00:00:32.769): а это в черте города хотели построить атомную котельную

c9 (00:00:32.819–00:00:37.184): с лозунгом «Мирный атом – в каждый дом», (Смеётся) и можете себе представить,

c10 (00:00:37.239–00:00:42.200): под гигантским давлением горячая вода, там давление 15 атмосфер, 20 атмосфер,

c11 (00:00:42.249–00:00:46.514): вода должна была поступать в эту гнилую коммунальную систему.

c12 (00:00:46.719–00:00:49.037): И так трубы рвутся, и так всё не работает.

c13 (00:00:49.058–00:00:51.234): И всё должно отапливать.

c14 (00:00:51.956–00:00:55.854): Народ естественно стал страдать радиофобией,

c15 (00:00:56.412–00:00:59.171): и вдруг мне мама говорит: «Слушай, ну, ты физик,

c16 (00:00:59.220–00:01:02.188): это неправильно, это непатриотично

c17 (00:01:02.237–00:01:04.755): и то, что пишешь диссертацию, никому это не надо,

c18 (00:01:04.779–00:01:07.536): а ты давай людям объясни с научной точки зрения,

c19 (00:01:07.570–00:01:11.188): какие есть риски, какие угрозы и что нам делать и так далее.

c20 (00:01:11.471–00:01:14.945): И тогда я впервые в жизни написал письмо в газету.


### English translation

My mother is a doctor, an honored doctor, a pediatrician. A laboratory doctor—she is an outstanding person, and I am very proud of her. As a doctor, she saw a huge number of children admitted with leukemia, with such tumors, even tiny babies. My mother was terribly afraid that this nuclear station—which was nothing other than an experimental nuclear boiler plant, you must understand, not a power station; they wanted to build a nuclear boiler plant within the city, with the slogan “The peaceful atom in every home” [laughs]—imagine it: hot water under enormous pressure, fifteen or twenty atmospheres, would enter this rotten municipal system. The pipes already burst; things already do not work. And it was supposed to heat everything. People naturally began suffering from fear of radiation. Suddenly my mother said: “Listen, you are a physicist. This is wrong, unpatriotic, and your writing a dissertation is of no use to anyone. You should explain to people, scientifically, what the risks and threats are, what we should do, and so on.” Then, for the first time in my life, I wrote a letter to a newspaper.

English word count: 190. Translation review pending.


### Questions and answer evidence

**Which combination is central to the infrastructure concern he describes?**

- A. High-pressure hot water would enter a municipal system whose pipes already failed.
- B. Low-pressure cold water would replace every damaged pipe before use.
- C. A completed power station had already supplied reliable electricity for decades.
- D. The city had no heating network, so there was no system to connect to.

Answer: **A**. The stated concern links pressure in the proposed heating supply to weaknesses in the existing network.

- A: The stated concern links pressure in the proposed heating supply to weaknesses in the existing network.
- B: The account describes high pressure and existing failures, not prior replacement.
- C: He emphasizes a proposed boiler plant, not an established electricity station.
- D: His concern specifically involves the existing, deteriorated municipal system.

Evidence:

> c6: которая есть не что иное, как экспериментальная ядерная котельная,

> c7: вы должны понимать, это не электростанция,

> c8: а это в черте города хотели построить атомную котельную

> c10: под гигантским давлением горячая вода, там давление 15 атмосфер, 20 атмосфер,

> c11: вода должна была поступать в эту гнилую коммунальную систему.

> c12: И так трубы рвутся, и так всё не работает.

> c13: И всё должно отапливать.

**What did his mother want him to do with his expertise?**

- A. Assure residents that the project involved no risks at all.
- B. Use physics to explain risks and possible responses to the public.
- C. Keep his attention entirely on completing his dissertation.
- D. Take over her clinical work treating children in hospital.

Answer: **B**. The mother redirects his scientific expertise toward public explanation.

- A: She asks him to explain risks and threats; no assurance of zero risk is requested.
- B: The mother redirects his scientific expertise toward public explanation.
- C: She explicitly criticizes that priority in the reported conversation.
- D: She appeals to him as a physicist, not as a replacement physician.

Evidence:

> c15: и вдруг мне мама говорит: «Слушай, ну, ты физик,

> c16: это неправильно, это непатриотично

> c17: и то, что пишешь диссертацию, никому это не надо,

> c18: а ты давай людям объясни с научной точки зрения,

> c19: какие есть риски, какие угрозы и что нам делать и так далее.

**What action concludes the account?**

- A. He accepted a hospital position working alongside his mother.
- B. He wrote his first letter to a newspaper.
- C. He completed the proposed heating plant’s design.
- D. He published a dissertation proving a link to childhood leukemia.

Answer: **B**. The final sentence states the concrete action following his mother’s appeal.

- A: No hospital appointment is described.
- B: The final sentence states the concrete action following his mother’s appeal.
- C: No design work by the speaker is reported.
- D: Neither completion nor proof of such a causal link is reported.

Evidence:

> c20: И тогда я впервые в жизни написал письмо в газету.


Review notes: A historical personal account, not technical guidance about nuclear safety. Questions do not imply that a proposed plant caused the illnesses mentioned; the recording does not establish that claim.

Boris Nemtsov voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source](https://commons.wikimedia.org/wiki/File:Boris_Nemtsov_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=829517542)


## ru-rev26-l-osetinskaya — Information and its limitations

Provisional level **3**. Level-3 stretch candidate: abstract evaluation of information, a concession about neutrality and an example that qualifies the speaker’s ideal. Short but conceptually complete; duration alone does not confer a level.

Listen to a media professional discussing how information reaches people.

[Play bundled audio](audio/ru-rev26-l-osetinskaya.mp3) — 49.87 seconds

c1 (00:00:00.000–00:00:03.527): Суждений, в общем, у нас на основе информации, нас шесть миллиардов,

c2 (00:00:03.594–00:00:06.196): но кому-то интересно одно, кому-то интересно другое.

c3 (00:00:06.222–00:00:12.190): Особенно в наш век пропаганды в широком смысле, не только в России,

c4 (00:00:12.239–00:00:17.471): в наш век манипулирования людьми через массу технологий.

c5 (00:00:17.505–00:00:21.264): Ну, просто человеческий мозг — это очень удобный объект для манипулирования:

c6 (00:00:23.618–00:00:26.818): и со стороны компаний, и со стороны политиков,

c7 (00:00:26.867–00:00:29.238): и со стороны каких-то общественных сил.

c8 (00:00:29.908–00:00:36.134): Мне кажется, ценность такой чистой информации, она возрастает в разы.

c9 (00:00:36.298–00:00:38.528): Другое дело — конечно, я реалист,

c10 (00:00:38.561–00:00:43.602): я понимаю, что невозможно передать информацию, не прикоснувшись к ней.

c11 (00:00:43.625–00:00:48.060): Искажение происходит: вы подумали, но вы высказали — это уже разное.

c12 (00:00:48.120–00:00:49.868): Вы уже сделали ошибку.


### English translation

There are, in general, judgments based on information—there are six billion of us—but one person is interested in one thing and another in something else. Especially in our age of propaganda in the broad sense, not only in Russia, in our age of manipulating people through a mass of technologies. The human brain is simply a very convenient object for manipulation: by companies, politicians and various social forces. It seems to me that the value of such pure information increases many times over. On the other hand, of course, I am a realist: I understand that it is impossible to transmit information without touching it. Distortion occurs: you thought something, but then you expressed it, and those are already different things. You have already made an error.

English word count: 129. Translation review pending.


### Questions and answer evidence

**How broadly does the speaker frame the problem of manipulation?**

- A. It concerns companies only, while political communication is exempt.
- B. It affects only people who have no interest in current affairs.
- C. It involves commercial, political and social actors and is not confined to Russia.
- D. It is limited to Russian politicians using one particular technology.

Answer: **C**. The speaker broadens both the geographic scope and the range of possible manipulators.

- A: Politicians and social forces are explicitly included.
- B: Different interests are mentioned, but no such limitation is made.
- C: The speaker broadens both the geographic scope and the range of possible manipulators.
- D: She explicitly extends the scope beyond Russia and lists several kinds of actors.

Evidence:

> c2: но кому-то интересно одно, кому-то интересно другое.

> c3: Особенно в наш век пропаганды в широком смысле, не только в России,

> c4: в наш век манипулирования людьми через массу технологий.

> c5: Ну, просто человеческий мозг — это очень удобный объект для манипулирования:

> c6: и со стороны компаний, и со стороны политиков,

> c7: и со стороны каких-то общественных сил.

**How does the speaker qualify her praise of “pure information”?**

- A. She values it highly but acknowledges that communicating information inevitably changes it.
- B. She concludes that information has no value because perfect transmission is impossible.
- C. She claims that professional communicators can remove every trace of distortion.
- D. She argues that only commercial information can remain completely neutral.

Answer: **A**. The concession introduced by “Другое дело” tempers the ideal without abandoning it.

- A: The concession introduced by “Другое дело” tempers the ideal without abandoning it.
- B: She maintains its increased value while acknowledging a limitation.
- C: She says transmission without alteration is impossible.
- D: No category is exempted from her general qualification.

Evidence:

> c8: Мне кажется, ценность такой чистой информации, она возрастает в разы.

> c9: Другое дело — конечно, я реалист,

> c10: я понимаю, что невозможно передать информацию, не прикоснувшись к ней.

> c11: Искажение происходит: вы подумали, но вы высказали — это уже разное.

> c12: Вы уже сделали ошибку.

**What is the point of her contrast between thinking something and expressing it?**

- A. It proves that every speaker consciously intends to manipulate listeners.
- B. It shows that spoken statements are always more accurate than private thoughts.
- C. It establishes that people should never share information with others.
- D. It illustrates that distortion can arise in communication even without a deliberate attempt to deceive.

Answer: **D**. The thought-to-expression example supports the broader claim that transmission itself can alter information.

- A: The example concerns the gap between thought and expression, not universal deliberate intent.
- B: She stresses a difference and resulting error, not superior accuracy.
- C: The example explains a limitation; it does not prescribe total silence.
- D: The thought-to-expression example supports the broader claim that transmission itself can alter information.

Evidence:

> c9: Другое дело — конечно, я реалист,

> c10: я понимаю, что невозможно передать информацию, не прикоснувшись к ней.

> c11: Искажение происходит: вы подумали, но вы высказали — это уже разное.

> c12: Вы уже сделали ошибку.


Review notes: Retain the historical “six billion” wording rather than silently updating it. The opening is conversational and syntactically loose. Teacher audition should assess whether this standalone excerpt supplies enough context.

Elizaveta Osetinskaya voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source](https://commons.wikimedia.org/wiki/File:Elizaveta_Osetinskaya_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=1227976514)


# Source attribution and transformations

This package contains independently licensed components. Credits do not imply endorsement by the speakers, publishers, Wikimedia, NFLC, DLI or the DLPT program.

## ru-rev26-r-smithsonian — Opening a museum collection

Смитсоновский институт перевёл 2.8 миллионов изображений в общественное достояние — OpenNET; Russian Wikinews contributors; excerpt from Russian Wikinews revision 1145193; source license CC-BY-4.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source page](https://ru.wikinews.org/wiki/%D0%A1%D0%BC%D0%B8%D1%82%D1%81%D0%BE%D0%BD%D0%BE%D0%B2%D1%81%D0%BA%D0%B8%D0%B9_%D0%B8%D0%BD%D1%81%D1%82%D0%B8%D1%82%D1%83%D1%82_%D0%BF%D0%B5%D1%80%D0%B5%D0%B2%D1%91%D0%BB_2.8_%D0%BC%D0%B8%D0%BB%D0%BB%D0%B8%D0%BE%D0%BD%D0%BE%D0%B2_%D0%B8%D0%B7%D0%BE%D0%B1%D1%80%D0%B0%D0%B6%D0%B5%D0%BD%D0%B8%D0%B9_%D0%B2_%D0%BE%D0%B1%D1%89%D0%B5%D1%81%D1%82%D0%B2%D0%B5%D0%BD%D0%BD%D0%BE%D0%B5_%D0%B4%D0%BE%D1%81%D1%82%D0%BE%D1%8F%D0%BD%D0%B8%D0%B5) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=1145193) · [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

Upstream publication: http://www.opennet.ru/opennews/art.shtml?num=52436

Wikinews contributions: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). English translation is an adaptation under CC-BY-4.0; relevant Wikinews contribution attribution is retained.

Changes: source paragraphs selected; HTML and whitespace normalized; English translation and questions added.

## ru-rev26-r-luxembourg — A transport policy and its funding

Люксембург сделал общественный транспорт бесплатным, чтобы разгрузить дороги от автомобилей — PanARMENIAN.Net; Russian Wikinews contributors; excerpt from Russian Wikinews revision 16133651; source license CC-BY-3.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source page](https://ru.wikinews.org/wiki/%D0%9B%D1%8E%D0%BA%D1%81%D0%B5%D0%BC%D0%B1%D1%83%D1%80%D0%B3_%D1%81%D0%B4%D0%B5%D0%BB%D0%B0%D0%BB_%D0%BE%D0%B1%D1%89%D0%B5%D1%81%D1%82%D0%B2%D0%B5%D0%BD%D0%BD%D1%8B%D0%B9_%D1%82%D1%80%D0%B0%D0%BD%D1%81%D0%BF%D0%BE%D1%80%D1%82_%D0%B1%D0%B5%D1%81%D0%BF%D0%BB%D0%B0%D1%82%D0%BD%D1%8B%D0%BC%2C_%D1%87%D1%82%D0%BE%D0%B1%D1%8B_%D1%80%D0%B0%D0%B7%D0%B3%D1%80%D1%83%D0%B7%D0%B8%D1%82%D1%8C_%D0%B4%D0%BE%D1%80%D0%BE%D0%B3%D0%B8_%D0%BE%D1%82_%D0%B0%D0%B2%D1%82%D0%BE%D0%BC%D0%BE%D0%B1%D0%B8%D0%BB%D0%B5%D0%B9) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=16133651) · [CC-BY-3.0](https://creativecommons.org/licenses/by/3.0/)

Upstream publication: http://www.panarmenian.net/rus/news/278466/

Wikinews contributions: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). English translation is an adaptation under CC-BY-3.0; relevant Wikinews contribution attribution is retained.

Changes: source paragraphs selected; HTML and whitespace normalized; English translation and questions added.

## ru-rev26-r-white — A coating and a proposed environmental benefit

Ученые из США создали самую белую в мире краску — NEWSru.com; Russian Wikinews contributors; excerpt from Russian Wikinews revision 17309576; source license CC-BY-4.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source page](https://ru.wikinews.org/wiki/%D0%A3%D1%87%D0%B5%D0%BD%D1%8B%D0%B5_%D0%B8%D0%B7_%D0%A1%D0%A8%D0%90_%D1%81%D0%BE%D0%B7%D0%B4%D0%B0%D0%BB%D0%B8_%D1%81%D0%B0%D0%BC%D1%83%D1%8E_%D0%B1%D0%B5%D0%BB%D1%83%D1%8E_%D0%B2_%D0%BC%D0%B8%D1%80%D0%B5_%D0%BA%D1%80%D0%B0%D1%81%D0%BA%D1%83) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=17309576) · [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

Upstream publication: https://www.newsru.com/hitech/16Apr2021/white_paint.html

Wikinews contributions: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). English translation is an adaptation under CC-BY-4.0; relevant Wikinews contribution attribution is retained.

Changes: source paragraphs selected; HTML and whitespace normalized; English translation and questions added.

## ru-rev26-r-workweek — The argument for a shorter working week

В России анонсировали сокращение рабочей недели до четырех дней из-за синдрома выгорания на работе. Даже назван примерный год — NEWSru.com; Russian Wikinews contributors; excerpt from Russian Wikinews revision 17916063; source license CC-BY-4.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source page](https://ru.wikinews.org/wiki/%D0%92_%D0%A0%D0%BE%D1%81%D1%81%D0%B8%D0%B8_%D0%B0%D0%BD%D0%BE%D0%BD%D1%81%D0%B8%D1%80%D0%BE%D0%B2%D0%B0%D0%BB%D0%B8_%D1%81%D0%BE%D0%BA%D1%80%D0%B0%D1%89%D0%B5%D0%BD%D0%B8%D0%B5_%D1%80%D0%B0%D0%B1%D0%BE%D1%87%D0%B5%D0%B9_%D0%BD%D0%B5%D0%B4%D0%B5%D0%BB%D0%B8_%D0%B4%D0%BE_%D1%87%D0%B5%D1%82%D1%8B%D1%80%D0%B5%D1%85_%D0%B4%D0%BD%D0%B5%D0%B9_%D0%B8%D0%B7-%D0%B7%D0%B0_%D1%81%D0%B8%D0%BD%D0%B4%D1%80%D0%BE%D0%BC%D0%B0_%D0%B2%D1%8B%D0%B3%D0%BE%D1%80%D0%B0%D0%BD%D0%B8%D1%8F_%D0%BD%D0%B0_%D1%80%D0%B0%D0%B1%D0%BE%D1%82%D0%B5._%D0%94%D0%B0%D0%B6%D0%B5_%D0%BD%D0%B0%D0%B7%D0%B2%D0%B0%D0%BD_%D0%BF%D1%80%D0%B8%D0%BC%D0%B5%D1%80%D0%BD%D1%8B%D0%B9_%D0%B3%D0%BE%D0%B4) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=17916063) · [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

Upstream publication: https://www.newsru.com/finance/11Jun2019/4days.html

Wikinews contributions: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). English translation is an adaptation under CC-BY-4.0; relevant Wikinews contribution attribution is retained.

Changes: source paragraphs selected; HTML and whitespace normalized; English translation and questions added.

## ru-rev26-r-energy — Interpreting an electricity transition

В 2020 году европейские потребители впервые в истории получили наибольшую долю энергии из возобновляемых источников — NEWSru.com; Russian Wikinews contributors; excerpt from Russian Wikinews revision 17309601; source license CC-BY-4.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source page](https://ru.wikinews.org/wiki/%D0%92_2020_%D0%B3%D0%BE%D0%B4%D1%83_%D0%B5%D0%B2%D1%80%D0%BE%D0%BF%D0%B5%D0%B9%D1%81%D0%BA%D0%B8%D0%B5_%D0%BF%D0%BE%D1%82%D1%80%D0%B5%D0%B1%D0%B8%D1%82%D0%B5%D0%BB%D0%B8_%D0%B2%D0%BF%D0%B5%D1%80%D0%B2%D1%8B%D0%B5_%D0%B2_%D0%B8%D1%81%D1%82%D0%BE%D1%80%D0%B8%D0%B8_%D0%BF%D0%BE%D0%BB%D1%83%D1%87%D0%B8%D0%BB%D0%B8_%D0%BD%D0%B0%D0%B8%D0%B1%D0%BE%D0%BB%D1%8C%D1%88%D1%83%D1%8E_%D0%B4%D0%BE%D0%BB%D1%8E_%D1%8D%D0%BD%D0%B5%D1%80%D0%B3%D0%B8%D0%B8_%D0%B8%D0%B7_%D0%B2%D0%BE%D0%B7%D0%BE%D0%B1%D0%BD%D0%BE%D0%B2%D0%BB%D1%8F%D0%B5%D0%BC%D1%8B%D1%85_%D0%B8%D1%81%D1%82%D0%BE%D1%87%D0%BD%D0%B8%D0%BA%D0%BE%D0%B2) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=17309601) · [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

Upstream publication: https://www.newsru.com/hitech/25Jan2021/eu_renew.html

Wikinews contributions: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). English translation is an adaptation under CC-BY-4.0; relevant Wikinews contribution attribution is retained.

Changes: source paragraphs selected; HTML and whitespace normalized; English translation and questions added.

## ru-rev26-r-access — A judgment and the limits of enforcement

Американское издательство выиграло суд о защите авторских прав против проекта Sci-Hub — NEWSru.com; Russian Wikinews contributors; excerpt from Russian Wikinews revision 17595447; source license CC-BY-4.0, Wikinews contributions CC BY 4.0. Formatting normalized; English translation added for this package.

[Source page](https://ru.wikinews.org/wiki/%D0%90%D0%BC%D0%B5%D1%80%D0%B8%D0%BA%D0%B0%D0%BD%D1%81%D0%BA%D0%BE%D0%B5_%D0%B8%D0%B7%D0%B4%D0%B0%D1%82%D0%B5%D0%BB%D1%8C%D1%81%D1%82%D0%B2%D0%BE_%D0%B2%D1%8B%D0%B8%D0%B3%D1%80%D0%B0%D0%BB%D0%BE_%D1%81%D1%83%D0%B4_%D0%BE_%D0%B7%D0%B0%D1%89%D0%B8%D1%82%D0%B5_%D0%B0%D0%B2%D1%82%D0%BE%D1%80%D1%81%D0%BA%D0%B8%D1%85_%D0%BF%D1%80%D0%B0%D0%B2_%D0%BF%D1%80%D0%BE%D1%82%D0%B8%D0%B2_%D0%BF%D1%80%D0%BE%D0%B5%D0%BA%D1%82%D0%B0_Sci-Hub) · [Pinned revision](https://ru.wikinews.org/w/index.php?oldid=17595447) · [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

Upstream publication: https://www.newsru.com/world/10Nov2017/scihub.html

Wikinews contributions: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). English translation is an adaptation under CC-BY-4.0; relevant Wikinews contribution attribution is retained.

Changes: source paragraphs selected; HTML and whitespace normalized; English translation and questions added.

## ru-rev26-l-baunov — An unexpected professional opportunity

Aleksandr Baunov voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source page](https://commons.wikimedia.org/wiki/File:Aleksandr_Baunov_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=788393473) · [CC-BY-3.0](https://creativecommons.org/licenses/by/3.0/)

Wikimedia Commons TimedText contributors, Aleksandr Baunov voice.oga.ru.srt, revision 610535414, CC BY-SA 4.0. Original SRT preserved; whitespace normalized in display text; derivative VTT and English translation added.

[Published transcript](https://commons.wikimedia.org/wiki/TimedText:Aleksandr_Baunov_voice.oga.ru.srt) · [Pinned transcript](https://commons.wikimedia.org/w/index.php?oldid=610535414) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

The added English translation and derivative transcript formatting are distributed under CC BY-SA 4.0. Audio retains its separate CC BY 3.0 license.

Changes: complete released audio transcoded to MP3; original preserved; derivative caption endpoints clamped where documented; translation and questions added.

## ru-rev26-l-pochinok — A decision to enter politics

Aleksandr Pochinok voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source page](https://commons.wikimedia.org/wiki/File:Aleksandr_Pochinok_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=788397533) · [CC-BY-3.0](https://creativecommons.org/licenses/by/3.0/)

Wikimedia Commons TimedText contributors, Aleksandr Pochinok voice.oga.ru.srt, revision 629077635, CC BY-SA 4.0. Original SRT preserved; whitespace normalized in display text; derivative VTT and English translation added.

[Published transcript](https://commons.wikimedia.org/wiki/TimedText:Aleksandr_Pochinok_voice.oga.ru.srt) · [Pinned transcript](https://commons.wikimedia.org/w/index.php?oldid=629077635) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

The added English translation and derivative transcript formatting are distributed under CC BY-SA 4.0. Audio retains its separate CC BY 3.0 license.

Changes: complete released audio transcoded to MP3; original preserved; derivative caption endpoints clamped where documented; translation and questions added.

## ru-rev26-l-tsipko — A retrospective encounter

Aleksandr Tsipko voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source page](https://commons.wikimedia.org/wiki/File:Aleksandr_Tsipko_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=788399495) · [CC-BY-3.0](https://creativecommons.org/licenses/by/3.0/)

Wikimedia Commons TimedText contributors, Aleksandr Tsipko voice.oga.ru.srt, revision 629406987, CC BY-SA 4.0. Original SRT preserved; whitespace normalized in display text; derivative VTT and English translation added.

[Published transcript](https://commons.wikimedia.org/wiki/TimedText:Aleksandr_Tsipko_voice.oga.ru.srt) · [Pinned transcript](https://commons.wikimedia.org/w/index.php?oldid=629406987) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

The added English translation and derivative transcript formatting are distributed under CC BY-SA 4.0. Audio retains its separate CC BY 3.0 license.

Changes: complete released audio transcoded to MP3; original preserved; derivative caption endpoints clamped where documented; translation and questions added.

## ru-rev26-l-kolesnikov — A view of professional development

Andrej Kolesnikov voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source page](https://commons.wikimedia.org/wiki/File:Andrej_Kolesnikov_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=795279837) · [CC-BY-3.0](https://creativecommons.org/licenses/by/3.0/)

Wikimedia Commons TimedText contributors, Andrej Kolesnikov voice.oga.ru.srt, revision 630822119, CC BY-SA 4.0. Original SRT preserved; whitespace normalized in display text; derivative VTT and English translation added.

[Published transcript](https://commons.wikimedia.org/wiki/TimedText:Andrej_Kolesnikov_voice.oga.ru.srt) · [Pinned transcript](https://commons.wikimedia.org/w/index.php?oldid=630822119) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

The added English translation and derivative transcript formatting are distributed under CC BY-SA 4.0. Audio retains its separate CC BY 3.0 license.

Changes: complete released audio transcoded to MP3; original preserved; derivative caption endpoints clamped where documented; translation and questions added.

## ru-rev26-l-nemtsov — Explaining a public concern

Boris Nemtsov voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source page](https://commons.wikimedia.org/wiki/File:Boris_Nemtsov_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=829517542) · [CC-BY-3.0](https://creativecommons.org/licenses/by/3.0/)

Wikimedia Commons TimedText contributors, Boris Nemtsov voice.oga.ru.srt, revision 611268836, CC BY-SA 4.0. Original SRT preserved; whitespace normalized in display text; derivative VTT and English translation added.

[Published transcript](https://commons.wikimedia.org/wiki/TimedText:Boris_Nemtsov_voice.oga.ru.srt) · [Pinned transcript](https://commons.wikimedia.org/w/index.php?oldid=611268836) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

The added English translation and derivative transcript formatting are distributed under CC BY-SA 4.0. Audio retains its separate CC BY 3.0 license.

Changes: complete released audio transcoded to MP3; original preserved; derivative caption endpoints clamped where documented; translation and questions added.

## ru-rev26-l-osetinskaya — Information and its limitations

Elizaveta Osetinskaya voice.oga — «Echo of Moscow» radio station archive, CC BY 3.0, via Wikimedia Commons. Complete released excerpt transcoded to MP3; no cuts, padding, speed changes or synthetic speech.

[Source page](https://commons.wikimedia.org/wiki/File:Elizaveta_Osetinskaya_voice.oga) · [Pinned revision](https://commons.wikimedia.org/w/index.php?oldid=1227976514) · [CC-BY-3.0](https://creativecommons.org/licenses/by/3.0/)

Wikimedia Commons TimedText contributors, Elizaveta Osetinskaya voice.oga.ru.srt, revision 636165842, CC BY-SA 4.0. Original SRT preserved; whitespace normalized in display text; derivative VTT and English translation added.

[Published transcript](https://commons.wikimedia.org/wiki/TimedText:Elizaveta_Osetinskaya_voice.oga.ru.srt) · [Pinned transcript](https://commons.wikimedia.org/w/index.php?oldid=636165842) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

The added English translation and derivative transcript formatting are distributed under CC BY-SA 4.0. Audio retains its separate CC BY 3.0 license.

Changes: complete released audio transcoded to MP3; original preserved; derivative caption endpoints clamped where documented; translation and questions added.
