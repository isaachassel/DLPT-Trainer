"""Only allowlisted coarse targets enter a generation request. No bank or retrieval input."""
import re
import secrets
from pydantic import BaseModel, Field

from .russian_study import LEVELS, TARGETS

# Small original offline fallback. Correct answer first, presentation randomized.
OFFLINE = {
    'Vocabulary': ('К вечеру дождь прекратился, и дети снова вышли во двор.',
                   'What happened to the rain?', ['It stopped', 'It intensified', 'It turned to snow', 'It began'],
                   'Прекратился means that the rain stopped.'),
    'Main idea': ('Город откроет две новые велодорожки. У школ появятся стойки для велосипедов.',
                  'What is the city trying to improve?', ['Cycling infrastructure', 'School meals', 'Bus service', 'Driver education'],
                  'The new bike lanes and racks both support cycling.'),
    'Supporting details': ('Ольга оставила ключи у соседки, а документы взяла на работу.',
                           'Where are the keys?', ['With a neighbor', 'At work', 'In a car', 'At the station'],
                           'У соседки identifies the neighbor who has the keys.'),
    'Inference': ('Войдя в кафе, Олег сразу спросил пароль от сети и достал ноутбук.',
                  'What will Oleg probably do?', ['Connect to Wi-Fi', 'Return a purchase', 'Pay in cash', 'Reserve a table'],
                  'The request for a password and the laptop together suggest getting online.'),
    'Cause and effect': ('Из-за ремонта моста автобус идёт через центр, поэтому путь занимает дольше.',
                         'Why has the bus changed its route?', ['Bridge repairs', 'A festival', 'A new stop', 'Rain'],
                         'Из-за introduces the reason for the detour.'),
    'Intent': ('Не могли бы вы говорить потише? В соседней комнате спит ребёнок.',
               'What does the speaker want?', ['Less noise', 'A room change', 'A translation', 'A wake-up call'],
               'The polite request uses потише, meaning more quietly.'),
    'Chronology': ('Прежде чем позвонить врачу, Ира измерила температуру. Потом она легла отдыхать.',
                   'What did Ira do first?', ['Checked her temperature', 'Called the doctor', 'Lay down', 'Took medicine'],
                   'Прежде чем puts the temperature check before the call.'),
    'Numbers and dates': ('Поезд отправляется в без четверти семь вечера. Посадка начнётся в половине седьмого.',
                          'When does the train depart?', ['6:45 pm', '6:30 pm', '7:15 pm', '7:30 pm'],
                          'Без четверти семь means a quarter to seven.'),
    'Grammar': ('Сестре Антона понравился фильм, а самому Антону он показался скучным.',
                'Who liked the movie?', ['Anton’s sister', 'Anton', 'Both of them', 'Neither of them'],
                'The dative сестре indicates who experienced enjoyment. Антона specifies whose sister.')
}


class Exercise(BaseModel):
    passage: str = Field(min_length=10,max_length=1800)
    stem: str = Field(min_length=5,max_length=350)
    choices: list[str] = Field(min_length=4,max_length=4)
    correct_index: int = Field(ge=0,le=3)
    explanation: str = Field(min_length=5,max_length=700)


STATUS = 'Planned, ongoing or completed'
ADDITIONAL = {
    STATUS: ('Ремонт моста уже начался. Рабочие меняют ограждения. Движение откроют в пятницу.',
             'What is the status of the bridge repairs?',
             ['Work is underway.', 'Work is scheduled to begin Friday.', 'Work is complete.', 'Work has been canceled.'],
             'Меняют describes work in progress. Откроют refers to future traffic access.'),
    'Scope and qualifiers': ('Скидку получат только те пассажиры, которые купят билеты заранее.',
             'Who qualifies for the discount?',
             ['Advance buyers', 'All passengers', 'Only group travelers', 'People who pay on board'],
             'Только те ... которые restricts the offer to those who buy in advance.'),
    'Who or what': ('Жители попросили мэра открыть парк. Проект подготовят студенты, а работы оплатит город.',
             'Who will prepare the design?', ['Students','The mayor','Residents','City contractors'],
             'Студенты is the subject of подготовят. The city pays for the work.'),
    'Direction': ('Из областного центра врачи выехали в село. После осмотра они вернутся домой.',
             'Where are the doctors headed for the examination?',
             ['A village','A regional center','Their homes','A neighboring country'],
             'Из marks the departure point. В село indicates the destination.')
}


