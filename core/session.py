from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass

from .adaptive import (
    clamp_ilr,
    diagnostic_probe_band,
    ilr_range,
    initialize_ability,
    should_stop_diagnostic,
    update_ability,
    update_routing_band,
)
from .constants import ILR_THETA, SIMULATION_MIN_QUESTIONS
from .item_bank import ItemBank, shuffled_bundle
from .models import PassageItem, QuestionItem, ResponseRecord, SessionState, UserHistory
from . import assessment
from .remediation import performance_dimensions
from .private_presets import training_only, retired_form


class SessionFlowError(RuntimeError):
    pass


@dataclass
class PassageBundle:
    passage: PassageItem
    questions: list[QuestionItem]


def create_session(
    mode: str,
    selected_skills: list[str],
    start_level: str,
    target_level: str,
    topics: list[str],
    competencies: list[str],
    max_questions_per_skill: int,
    minimum_questions_per_skill: int,
    timer_mode: str,
    time_limit_seconds_per_skill: int | None,
    profile_id: str | None,
    feedback_mode: str,
    hints_enabled: bool,
    transcript_review_enabled: bool,
    replay_allowed: bool,
    slow_audio_allowed: bool,
    voice_label: str,
    speech_rate_label: str,
    content_source: str = "bank_only",
    simulation_full: bool = False,
    shortened_simulation: bool = False,
    adaptive_start_policy: str = "medium",
    minimum_ilr: str = "0",
    maximum_ilr: str = "3",
    language: str = "ru",
    assessment_min_passages: int = 6,
    assessment_max_passages: int = 18,
    assessment_target_sd: float = 0.55,
) -> SessionState:
    now = time.time()
    broad = mode != "training"
    if mode == "training" or (mode == "diagnostic" and adaptive_start_policy == "selected"):
        prior_level = clamp_ilr(start_level, minimum_ilr, maximum_ilr)
        routing_level = prior_level
    else:
        prior_level = "1+"
        # A selected simulation start changes delivery only. It must not confer
        # a higher ability estimate or narrower uncertainty before any answers.
        routing_level = clamp_ilr(
            start_level if mode == "simulation" and adaptive_start_policy == "selected" else "2",
            minimum_ilr, maximum_ilr,
        )
    reading = initialize_ability("reading", prior_level, broad=broad, routing_level=routing_level)
    listening = initialize_ability("listening", prior_level, broad=broad, routing_level=routing_level)
    if mode != "training":
        content_source, feedback_mode = "bank_only", "end_only"
    if mode == "assessment":
        reading, listening = assessment.initialize("reading"), assessment.initialize("listening")
        # Assessment uses complete bank passages and a neutral prior, independent
        # of training preferences or any historical ability estimates.
        content_source, feedback_mode, timer_mode = "bank_only", "end_only", "off"
        time_limit_seconds_per_skill = None
        hints_enabled = replay_allowed = slow_audio_allowed = False
    state = SessionState(
        profile_id=profile_id.strip() if profile_id and profile_id.strip() else None,
        language=language,
        mode=mode,
        selected_skills=selected_skills,
        start_level=start_level,
        target_level=target_level,
        adaptive_start_policy=adaptive_start_policy,
        minimum_ilr=minimum_ilr,
        maximum_ilr=maximum_ilr,
        topics=topics,
        competencies=competencies,
        max_questions_per_skill=max_questions_per_skill,
        minimum_questions_per_skill=minimum_questions_per_skill,
        assessment_min_passages=assessment_min_passages,
        assessment_max_passages=assessment_max_passages,
        assessment_target_sd=assessment_target_sd,
        simulation_full=simulation_full,
        shortened_simulation=shortened_simulation,
        timer_mode=timer_mode,
        time_limit_seconds_per_skill=time_limit_seconds_per_skill,
        session_started_at_epoch=now,
        skill_started_at_epoch=now,
        skill_deadline_epoch=(now + time_limit_seconds_per_skill) if time_limit_seconds_per_skill else None,
        reading_ability=reading,
        listening_ability=listening,
        feedback_mode=feedback_mode,
        hints_enabled=hints_enabled,
        transcript_review_enabled=transcript_review_enabled,
        replay_allowed=replay_allowed,
        slow_audio_allowed=slow_audio_allowed,
        voice_label=voice_label,
        speech_rate_label=speech_rate_label,
        content_source=content_source,
    )
    return state


def remaining_seconds(state: SessionState, now: float | None = None) -> int | None:
    if state.skill_deadline_epoch is None:
        return None
    current = time.time() if now is None else now
    return max(0, int(state.skill_deadline_epoch - current))


