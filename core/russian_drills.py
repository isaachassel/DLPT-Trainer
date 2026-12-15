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


def create(target, level, provider=None):
    if target not in TARGETS or level not in LEVELS:
        raise ValueError('Invalid drill target')
    if provider is not None:
        draft = provider.generate_json(
            'Write an original short Russian reading drill in an everyday setting. Invent all facts. '
            'Provide one English comprehension question and four distinct English options, a zero-based '
            'correct_index and a clear English explanation without option letters. Return JSON.',
            f'Practice level {level}. Skill: {target}.', Exercise, max_tokens=1200)
    else:
        text,stem,choices,why = OFFLINE[target]
        draft = Exercise(passage=text,stem=stem,choices=choices,correct_index=0,explanation=why)
    if (len({s.strip().casefold() for s in draft.choices if s.strip()})!=4 or
            not re.search('[А-Яа-я]',draft.passage)):
        raise ValueError('Unusable drill')
    item = secrets.token_hex(16)
    return dict(id=item, provisional_ilr=level, body=draft.passage, questions=[
        dict(id=item+'-1', skill=target, stem=draft.stem, correct_option_id='ABCD'[draft.correct_index],
             options=[dict(id=k,text=v) for k,v in zip('ABCD',draft.choices)],rationale=draft.explanation)])
