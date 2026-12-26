"""Descriptive practice trends from completed, trusted first attempts."""
from collections import defaultdict
from statistics import mean


TRACKS = {
    'assessment-listening': 'Listening · Assessment',
    'assessment-reading': 'Reading · Assessment',
    'simulation-listening': 'Listening · Simulation',
    'simulation-reading': 'Reading · Simulation',
}
MAX_SESSIONS = 12
MIN_SOURCES = 3


def collect(samples, row):
    """Called oldest first, before filtering by level, session or question focus."""
    activity = row.activity
    track = f'{activity.mode}-{activity.skill}'
    if (activity.language != 'ru' or track not in TRACKS or activity.state.get('repeat')
            or activity.state.get('source') == 'ales' or any(s.get('assisted') for s in row.results)):
        return
    # A later excerpt or a different mode cannot replace the first encounter,
    # even when all answers on that first attempt were marked as guesses.
    family = (activity.skill, row.family or row.passage)
    samples.setdefault(family, (track, row))


def _point(session, values):
    return dict(id=session, date=max(t for t, _ in values), sources=len(values),
                score=mean(value for _, value in values))


def _window(points):
    sources = sum(p['sources'] for p in points)
    accuracy = sum(p['score'] * p['sources'] for p in points) / sources
    return dict(sources=sources, sessions=len(points), percent=round(accuracy * 100),
                start=points[0]['date'], end=points[-1]['date'])


def _series(name, sessions):
    points = sorted((_point(key, values) for key, values in sessions.items()),
                    key=lambda p: (p['date'], p['id']))[-MAX_SESSIONS:]
    # Use equal, non-overlapping groups of sessions. Keep the oldest point
    # visible when an odd number of sessions leaves one out of the comparison.
    size = max(1, len(points) // 2)
    recent = _window(points[-size:])
    previous = _window(points[-2*size:-size]) if len(points) > 1 else None
    change = None
    if previous and min(previous['sources'], recent['sources']) >= MIN_SOURCES:
        change = recent['percent'] - previous['percent']
    for i, point in enumerate(points):
        point['percent'] = round(100 * point['score'])
        point['x'] = round(100 * i / (len(points)-1), 3) if len(points)>1 else 50
        point['y'] = round(100 * (1 - point['score']), 3)
    return dict(name=name, points=points, recent=recent, previous=previous, change=change,
                total=sum(p['sources'] for p in points),
                path=' '.join(f"{p['x']},{p['y']}" for p in points))


def dashboard(samples, filters):
    available = {track for track, _ in samples.values()}
    track = filters.get('track')
    if track not in TRACKS:
        track = next((key for key in TRACKS if key in available), 'assessment-listening')
    rows = [row for key, row in samples.values() if key == track]
    levels = sorted({row.level for row in rows if row.level})
    level = filters.get('level') if filters.get('level') in levels else ''
    groups = defaultdict(lambda: defaultdict(list))
    focuses = set()
    for row in rows:
        scores = defaultdict(list)
        for answer in row.results:
            if answer.get('reason') == 'guess':
                continue
            # The selected distractor can change target on a wrong answer.
            # Compare like questions regardless of which option was selected.
            focus = answer.get('primary_focus') or answer['target']
            scores[''].append(answer['correct'])
            if focus:
                focuses.add(focus)
                scores[focus].append(answer['correct'])
        if level and level != row.level:
            continue
        for focus, values in scores.items():
            groups[focus][row.activity_id].append((row.completed, mean(values)))
    series = {name: _series(name, groups[name]) for name in sorted(groups)}
    focus = filters.get('focus') if filters.get('focus') in focuses else ''
    return dict(track=track, tracks=TRACKS, level=level, levels=levels, focuses=sorted(focuses),
                skills=[s for name,s in series.items() if name], chart=series.get(focus),
                focus=focus, limit=MAX_SESSIONS, minimum=MIN_SOURCES)
