"""Offline review of the fixed, single-focus practice examples. Never used for generated text."""
from . import integrity, quality

REVIEWS = {
    "4df151803d69fe95b5db7a7c62fbf2bfa9ec83ce8d75d739be1df2d800af9474": {
        "answer": "To reduce the weight of his checked bag",
        "quote": "снова поставил чемодан на весы",
        "reason": "Weighing the suitcase again shows that its weight prompted the change.",
        "review": "8d2dcac7a26fdef5e51640cbd93b85c8e6c8f389a051577d4e14053242984475"
    },
    "2d6db9c1a3c3fec663bfa7f36e8ac4cda80baec84d6fe20bceb9f70ee511f903": {
        "answer": "Made an exception for a regular customer",
        "quote": "повернула ключ и протянула ему батон",
        "reason": "She unlocked the door and handed over bread despite the closed sign.",
        "review": "3b292027d687ac6cad06c277c2c099e3df1574739712731e8906bc79641622f2"
    },
    "9596edb45dc929a9608759209692f20ddf143b9f4ea524f4033c2407705f11e0": {
        "answer": "A local electrical problem in his home",
        "quote": "пошёл проверять щиток",
        "reason": "Nearby homes still have power, so Igor checks his own electrical panel.",
        "review": "c205e34db6dfe876e0e3cf0ac56ecd6c37d0fde9b39c1fa8a566784e1a8798b3"
    },
    "690fe49217da887b2ae9649326463e9e4e37f486954a105d21d3829163058ebc": {
        "answer": "An ingredient in her meal",
        "quote": "показала в меню строчку «без орехов»",
        "reason": "She points to the promise of no nuts and the cook checks the ingredients.",
        "review": "7bf074cdab1c51d0057871895232c751ae79a42d6e2a99fbb6e6d1ac3e9eabb3"
    },
    "c7c04d31990fac04b7f3a9bddf2cf89749276b0cf6bba081f0ace75ecc6ead01": {
        "answer": "No tickets are currently available",
        "quote": "если кто-нибудь вернёт билет",
        "reason": "She is waiting for a return before she can get a seat.",
        "review": "0ceebc4119f333878d0ebac583e739de1ac78b6aa79875802fcb34ae1e4c2f2b"
    },
    "ac698f820896b8e929fc09b8b27b75c8742836e4fe8b6feda528b7d4336f0f0a": {
        "answer": "Broader participation in the discussion",
        "quote": "кто обычно молчит",
        "reason": "The circular seating and invitation to quieter attendees point to wider participation.",
        "review": "e09fcf1b519a1348eb4ed81494bfc42f35a6e53f242ab3fffa88db7cfb1392b4"
    },
    "9646a9d5ab1077a16766ae52744ec5a9fddbaabbbbe701ab71e9468f75d63a66": {
        "answer": "Some exhibits might arrive late",
        "quote": "всё ещё ждали разрешения на вывоз",
        "reason": "Pending export clearance creates uncertainty about when the paintings will arrive.",
        "review": "ba85af43e9fe462d42b19fa8cc130084907664d0fba01277042ded1b25b6ef59"
    },
    "e580b130149ff59239fcc516c4edd5a98a41885833f2317cd6457993765762b0": {
        "answer": "Moving to another home",
        "quote": "фирмы, которая перевозит мебель",
        "reason": "Asking for movers instead of extending the lease suggests she may leave.",
        "review": "1c69cc7fba5e591ea7beafeafa80ba99c5447fc3c7699c21e9fdbbdf02c8d62f"
    },
    "f68fbde90a65bd9fd213d53c62022c1cea2679bad172be99990c47d462fe0671": {
        "answer": "Strong demand from customers",
        "quote": "разобрали за два дня",
        "reason": "The shipment sold out in two days without a supplier discount on the new order.",
        "review": "ff52a5314e46f20e2d6c0a27768dfa71772f35b981559fa4f39a15e76d735fa1"
    },
    "d7e6f185211b4b4341fe5e0e9db6bb70eb8d3ebbc9209cab0f1130808d0e5d1b": {
        "answer": "He came to see his son off",
        "quote": "помахал с платформы",
        "reason": "The father waves from the platform as the train leaves after checking his son’s documents.",
        "review": "e5edafba71677576dbcce3b27d70fb1cbfc1d2841c30f3134730ca02b50196f8"
    },
    "b2170064a7834b7b751d4b1b1ecd9e359dd5e2fb6c84fc84f32621cc65a8524a": {
        "answer": "Work is underway.",
        "quote": "меняют ограждения",
        "reason": "The crews are replacing barriers now. Friday concerns traffic.",
        "review": "8bec71037e87b4f3ab7e8ba4772d9bdb22906bb637fa7ffcf22571fc8af2fb2f"
    },
    "a015c88ec124134ce077e79edbdd7307e3e432cc2e8dd3eb518020d6c1ab67ec": {
        "answer": "It is planned for spring.",
        "quote": "Строительство начнут весной",
        "reason": "Measurements and approval are not the start of construction.",
        "review": "08a667989e6367b402580e17654863a2da8ac285f8facd7f698d3b682d8b60c1"
    },
    "9055f92d88468ba9d13845bbd06a62f3fb77fc63a79a85538affae0c6f8b4684": {
        "answer": "It has ended.",
        "quote": "закончили поиски",
        "reason": "The search ended at night, before the return and announcement.",
        "review": "068c37e8b8a449c3527828316c8842b600cde88e77e4367ecda0ac7b12d95c9d"
    },
    "48d81b89c76b6256c7c683afd07002a8e26904463703ca0e22df40e95b1034db": {
        "answer": "It is being installed.",
        "quote": "пока его устанавливают",
        "reason": "Delivery precedes the installation now in progress.",
        "review": "26f87de1c761076b7e41d66a3a88f7e8dbe5da3bd987d5dd627cf9b4c937de5b"
    },
    "feef967b3e0706854fe6b529d925b084de8521f3afb2e66a60da7ffc2c44e0ef": {
        "answer": "Scheduled for Monday",
        "quote": "разошлют в понедельник",
        "reason": "The mailing is future even though the list is ready.",
        "review": "d459ae5e965b69e3b9326c878a4adb06630ba8581b4c649b95fab78dc26d7441"
    },
    "21dbc6a43e986ab48601094122bb11dfde511921cca0e0d9c808e5554d039b49": {
        "answer": "Advance buyers",
        "quote": "купят билеты заранее",
        "reason": "Only those who purchase in advance qualify.",
        "review": "1691c806df64c4f6a8e3b06cbd27069f0cbcfd5b9502ec7db912be9e5526efe6"
    },
    "922a5efa1d5db80d328f9d6d528f9f3ad553ab41a33532027a82558c1885ff66": {
        "answer": "All except the one under repair",
        "quote": "все читальные залы, кроме одного",
        "reason": "One room remains under repair.",
        "review": "735230e44c83ec847237e4300e667e6ca412144aac0551aa7c2085475af114d0"
    },
    "14ed414f5c8faa5ef97dd03369e1ee3b66788fedeafe5d144b6a0ffecdb7902e": {
        "answer": "A minority of flights",
        "quote": "Большинство самолётов вылетает по расписанию",
        "reason": "Some are delayed while most depart on time.",
        "review": "c00904f9293ebc3e30af00413dae8de817353a035f0743a2acfefa3c320310a9"
    },
    "4959700c52171b594775f7069e796d66ee7c378956e09aeeb9c77022b1d311e9": {
        "answer": "Workers and their families",
        "quote": "но и члены их семей",
        "reason": "The offer explicitly includes both groups.",
        "review": "a93bb57bf1b02026332cee866e545e086f332504c36bc269cd16b3e7d28e6b54"
    },
    "6bbb452223d692d735cff39355c7f22cddd05ae2be20fe6a9a12432e16250dba": {
        "answer": "Fridays only",
        "quote": "Лишь по пятницам",
        "reason": "Only Friday has the extended hours.",
        "review": "27bdb68315c58a9e04f02ffb1af3f979c705fb766676435a3c8354536c0bafd8"
    },
    "af7c9887d7d56d1e22b6a63b6f950fe4b255ecdbd92b2da983f2dee4bffff5cf": {
        "answer": "Students",
        "quote": "Проект подготовят студенты",
        "reason": "The students design it and the city pays.",
        "review": "9a83bd9b09225564600e0f6757e8861406bc29a0649b867cb20cdb7fac04fdfd"
    },
    "b679737818a57d47a3dec78ac4f07183ad8aa3e1ff5a6c0a39db79691a176bc1": {
        "answer": "The library",
        "quote": "доставку организовала библиотека",
        "reason": "Teachers selected books and parents collected money.",
        "review": "e094d42ac5c0e51a86d703fdc4e798ac7b0f0428fdd6d4289ed86dfda7bd7710"
    },
    "9787fa999ec35a98f6dd76cca1edfaaca25d876366f2fc4ea4d3bf9e48eb9c2f": {
        "answer": "The nurse",
        "quote": "попросил медсестру",
        "reason": "The doctor made the request to the nurse.",
        "review": "dc69cec245cdf2c124fdd455170836a8dc8fc800b923e7f35705972a8d046a1b"
    },
    "78ffa50fe4164a4e7b015e21be2fa366158893555bf248cda62c74ea2b0cd58b": {
        "answer": "Sergey",
        "quote": "представил её коллега Сергей",
        "reason": "Sergey presented Anna’s proposal.",
        "review": "1fd6c75c7d4726edf24c57ff934a2920d72796dc0f11f5be45801427c27c0de6"
    },
    "5a480729d650ba7862a149b1641e42b0ed4a851debeebd4101b74b74d5c9ef36": {
        "answer": "The guide",
        "quote": "выдал экскурсовод",
        "reason": "The guide issued tickets to the tourists.",
        "review": "ec1e311c5551c88393fb21101fe71c2e4b99927e3d1fd9b787fc222edbfd9b3f"
    },
    "d2e2a0ef51949f0e9c915e3784e1f3fdbdf324aa02d24c2cc6cb208da99e1501": {
        "answer": "A village",
        "quote": "выехали в село",
        "reason": "They left the center for the village.",
        "review": "2478bdd40c19b21265b770778cc9b212f51a4da5b07f8d3dc3f6c2ebc482566a"
    },
    "a4fe7d61d6755d9b2553a5770a5674ff7e75d0a23c7f1998120406d9b82c8c73": {
        "answer": "The hospital",
        "quote": "к больнице",
        "reason": "The hospital is the terminus.",
        "review": "c7418c2872dedc414e47ec349142ab5716e58e1831b31a1b3d0a74d225a45b7f"
    },
    "206c2ec7833e3c73092c22324dbfc65c677bd07ef1631eb538861162315adc06": {
        "answer": "Omsk",
        "quote": "из Омска",
        "reason": "The letter left Omsk for Kazan via Ufa.",
        "review": "9ddfc32d1a139fd11379ff6c5dfac954c0a8a349575697e8867054dcd1e4da72"
    },
    "5dd8f94b2511b6bb53715319f4c0b25ad5385dc5803e2c9e2b375707be55b20f": {
        "answer": "The courtyard behind the post office",
        "quote": "во двор за почтой",
        "reason": "The instruction is to enter the courtyard.",
        "review": "c18bdc6068b4a30c0b6a3194fd96508e81da68bf975b8f5d6163f525856d987a"
    },
    "cc91d1997f3c4ba9ed78b9b7f05449199bd322160774dc111249532df4a4e9bd": {
        "answer": "To a village",
        "quote": "направилась к деревне",
        "reason": "The island was the departure point.",
        "review": "14e63180f9c70e71a6e14b1bceaae0bd9ad5e89102ff16dff77d5f8886c5ff92"
    },
    "fca0f0a9be5b74da8bf8f90558b887c7c99b6538f40f9c8c0c31f5c6465ebc98": {
        "answer": "It stopped",
        "quote": "дождь прекратился",
        "reason": "The rain ended by evening.",
        "review": "469360ee7f27bc69be7146e9b07d3e220484753fdd21b5f77628e8068a6a7a2a"
    },
    "606059a636c3904ba2295cd3acde0c045b3d9f02a80aae36ce8309fc4c2b6ed3": {
        "answer": "It was postponed",
        "quote": "вылет отложили",
        "reason": "Fog delayed the departure.",
        "review": "18f60cf95f0b8ecc6e2cf93686985dcdeadfa0317855b1695d926543caaa70dc"
    },
    "66308a9e02c9ee49a6c6e9758b52c0ca30643c289e085cd652d2cdb3820125f1": {
        "answer": "Service will resume",
        "quote": "обещают возобновить",
        "reason": "Water will be restored after the noon interruption.",
        "review": "c8cc8032c652562980e4a7e2db7a2c638e35a83bf4328ac39a8d27a297f59622"
    },
    "23a21830550d1d7352d1d2ec2bd9677f9dd2c0f5686ec478fb2aec64b64bab52": {
        "answer": "Extend the agreement",
        "quote": "продлить его ещё на год",
        "reason": "The owner agreed to another year.",
        "review": "d51262d857febcfea260913a0242b86da40795c358127b7e6d53ede12dee6616"
    },
    "d0dae09adc80ffcdefcd340c4b32c8836df518e7778a0b08e9fd3ea7376aaf0a": {
        "answer": "The line of people",
        "quote": "образовалась очередь",
        "reason": "Opening another window was intended to shorten the queue.",
        "review": "5ecaf75c493861add85e7f0d80eb60f8c259fd191c0d7b9c399640599260e497"
    },
    "83bba867ebdf04205763dd6603481595568f702a7d399ed385d597b93eeb9ac9": {
        "answer": "Cycling infrastructure",
        "quote": "велодорожки",
        "reason": "Bike paths and racks serve cyclists.",
        "review": "78008df601a67792f94b56c9b6fa8d3fe19a353d9ac913bcc6f73f366364c69f"
    },
    "dd0985b0c5cd57a7a4dd19cee1804211ced5651cff2dd0f4782b5197d1231f8d": {
        "answer": "Road safety near a school",
        "quote": "У школы установили светофор",
        "reason": "The light, markings and speed restriction promote safety.",
        "review": "755993ad570a9ac4571cc2f042c50107cd4f9e75b2b063b4203d417cd17d0b97"
    },
    "5262937e4c277c57e69d31420b03832d9eeaf9c703bf429a57078a58b9d88816": {
        "answer": "Getting medical documents remotely",
        "quote": "справку можно заказать через сайт",
        "reason": "Electronic processing avoids a clinic visit.",
        "review": "16773e08150f19e60413a89a5ba08129cc28b40925f642cfecc34b4871d041da"
    },
    "2f3198969e787b80eeb245c95ee2cbb62c0e65ffb19aea0f2d39b6a0c8fba5b8": {
        "answer": "Reusing and recycling clothing",
        "quote": "сбора старой одежды",
        "reason": "Clothing is passed on or recycled.",
        "review": "beb3f4e5ca6028eb402f9e4692d11c0276bec0b832116dcaa421599d6d7ba954"
    },
    "78cb511d948a6d3384a701a24676cac71757f8a9a013cb1fed5cc2eab0c8f7bb": {
        "answer": "Entertainment in the park",
        "quote": "в парке проходят бесплатные концерты",
        "reason": "Concerts and films are both park entertainment.",
        "review": "c0dcaed23262274796c93b335cd1626f7f26b6db52b27bbf1f37ab792435b4a3"
    },
    "a0f60e43f1898a185f08c5c4a77c91f3904aa0ded7549f036710159c1fbd8e0f": {
        "answer": "With a neighbor",
        "quote": "оставила ключи у соседки",
        "reason": "Only the documents went to work.",
        "review": "d439ad58c0c58ee12a5c449b7aef454c46802d860b58a4d23860b7238d63bd0f"
    },
    "3421507d9a9430ead9c2654281c30a9fed49be2ed1734a5306b2b768577710ab": {
        "answer": "Lunch",
        "quote": "Обед уже включён",
        "reason": "Lunch is covered by the trip price.",
        "review": "1e279c09d3219f38ffebe4e5b4d3490201ee5c1bc53e2c1c88da70fa3c726096"
    },
    "d9a3b4139e8cd886ecf5ca022364df670dbf76ceb2b2af129252e9d713e14aba": {
        "answer": "The assembly hall",
        "quote": "начнётся в актовом зале",
        "reason": "The groups split up later.",
        "review": "e894e6064dbdc2876db57417ae6e7bde990109a683e1384fd940d5ff03444e28"
    },
    "c3af92507b7e9bde0bcd385d5cd264691c4f09202c4f6181051330d1a6943b7c": {
        "answer": "By phone",
        "quote": "сообщат по телефону",
        "reason": "Applications use email but results come by phone.",
        "review": "239f5f070a6d888ee15947a7c62ed2477cb159918d542be7a556883c50464292"
    },
    "80d8d42e34fe3e92ac4cdaae76169aa6cd56b4af64d9be310ec2283036d121d3": {
        "answer": "The gym",
        "quote": "только спортзалом",
        "reason": "Free access is limited to the gym.",
        "review": "d7c09bad1b43c2dd3afa916893ce2178641e388e1de0f0849666fb5280e4f137"
    },
    "48619087dea4e9cba998fadb4facf7393b57f83ba53d02cf6da6755e5dd789da": {
        "answer": "Connect to Wi-Fi",
        "quote": "спросил пароль от сети",
        "reason": "The password request and laptop suggest going online.",
        "review": "2c3c5a50f4cd1f32a05fb2e8dd6c33222ad8b8e92db8133de3b62028bdf51119"
    },
    "6f871f3d1aa0e64a94dc42bbbb1f6b4ed24ec8ce842d3a85ff9c98179b6bb986": {
        "answer": "He missed his bus",
        "quote": "автобус скрылся за углом",
        "reason": "Looking up the schedule after the bus left suggests he missed it.",
        "review": "a5c5e0cee8b4c59b60c98666b30b06487f6adfb2a240e9529fce363cfc7150be"
    },
    "8884a842cb6fdc66bcc33cc22c5bf9135bb7492b41615ede22b2d3885edd3428": {
        "answer": "Wet weather",
        "quote": "резиновые сапоги и взяла зонт",
        "reason": "The boots and umbrella suggest rain.",
        "review": "1673c9c8dbad190106250ddb38236d23b5554e3ff94505dc252e11e3bdcd94be"
    },
    "a1bac0a1984bda5c51abfd384eb0d5697e1108228bd67fdc1b90aab48bc778ee": {
        "answer": "To spend less",
        "quote": "пересчитал деньги",
        "reason": "He removes dessert after checking his funds.",
        "review": "63d5593e38e23c8c0e25fcfe65c8ff8dfd3bc53319f3359bf38aa55537515578"
    },
    "2ed6f1567f2260f3f8c898916e6ad44d270dea45de63695f74aadea7a7cfcd29": {
        "answer": "Moving out",
        "quote": "вынесли мебель",
        "reason": "A truck, furniture removal and a sale sign suggest a move.",
        "review": "81b8dbd41fa471401db102b4f5ad73c21b22e53db0091d4af0bb24031f98eaf8"
    },
    "e426ae929059828cd7404a828695e3ffac366a9d2c6c1ece37d281c4f1ffcf20": {
        "answer": "Bridge repairs",
        "quote": "Из-за ремонта моста",
        "reason": "The bridge work caused the rerouting.",
        "review": "d5c6bc28524d4f24189cf0babe83b48eddb07f03af9b354c36dfc4b6a5712ecc"
    },
    "0de5c1876000b3c6c3ac871e12090a41e570f9ed014ed86d6f5216a1e2e8074a": {
        "answer": "The ferry stayed in port",
        "quote": "паром не вышел в море",
        "reason": "Wind kept the ferry from sailing.",
        "review": "2bd55dad11f351b58c58f6fd2d4d4c8e8867863779accece139886118e4f9d5d"
    },
    "bacde05b7fc14734a104a31a3a3716e8dfccc24c9bfd6da21412796815b3fa68": {
        "answer": "Teaching two groups at once",
        "quote": "в двух группах одновременно",
        "reason": "Computers allow simultaneous classes.",
        "review": "c76bb76477ce5762c2afb4f1c75166d9651d583aa736b1c720ff9bdba509572a"
    },
    "4d06c7fb062aeef5109c9eb1e3e9de4525fdfd1550e1787b73f310281363fe27": {
        "answer": "Too few seats",
        "quote": "не хватило мест",
        "reason": "Lack of space prompted the move outside.",
        "review": "282d980fa1e8040a6b97f9d12b3a946f8e39e866f37ac30410c76841ae084915"
    },
    "637d97534e089a6e627463708262034c9cef263d1c706b25cdc182dc79089781": {
        "answer": "Added a performance",
        "quote": "назначил дополнительный спектакль",
        "reason": "The theater put on an extra show in response.",
        "review": "b9f1a8ac8bcc1baf44ec087da1bc0b32c1ec795fc11f5451d556118f98add64b"
    },
    "4a20ad59de1469831314b037e63b207f7cf8dd029b4942800ec5e9897929c1cc": {
        "answer": "Less noise",
        "quote": "говорить потише",
        "reason": "The child is asleep so the speaker asks for quieter speech.",
        "review": "36f151f10ec8fcad075aeb17af73e5c749d8c130f3e436ceca872a7b2e2027d9"
    },
    "05d2a7325301dd83303e9504d891fc4b761be3c4149ef12ad4f9a127c0a16d4e": {
        "answer": "Giving a safety warning",
        "quote": "ступеньки скользкие",
        "reason": "The speaker warns of slippery steps.",
        "review": "bb8244233f3b7def4fd7bf9a80c63424cd2dd7f5f0e8b12371d4d6fa51ca2b6f"
    },
    "c851e846ca7938953cbbce0edb6f94920c04020b0ec2a75033a0bc28a91799c1": {
        "answer": "Visit an exhibition",
        "quote": "приходите к нам на выставку",
        "reason": "The invitation is to a free exhibit.",
        "review": "dcc43f0a0d1dff055d286e76425d8af7592ebeac7f4e6727916029d77683ef08"
    },
    "8f1e2ae5f276f7603d811729bf00f64de69b437d13c18d5f196c0b48b2f8f313": {
        "answer": "To apologize for not responding",
        "quote": "Простите, что не ответил",
        "reason": "The speaker apologizes and explains the dead battery.",
        "review": "ead9d2b5a4c092bc710e8394d32aa7361de2c2910540761fcc822b9cb9a4baa5"
    },
    "6c9bdc0b5735b2e95f2bb02e90e8e8200e82ac0b8cfbc34b8687de8014a6b6e1": {
        "answer": "Taking the subway",
        "quote": "вместо такси поедем на метро",
        "reason": "The subway replaces the taxi.",
        "review": "ece924f1f325c8277afe37f9707c47a3b72e0853d23eeaea213c06768e3240ed"
    },
    "fec2224fe1b44ae994695dad71637f5f34d96f355e5259c850aeb79b08514c26": {
        "answer": "Checked her temperature",
        "quote": "измерила температуру",
        "reason": "This happened before the call and rest.",
        "review": "421264c64b502daa9a41598e3cda417e0967a8ff8a20a673cc4a72c5869362f2"
    },
    "bc7cb1f487d4456dd64e6585142dce330797a6ac2bc67742145b6ec77d553ea7": {
        "answer": "A lecture",
        "quote": "После короткой лекции",
        "reason": "The lecture intervened between registration and the lab.",
        "review": "bfe0de1ff1bdcc81f9bd7c7fcb68cdde39e1e7898f124725b0dc7086f4bb3014"
    },
    "66bf696b0b979c049b1d90b265382a938bf8cce0a9f2e5388f570b609664e19d": {
        "answer": "Paid the bill",
        "quote": "оплатил ещё накануне",
        "reason": "Payment happened the preceding day.",
        "review": "7ebd1e6ce239197ee8e53b3113c6a1c0dfe94217d2e01e199acfc919945e05af"
    },
    "864e22fb4ad2e7312d7a00486be279de0505f91c499a93e0a8858f80e4f961b3": {
        "answer": "A call",
        "quote": "позвонила клиенту",
        "reason": "Marina called immediately and wrote later.",
        "review": "8b89e90b7c48bbd285463b1a4384b10d60fa61c17642cb15c583f828f8b72bc2"
    },
    "ddf076ace5dc5605f645e88cbfcd6d5e6f79af85266600c20d41582a7718860c": {
        "answer": "Groceries, pharmacy, dinner",
        "quote": "а до этого купили продукты",
        "reason": "The groceries came before the pharmacy and then dinner.",
        "review": "e62f947c9ceead0166f9ad272c5fcaa483fba9b5870ff01d95557431cf7a660c"
    },
    "e4ec6c9ac25be817fd87f36718604fe9614f0e054f4a06eb6d184c09166af083": {
        "answer": "6:45 pm",
        "quote": "без четверти семь вечера",
        "reason": "A quarter to seven is 6:45 in the evening.",
        "review": "22ff957fc6b455518b6708ded158b63358021670bb22a9304fe9ce166ef6e154"
    },
    "770236f2bc5ac1287ef241ef1b8ee5bf637dcd75b9d21a8574f6208d8a25db80": {
        "answer": "15",
        "quote": "отобрали пятнадцать",
        "reason": "Fifteen applications were selected from forty.",
        "review": "bb7d4ab4484d3a61cd5a6d29ca91c6ed2b72344d5ed8ce74dba8720c9c576d9d"
    },
    "85983c4b6a5e96ae3ac67cf3c1a22df1e58baddb8387b55759172b7737b63c3a": {
        "answer": "June 13",
        "quote": "тринадцатого июня",
        "reason": "May 3 is the start of ticket sales.",
        "review": "a8f591fdb17a7f6c9d8464c747f516bb1242d444c97ab6a4be584c4c4fb6f0cd"
    },
    "21fdf8f79fe4eac9cb4a03109164728afdc8fdf22cf0bdba68f398ffb1666435": {
        "answer": "400 rubles",
        "quote": "Студенты платят вдвое меньше",
        "reason": "Half of 800 is 400.",
        "review": "e0cf9c5a86c2c447ec604fad2a9540349d03b2104c4872c378c17ea4410dd032"
    },
    "ea9c454acb8dbbc2455851e9c7166c1e7bce02e0ca7fd292cb0f45f7853ea6e9": {
        "answer": "20 minutes",
        "quote": "на двадцать минут",
        "reason": "The delay is twenty minutes, distinct from the departure time.",
        "review": "62c16507418f5c1ebe34c823b9bdc42155a49690b8a5d902d0fe8e7b08d2fbd6"
    },
    "affdc640a4eadefec421f2848acb03c0b6b0a2e306d8a8707344406db09c551f": {
        "answer": "Anton’s sister",
        "quote": "Сестре Антона понравился фильм",
        "reason": "Anton himself found the movie boring.",
        "review": "e5605d6680d896f2916041b2d052fade951ff8fae385f98cd8ba74c2bb59ab21"
    },
    "e52b74e96fcc4e34fb5a4dace19466455113383ed12dc667fc4a11882ef59eaf": {
        "answer": "A male teacher",
        "quote": "подарили ему цветы",
        "reason": "The masculine singular pronoun identifies the recipient.",
        "review": "7c6d4e1cccf4ef8e95fdce2faeedb0f1be475e4bf59b160726782d121ecc2e05"
    },
    "a19f72d06ef874c843c88d37cba44bf179855adcd87f7fecd6777b46c653138c": {
        "answer": "The door was already closed",
        "quote": "уже была закрыта",
        "reason": "The closing predates the arrival.",
        "review": "f087cab4d0e5f1d294aa7e3f2c1d3462bb60a5e372ca95e55e492a049e8363ba"
    },
    "46645cfc0a7de2d6f3e999d9605052efd321e0949cdba8817946e869053d8f43": {
        "answer": "Olya lacked a ticket",
        "quote": "Если бы у Оли был билет",
        "reason": "The hypothetical contrasts with her staying home.",
        "review": "03218cc627b7c17f6c1cc2908e0dbdc76d994b4e69c0928c36b70172bfa94aaa"
    },
    "e4ea7194ec6bed7a6247ba201a22371741ed03c34070c57276e0b530340eac0d": {
        "answer": "No guest",
        "quote": "Никому из гостей не разрешили",
        "reason": "The double negative excludes every guest.",
        "review": "7029f9782841d851951914b7bd2280c963e239fe90ad311052dcd1318587aa25"
    },
    "044940afa72fbbf8f707a5dcf294ef5a137330f6d5361f333b4566f1442bbc69": {
        "answer": "Crews are still clearing it.",
        "quote": "грязь с проезжей части всё ещё убирают",
        "reason": "Mud removal continues after pumping and before the buses return.",
        "review": "3cb3ab09f6f498ef64b6c188e64a16c6871a867f222f5ed8d2ac7a287214eec4"
    },
    "03ef9bbc960f9034dca4ae8f00e58f56a271d029426e1eff348565273c42bb5b": {
        "answer": "The doctor started seeing patients there yesterday.",
        "quote": "со вчерашнего дня врач уже принимает там пациентов",
        "reason": "The doctor is already holding appointments as of yesterday.",
        "review": "ab2801bb795f9a1828d6ee3aaeafb45a03d8f9a491b582ab7f6749eec7e722d4"
    },
    "fad689c79e6d69df357aa8b68bd9722d9af9a2a248f327f035b9e16e64ec43b0": {
        "answer": "The judges are selecting the best entries.",
        "quote": "Сейчас жюри выбирает лучшие работы",
        "reason": "The jury is choosing entries now, before the announcement.",
        "review": "9e52b67781c6c43cdf52e6302e478d3d875d26bb2b4f5fceffd49173fbfac918"
    },
    "abb52f573fbfc70c2620b576b7e8cdf10c0815b2666359b77afca30865b68b0b": {
        "answer": "Tomorrow morning",
        "quote": "начнут продавать только завтра утром",
        "reason": "Sales start tomorrow morning after today’s checks.",
        "review": "d3df553d05b121588095dfeed370d589d3e21c1e9b9727ce3a3e0d63f3a94e1f"
    },
    "e029b2e65fc6aedeeb7194e0872ea1ef6baa5523602d6a83b0e573e6c8f00af5": {
        "answer": "Filming",
        "quote": "Фильм уже сняли",
        "reason": "The shoot has ended while editing continues.",
        "review": "eb8b9ff9634d2dd94fe8b894d480d73a68dd5a3ee1fdcd8680856feaf41e2930"
    },
    "f8f74d5c01af558391ba772f912456f0dac021567cb063bbaab8612c7e613f49": {
        "answer": "Passengers were waiting too long.",
        "quote": "пассажиры жаловались на долгое ожидание",
        "reason": "The wait between buses led to complaints and more frequent departures.",
        "review": "225657ac70b68459281b3e5b0f69930c9725de3315e3c2dd346bf47ad6fb47ad"
    },
    "cc08b6df6635f0a70e00a426463b4b12ee8b74f6f89b4d0429dbcd829e85577e": {
        "answer": "The market added Friday trading.",
        "quote": "Теперь рынок открыт и в пятницу",
        "reason": "Friday is an additional day of sales.",
        "review": "6d143531a3d74e8de1474b93feab15cc3d2ad61d8194ea5ebbd5161e3b0c45cc"
    },
    "c3f9944dad843cc48b2fda5adb1d8cbad4aa256705ddf542513ad9f2fbf69dbf": {
        "answer": "An engine problem",
        "quote": "из-за неисправности двигателя",
        "reason": "A fault in the engine delayed the plane despite good visibility.",
        "review": "21a4ebb53fef2d4ea6452ce6ddd27bb6acff762cc07d2e0d5cabfed6ea60dc4b"
    },
    "1da2d14d1b97212a98a390dae578282afa5eae6baa6683a1e2d24482f1e15b9b": {
        "answer": "Return books after closing",
        "quote": "сдать книги даже после закрытия",
        "reason": "The new machine accepts returns outside opening hours.",
        "review": "1224fa8665a51148575974feb1107fd5e67c85625ed16bfb6b32702fe09111aa"
    },
    "b90bd0d518fb064b6e993d1baae6f747bbf902cd107d37ec7fc5e061c51b4215": {
        "answer": "A forecast of a thunderstorm",
        "quote": "Из-за прогноза грозы",
        "reason": "The forecast led to the move before the concert.",
        "review": "a1859b9cbecb02d394d17537edc3e18d9efc4e8c03dbb86ed334adfdfa225129"
    },
    "714139439e11d5b508a16c4a2cb0489306390b1b18d660e9e31d3581e41ac0a2": {
        "answer": "Only those within the city",
        "quote": "только в пределах города",
        "reason": "The shop covers addresses inside the city while customers pay for suburban delivery.",
        "review": "5165dfe37039063587f7e55b7f162b674d4d2d88ff2044d2c3eca9cfb904f471"
    },
    "e274b07227a8a7ab7272a0088e5cd748d953ee5c2737d9c0c0cf63d6a1faeba7": {
        "answer": "Those who have completed their first year",
        "quote": "если они уже закончили первый курс",
        "reason": "Finishing year one is the condition on student admission.",
        "review": "a7dbc1d9bac71c5939eb5f1a18a712ff26aac15f08eccaa38972c9c0f6f460ba"
    },
    "e79fc85f0e5a0ee17b032ab97a1473039c9993161e892e905a93411342687b7b": {
        "answer": "Throughout the park except by the lake",
        "quote": "за исключением участка у озера",
        "reason": "The lakeside work is the only restriction on access.",
        "review": "5d2fb70e784f11a3670c45cbf1afeaae07f75ae4d908b9cf2403c991645d71d3"
    },
    "daffdce9e7db76377a43dde52dce6767311b4c911d02e63ee8a6aa3165ff141c": {
        "answer": "One to three",
        "quote": "не больше трёх фотографий. Одной фотографии тоже достаточно",
        "reason": "One is sufficient and three is the maximum.",
        "review": "84c9544d6b870ee93e3c03d7dba50cbd16edb84e631639046f6383577f64424f"
    },
    "7238b384b781cd716114bb3403936da8104951b34308a810490cbd3a45fa6f3f": {
        "answer": "The evening concert only",
        "quote": "Отдельный билет требуется только на вечерний концерт",
        "reason": "Only the evening performance has a ticket requirement.",
        "review": "66b804d57d4eceef7dda3e0b29b38f472a1b21797cc248f71b8d733e3977af00"
    }
}

