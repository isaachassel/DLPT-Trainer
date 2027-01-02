"""Language-independent English-basis limits, separate from original media timing."""
import json
import re
from pathlib import Path

SPEC_PATH = Path(__file__).resolve().parents[1] / 'data/specs/passage_limits.json'


class ContentTimeBudgetError(LookupError):
    """No complete testlet fits the time remaining; not a bank-exhaustion claim."""


def english_words(text):
    return len(re.findall(r"[A-Za-z0-9]+(?:[’'–-][A-Za-z0-9]+)*", text or ''))


def authenticity(passage):
    if passage.authenticity != 'unknown':
        return passage.authenticity
    if passage.source_type == 'synthetic':
        return 'generated_' + passage.skill
    if passage.source_type == 'authentic/open-licensed':
        return 'authentic_audio' if passage.skill == 'listening' else 'authentic_reading'
    return 'unknown'


def measure(passage, config=None):
    config = config or json.loads(SPEC_PATH.read_text(encoding='utf-8'))
    limits = config['levels'].get(passage.target_ilr, {})
    translated = english_words(passage.english_translation) if passage.english_translation else None
    original = len(re.findall(r'[\u3400-\u9fff]', passage.passage_ru)) if passage.language == 'zh-CN' else len(passage.passage_ru.split())
    reading = passage.skill == 'reading'
    maximum = limits.get('reading_words' if reading else passage.listening_format + '_seconds')
    measured = translated if reading else passage.english_rendition_seconds
    status = ('legacy_specification' if not limits else 'unresolved_measurement' if maximum is None or measured is None
              else 'over_maximum' if measured > maximum else 'within_maximum')
    proxy = translated if reading else passage.audio_duration_seconds
    short = passage.target_ilr in {'2', '2+', '3'} and maximum is not None and proxy is not None and proxy < maximum * config['short_review_fraction']
    return dict(basis=config['basis'], original_count=original,
                original_count_unit='Han characters' if passage.language == 'zh-CN' else 'space-delimited words',
                english_words=translated, original_audio_seconds=passage.audio_duration_seconds,
                english_rendition_seconds=passage.english_rendition_seconds,
                listening_format=passage.listening_format, maximum=maximum,
                status=status, short_context_review=short,
                source_duration_advisory=('above_numeric_maximum' if proxy > maximum else 'within_numeric_maximum')
                if not reading and maximum is not None and proxy is not None else None)


def estimated_testlet_seconds(passage, question_count, plays=1):
    """Conservative scheduling estimate, NOT a proficiency or compliance measurement."""
    if passage.skill == 'listening':
        return (passage.audio_duration_seconds or 90) * plays + question_count * 35 + 10
    units = len(re.findall(r'[\u3400-\u9fff]', passage.passage_ru)) if passage.language == 'zh-CN' else len(passage.passage_ru.split())
    return units / (180 if passage.language == 'zh-CN' else 100) * 60 + question_count * 35 + 10


def measurement_html(passage):
    from html import escape
    m=measure(passage)
    if passage.skill=='reading':
        measured=f"{m['english_words']} English words" if m['english_words'] is not None else 'English translation unavailable'
        maximum=f"{m['maximum']} English words" if m['maximum'] is not None else 'Existing lower-level specification'
    else:
        measured=f"{m['original_audio_seconds']:.1f} seconds of original audio" if m['original_audio_seconds'] is not None else 'Original recording duration unknown'
        maximum=f"{m['maximum']} seconds in an English rendition" if m['maximum'] is not None else 'Confirm listening format / lower-level specification'
    labels={'unresolved_measurement':'Measurement review needed','within_maximum':'Within the English-based maximum',
            'over_maximum':'Above the English-based maximum','legacy_specification':'Outside this table; retain existing guidance'}
    body=f'<h3>Length review</h3><p>{escape(measured)} · {m["original_count"]} original-language {escape(m["original_count_unit"])}.</p><p>Maximum: {escape(maximum)}. {escape(labels[m["status"]])}.</p>'
    if passage.skill=='listening':
        body+='<p>Format: '+escape(passage.listening_format)+'. English rendition: '+(f'{passage.english_rendition_seconds:.1f} seconds' if passage.english_rendition_seconds else 'not measured')+'.</p>'
    if m['short_context_review']:
        body+='<p><strong>Review context depth:</strong> This higher-level passage is relatively short. This is a local review prompt, not a minimum-length failure.</p>'
    return body