STATUS_EXAMPLES = (
    ADDITIONAL[STATUS],
    ('Вчера город утвердил проект новой библиотеки. Строительство начнут весной. Сейчас на участке проводят измерения.',
     'What is the status of the library construction?',
     ['It is planned for spring.', 'It started yesterday.', 'It has just finished.', 'It was canceled.'],
     'Начнут places construction in the future. Approval and measurements are separate actions.'),
    ('Спасатели закончили поиски ещё ночью. Сейчас они возвращаются на базу. Подробности сообщат утром.',
     'What is the status of the search?',
     ['It has ended.', 'It is still in progress.', 'It will start in the morning.', 'It was never started.'],
     'Закончили поиски confirms the search ended. The return trip is underway and the report is still to come.'),
    ('На завод привезли новое оборудование. Инженеры пока его устанавливают. Первую партию деталей выпустят в июне.',
     'What is happening with the new equipment?',
     ['It is being installed.', 'It has yet to arrive.', 'It is already making parts.', 'Its installation was canceled.'],
     'Устанавливают describes ongoing installation. Only delivery is complete.')
)


def examples_for(target, *, expanded=True):
    from .drill_examples import EXTRA
    base = STATUS_EXAMPLES if target==STATUS else ((ADDITIONAL if target in ADDITIONAL else OFFLINE)[target],)
    return base + EXTRA[target] if expanded else base


def create(target, level, provider=None, *, listening=False, example=0, block_index=None):
    if target not in (*TARGETS, *ADDITIONAL) or level not in LEVELS:
        raise ValueError('Invalid drill target')
    if provider is not None:
        kind = 'spoken monologue' if listening else 'reading passage'
        instruction = (
            ' Contrast completed, currently ongoing and planned actions using Russian aspect and tense. '
            'Make the question hinge on the status of one specific action. Keep actors and dates constant '
            'across distractors. Explain the verb forms that establish its status.' if target == STATUS else '')
        if block_index is not None:
            contexts = ('public services', 'travel', 'work', 'local trade', 'culture and leisure')
            instruction += (f' Set the passage in the context of {contexts[block_index]}. '
                            'Make the answer depend on the requested skill. Use plausible alternatives '
                            'that differ in that detail. Keep the passage under 450 characters.')
        draft = provider.generate_json(
            f'Write an original Russian {kind} of 2 to 5 sentences under 700 characters. Invent all facts. '
            'Provide one English comprehension question and four distinct English options, a zero-based '
            'correct_index and a clear English explanation without option letters. Return JSON.' + instruction,
            f'Practice level {level}. Skill: {target}.', Exercise, max_tokens=1200)
    else:
        examples = examples_for(target, expanded=block_index is not None)
        if block_index is not None:
            example = block_index
        text,stem,choices,why = examples[example % len(examples)]
        draft = Exercise(passage=text,stem=stem,choices=choices,correct_index=0,explanation=why)
    if (len({s.strip().casefold() for s in draft.choices if s.strip()})!=4 or
            not re.search('[А-Яа-я]',draft.passage) or (listening and len(draft.passage)>800)):
        raise ValueError('Unusable drill')
    item = secrets.token_hex(16)
    return dict(id=item, provisional_ilr=level, body=draft.passage, questions=[
        dict(id=item+'-1', skill=target, stem=draft.stem, correct_option_id='ABCD'[draft.correct_index],
             options=[dict(id=k,text=v) for k,v in zip('ABCD',draft.choices)],rationale=draft.explanation)])