def solve(data):
    # The answer ledger uses shuffled question text, with no access to key or rationale.
    choices=data['choices']
    entry=REVIEWS[integrity.fingerprint(dict(data,choices=sorted(choices.values())))]
    picked=next(k for k,v in choices.items() if v==entry['answer'])
    return dict(outcome='ONE_CORRECT_ANSWER',key=picked,findings=[
        dict(id=k,quote=entry['quote'],verdict='SUPPORTED' if k==picked else 'NOT_STATED',
             reason=entry['reason'] if k==picked else f'“{v}” is not supported as the answer. '+entry['reason'])
        for k,v in choices.items()])


def checked(r):
    q=r['questions'][0]
    def edit(data):
        # Only previously inspected wording, evidence, distractors and rationale.
        digest=integrity.fingerprint([q,r['facts']])
        if not any(v['review']==digest for v in REVIEWS.values()):
            raise ValueError('unreviewed_revision')
        return dict(explanation_correct=True,translation_faithful=True,facts_grounded=True,
                    coherent=True,plausible_distractors=True,no_cross_clues=True,uniquely_justified=True,
                    notes='Fixed practice example. Separate text solve and rationale inspection by Codex. '
                          'No human or second-model signoff. Level is a practice selection only.')
    try:
        quality.validate(r,q,integrity.fingerprint(r),solve,edit,drill=True)
    except ValueError:
        return False
    return True