def ensure_not_expired(state: SessionState, now: float | None = None) -> None:
    remaining = remaining_seconds(state, now)
    if remaining is not None and remaining <= 0:
        raise SessionFlowError("Time expired for this skill section. Completed passages remain saved.")


def select_next_bundle(state: SessionState, bank: ItemBank, history: UserHistory | None = None) -> PassageBundle:
    ensure_not_expired(state)
    skill = state.active_skill
    families = set(state.seen_family_ids) | (set(history.seen_family_ids) if history else set())
    # Persist family exclusions so a legacy retry without history cannot re-use
    # an authentic excerpt or another version of it as fresh diagnostic evidence.
    state.seen_family_ids = sorted(families)
    if state.mode == "assessment":
        if state.status != "active" or assessment.stop_reason(state, skill):
            raise SessionFlowError("This assessment section has ended")
        passage, questions = assessment.select(state, bank, history)
        return activate_bundle(state, passage, shuffled_bundle(questions, seed=f"{state.session_id}:{passage.id}"))
    estimate = state.ability_for(skill)
    history_seen_passages = set(history.seen_passage_ids) if history else set()
    history_seen_passages.update(p.id for p in bank.passages.values() if p.family_id and p.family_id in families)
    history_seen_questions = set(history.seen_question_ids) if history else set()
    first_passage = state.completed_count(skill) == 0
    if state.mode == "diagnostic" and state.adaptive_start_policy == "selected":
        first_passage = False
    selection_band = estimate.routing_ilr
    if state.public_test and selection_band == "2+":
        # A six-passage test can end before conservative routing reaches
        # the ceiling. Probe 3 after two consecutive perfect 2+ passages.
        # This only changes selection, never the scored evidence.
        recent = state.responses_for(skill)[-4:]
        if (len(recent) == 4 and len({r.passage_id for r in recent}) == 2
                and all(r.is_correct and r.target_ilr == "2+" for r in recent)):
            selection_band = "3"
    if state.mode == "diagnostic" and state.completed_count(skill) >= 4:
        selection_band = diagnostic_probe_band(estimate, state.minimum_ilr, state.maximum_ilr)
    allowed_bands = set(ilr_range(state.minimum_ilr, state.maximum_ilr))
    if first_passage and state.mode == "simulation" and state.adaptive_start_policy == "selected":
        # Honor an explicit starting choice; do not silently substitute a
        # different level when the selected starting band is unavailable.
        allowed_bands = {selection_band}
    selection = bank.select(
        language=state.language,
        skill=skill,
        estimate=estimate,
        mode=state.mode,
        target_level=state.target_level,
        seen_passages=set(state.completed_passage_ids) | history_seen_passages,
        seen_questions=set(state.completed_question_ids) | history_seen_questions,
        topic_exposure=state.topic_exposure,
        genre_exposure=state.genre_exposure,
        question_type_exposure=state.question_type_exposure,
        item_exposure=state.item_exposure,
        allowed_topics=set(state.topics) if state.topics else None,
        preferred_competencies=set(state.competencies) if state.competencies else None,
        first_passage=first_passage,
        allowed_ilr_bands=allowed_bands,
        routing_band=selection_band,
        selection_seed=f"{state.session_id}:{skill}:{state.completed_count(skill)}",
        remaining_budget_seconds=remaining_seconds(state),
        listening_plays=2 if state.demo_mode else 1,
    )
    passage = bank.get_passage(selection.passage_id)
    questions = shuffled_bundle(bank.get_questions(passage.id), seed=f"{state.session_id}:{passage.id}")
    return activate_bundle(state, passage, questions)


def activate_bundle(state: SessionState, passage: PassageItem, questions: list[QuestionItem]) -> PassageBundle:
    """Make a validated passage bundle current without coupling selection to its source."""
    if training_only(passage) and state.mode != 'training':
        raise SessionFlowError('This recording is available only in Russian training.')
    skill = state.active_skill
    if passage.skill != skill:
        raise SessionFlowError(f"Cannot activate a {passage.skill} passage in the {skill} section.")
    if passage.language != state.language:
        raise SessionFlowError(
            f"Cannot activate a {passage.language} passage in a {state.language} session."
        )
    remaining_target = state.max_questions_per_skill - state.completed_count(skill)
    if state.mode != "assessment" and not passage.family_id and remaining_target > 0 and len(questions) > remaining_target:
        questions = questions[:remaining_target]
    if not questions:
        raise SessionFlowError("No questions remain in the selected bundle.")
    state.current_passage_id = passage.id
    state.current_question_ids = [q.id for q in questions]
    state.current_answers = {}
    state.current_answer_changes = {q.id: 0 for q in questions}
    state.current_answer_timestamps = {}
    state.current_listening_plays = 0
    state.current_listening_completed = 0
    state.current_started_at_epoch = time.time()
    if passage.family_id:
        state.seen_family_ids = sorted(set(state.seen_family_ids) | {passage.family_id})
    # Restricted sources can identify the answer-bearing widget. Only store
    # their review material after grading the complete passage.
    if passage.source_type != 'authentic/permission-granted':
        _snapshot_review(state, passage, questions)
    return PassageBundle(passage=passage, questions=questions)


def _snapshot_review(state, passage, questions):
    from .source_credits import source_snapshot
    credit = source_snapshot(passage)
    if credit:
        state.source_credits[passage.id] = credit
    # Server-side checkpoint only. Never render while the assessment is active.
    state.review_snapshots[passage.id] = {
        'passage': passage.model_dump(mode='json'),
        'questions': [q.model_dump(mode='json') for q in questions],
    }


def record_answer_change(
    state: SessionState,
    question_id: str,
    new_key: str,
    now: float | None = None,
) -> None:
    old = state.current_answers.get(question_id)
    if old and old != new_key:
        state.current_answer_changes[question_id] = state.current_answer_changes.get(question_id, 0) + 1
    state.current_answers[question_id] = new_key
    state.current_answer_timestamps[question_id] = time.time() if now is None else now


def mark_listening_play(state: SessionState) -> None:
    if state.active_skill != "listening":
        return
    limit = 2 if state.demo_mode else 1
    if state.mode in {"diagnostic", "simulation", "assessment"} and state.current_listening_plays >= limit:
        raise SessionFlowError("Replay is disabled in strict listening conditions.")
    state.current_listening_plays += 1


def submit_current_bundle(
    state: SessionState,
    passage: PassageItem,
    questions: list[QuestionItem],
    answers: dict[str, str],
    request_nonce: str,
    now: float | None = None,
    enforce_deadline: bool = True,
) -> list[ResponseRecord]:
    if (training_only(passage) or retired_form(state)) and state.mode != 'training':
        raise SessionFlowError('This form has been retired. Begin a fresh assessment.')
    if enforce_deadline:
        ensure_not_expired(state, now)
    if request_nonce in state.handled_nonces:
        return []
    if state.demo_mode and passage.skill == "listening" and state.current_listening_completed < 2:
        raise SessionFlowError("Listen to both complete plays before submitting your answers.")
    if state.mode == "assessment":
        if state.status != "active":
            raise SessionFlowError("This assessment has ended")
        if passage.id in state.completed_passage_ids:
            raise SessionFlowError("This passage was already submitted")
        if [q.id for q in questions] != state.current_question_ids:
            raise SessionFlowError("Submit the complete active passage")
        if passage.skill == "listening" and state.current_listening_plays < 1:
            raise SessionFlowError("Play the listening passage once before submitting")
    if passage.id != state.current_passage_id:
        raise SessionFlowError("The submitted passage does not match the active session passage.")
    if passage.source_type == 'authentic/permission-granted' and (
        [q.id for q in questions] != passage.question_ids or passage.question_ids != state.current_question_ids
    ):
        raise SessionFlowError("Submit the complete active passage")
    missing = [q.id for q in questions if not answers.get(q.id)]
    if missing:
        raise SessionFlowError("Answer every question on the current passage before advancing.")
    if any(answers[q.id] not in q.choices for q in questions):
        raise SessionFlowError("Select a valid answer for every question")
    submitted_at = time.time() if now is None else now
    started_at = state.current_started_at_epoch if state.current_started_at_epoch is not None else submitted_at
    records: list[ResponseRecord] = []
    for question in questions:
        selected = answers[question.id]
        record = ResponseRecord(
            session_id=state.session_id,
            passage_id=passage.id,
            question_id=question.id,
            skill=passage.skill,
            mode=state.mode,
            language=passage.language,
            target_ilr=question.target_ilr,
            item_difficulty=ILR_THETA[question.target_ilr] if state.mode == "assessment" else question.operational_difficulty,
            item_discrimination=1.0 if state.mode == "assessment" else question.discrimination,
            question_type=question.question_type,
            topic=passage.topic,
            genre=passage.genre,
            stem_en=question.stem_en,
            choices_snapshot=question.choices,
            rationale_en=question.rationale_en,
            evidence_ru=question.evidence_ru,
            selected_key=selected,
            correct_key=question.correct_key,
            option_id_map=question.answer_position_metadata.get("shuffle_map", {k: k for k in question.choices}),
            option_rationales=question.option_rationales,
            supporting_evidence=question.supporting_evidence,
            performance_dimensions=performance_dimensions(passage, question),
            is_correct=selected == question.correct_key,
            # This is the observed latency from passage display to the learner's
            # final selection for this question. It is not an artificial equal
            # division of total passage time.
            response_time_seconds=max(
                0.0,
                min(state.current_answer_timestamps.get(question.id, submitted_at), submitted_at) - started_at,
            ),
            listening_play_count=state.current_listening_plays,
            answer_change_count=state.current_answer_changes.get(question.id, 0),
            provisional_item=state.mode == "assessment" or question.calibrated_difficulty is None,
        )
        records.append(record)
    state.responses.extend(records)
    if passage.source_type == 'authentic/permission-granted':
        _snapshot_review(state, passage, questions)
    state.completed_passage_ids.append(passage.id)
    state.completed_question_ids.extend(q.id for q in questions)
    state.topic_exposure[passage.topic] = state.topic_exposure.get(passage.topic, 0) + 1
    state.genre_exposure[passage.genre] = state.genre_exposure.get(passage.genre, 0) + 1
    state.item_exposure[passage.id] = state.item_exposure.get(passage.id, 0) + 1
    for question in questions:
        state.question_type_exposure[question.question_type] = state.question_type_exposure.get(question.question_type, 0) + 1
    if state.mode == "assessment":
        updated = assessment.update(state.ability_for(passage.skill), records)
        if passage.skill == "reading":
            state.reading_ability = updated
        else:
            state.listening_ability = updated
    elif passage.skill == "reading":
        updated = update_ability(state.reading_ability, records)
        state.reading_ability = update_routing_band(updated, records, state.minimum_ilr, state.maximum_ilr)
    else:
        updated = update_ability(state.listening_ability, records)
        state.listening_ability = update_routing_band(updated, records, state.minimum_ilr, state.maximum_ilr)
    state.handled_nonces.append(request_nonce)
    state.handled_nonces = state.handled_nonces[-100:]
    state.current_passage_id = None
    state.current_question_ids = []
    state.current_answers = {}
    state.current_answer_changes = {}
    state.current_answer_timestamps = {}
    return records


def skill_is_complete(state: SessionState, skill: str | None = None) -> bool:
    skill = skill or state.active_skill
    count = state.completed_count(skill)
    estimate = state.ability_for(skill)
    if state.mode == "assessment":
        return assessment.stop_reason(state, skill) is not None
    if state.mode == "diagnostic":
        return should_stop_diagnostic(
            estimate,
            state.minimum_questions_per_skill,
            state.max_questions_per_skill,
            state.minimum_ilr,
            state.maximum_ilr,
        )
    if state.mode == "simulation":
        required = state.max_questions_per_skill
        if state.simulation_full:
            required = max(SIMULATION_MIN_QUESTIONS, required)
        return count >= required
    return count >= state.max_questions_per_skill


def advance_skill_or_finish(state: SessionState, now: float | None = None, force: bool = False) -> bool:
    if not force and not skill_is_complete(state):
        return False
    if state.mode == "assessment":
        reason = assessment.stop_reason(state, state.active_skill)
        if reason:
            state.assessment_end_reasons.setdefault(state.active_skill, reason)
    if state.active_skill_index + 1 < len(state.selected_skills):
        state.active_skill_index += 1
        current = time.time() if now is None else now
        state.skill_started_at_epoch = current
        state.skill_deadline_epoch = current + state.time_limit_seconds_per_skill if state.time_limit_seconds_per_skill else None
        state.current_passage_id = None
        state.current_question_ids = []
        state.current_answers = {}
        state.current_answer_changes = {}
        state.current_answer_timestamps = {}
        state.current_listening_plays = 0
        return False
    state.status = "completed"
    return True


def update_history(history: UserHistory, state: SessionState) -> UserHistory:
    if history.language != state.language:
        raise SessionFlowError("Profile history language does not match the active session language.")
    history.seen_passage_ids = sorted(set(history.seen_passage_ids) | set(state.completed_passage_ids))
    history.seen_family_ids = sorted(set(history.seen_family_ids) | set(state.seen_family_ids))
    history.seen_question_ids = sorted(set(history.seen_question_ids) | set(state.completed_question_ids))
    known = {(r.session_id,r.question_id) for r in history.response_records}
    history.response_records.extend(r for r in state.responses if (r.session_id,r.question_id) not in known)
    from .remediation import review_schedule
    history.practice_review_schedule = review_schedule(history.response_records)
    if state.reading_ability.items_answered:
        history.reading_estimates.append(state.reading_ability.model_dump(mode="json"))
    if state.listening_ability.items_answered:
        history.listening_estimates.append(state.listening_ability.model_dump(mode="json"))
    return history
