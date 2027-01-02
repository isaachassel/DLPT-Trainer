"""Read-only by default. No external calls or learner content in the aggregate."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from django.conf import settings
from django.db.models import F
from django.core.management.base import BaseCommand, CommandError
from core.teacher_preview import load_catalog
from portal import ales, curated, drills, integrity as I, practice, quality as Q
from portal.models import Exposure, Learner, PassageLog, SavedDrill, SourceVersion, Validation


def biased(keys):
    return sum(keys.values())>=8 and max(keys.values())/sum(keys.values())>.50


def records():
    if practice.private_available():
        with I.cat.connect(news_only=True) as db:
            for row in db.execute('SELECT * FROM items'):
                try:
                    r=I.sls_record(row) if row['package']==I.SLS else I.study.read(row)
                    if row['media']:
                        I.cat.media_bytes(db,I.cat.ROOT,row['media'])
                except (ValueError,KeyError,TypeError,OSError):
                    r=dict(id=row['id'],questions=[],broken=True)
                yield row['package'],r
            for row in db.execute('SELECT raw FROM news_clips'):
                yield 'retired_sprint',json.loads(row[0])
    for p in practice.bank().passages.values():
        if p.language=='ru':
            yield 'previous_presets',dict(id=p.id,body=p.passage_ru,questions=[
                dict(id=q.id,stem=q.stem_en,options=[dict(id=k,text=t) for k,t in q.choices.items()],
                     correct_option_id=q.correct_key,rationale=q.rationale_en,evidence_ru=q.evidence_ru)
                for q in practice.bank().get_questions(p.id)])
    for v in load_catalog().values():
        if v.passage.language=='ru':
            yield 'teacher_preview',dict(v.authoring_record,body=v.passage.passage_ru)
    if ales.DIRECTORY.exists() and settings.PRIVATE_TRAINING:
        for pid in ales.index():
            yield 'ales',ales.record(pid,'listening')[0]
    for target in drills.TARGETS:
        for i in range(len(drills.russian_drills.examples_for(target))):
            yield 'curated',drills.prepared(target,'2','reading',i,i)
    for v in SourceVersion.objects.filter(role__in=['assessment','drill']):
        yield v.collection,v.record
    for s in SavedDrill.objects.all():
        yield 'saved',s.exercise
    for state in I.PassageLog.objects.filter(activity__mode='drill').values_list('activity__state',flat=True).distinct():
        for r in ([state['exercise']] if 'exercise' in state else state.get('exercises',{}).values()):
            yield 'attempted_drill',r


def audit(user):
    seen=set()
    counts=defaultdict(Counter)
    positions=defaultdict(Counter)
    flags=[]
    issues=Counter()
    passed=set(Validation.objects.filter(status='passed',detail__policy=Q.STANDARD).values_list('version','question'))
    decisions=I.rulings()
    for group,r in records():
        version=I.drill_hash(r)
        if version in seen:
            continue
        seen.add(version)
        c=counts[group]
        c['passages']+=1
        if not r.get('questions'):
            c['broken_passages']+=1
        for q in r.get('questions',[]):
            c['questions']+=1
            texts=[o['text'].strip().casefold() for o in q['options']]
            ids=[o['id'] for o in q['options']]
            key=q['correct_option_id']
            positions[group][key]+=1
            problems=[]
            if (len(ids)!=4 or set(ids)!=set('ABCD') or key not in ids or '' in texts or
                    len(set(texts))!=4 or not q['stem'].strip() or not q['rationale'].strip()):
                problems.append('mapping_or_structure')
            else:
                c['basic_structure']+=1
            if group==I.SLS:
                c['professional']+=1
                continue
            if q.get('evidence_ru') and q['evidence_ru'] not in I.body(r):
                problems.append('check_quotation')
            if not q.get('evidence_ru') and not q.get('evidence'):
                problems.append('evidence_unrecorded')
            if len({re.sub(r'\d+','N',v) for v in texts})<3:
                problems.append('check_diversity')
            try:
                if key in ids:
                    Q.logical(I.body(r),texts[ids.index(key)])
                Q.logical(I.body(r),q['rationale'])
                Q.check_quotes(q['rationale'],I.body(r))
            except ValueError as e:
                problems.append(str(e))
            if group=='curated':
                Q.structure(r,q,drill=True)
                Q.independent(r,q,curated.solve(Q.blind_input(r,q)))
                if any(v['review']==I.fingerprint([q,r['facts']]) for v in curated.REVIEWS.values()):
                    c['offline_checked']+=1
            elif (version,q['id']) in passed:
                c['passed_pipeline']+=1
            else:
                c['awaiting_semantic']+=1
            if decisions.get((version,q['id'])) in I.EXCLUDED:
                problems.append('withdrawn')
            if problems:
                issues.update(problems)
                flags.append(dict(collection=group,question=q['id'],issues=problems))
    totals=sum(counts.values(),Counter())
    sls=I.versions().filter(collection=I.SLS,active=True)
    archived=I.versions().filter(collection=I.news.PACKAGE)
    historical=Exposure.objects.filter(kind='assignment',version='')
    anonymous=None
    if practice.private_available():
        with I.cat.connect(news_only=True) as db:
            anonymous=db.execute('SELECT COUNT(*) FROM exposure').fetchone()[0]
    failures=Validation.objects.filter(status='quarantined')
    findings=Counter(failures.values_list('detail__issue',flat=True))
    return dict(collections=dict(counts),totals=totals,review_flags=issues,
        position_bias=[k for k,v in positions.items() if biased(v)],quarantined_versions=failures.values(
            'version','question').distinct().count(),validation_failures=findings,
        semantic_findings={k:findings.get(k) for k in ['wrong_key','NO_CORRECT_ANSWER','MULTIPLE_CORRECT_ANSWERS',
            'incorrect_explanation','wrong_evidence','poor_diversity']},
        sls_families=sls.values('family').distinct().count(),sls_migrated=sls.count(),
        retired_excerpts=archived.count(),parents=archived.values('family').distinct().count(),
        historical_assignments=historical.count(),
        assignments_without_event=PassageLog.objects.exclude(pk__in=PassageLog.objects.filter(
            activity__exposure__kind='assignment',activity__exposure__content=F('passage'))).count(),
        anonymous_catalog_rows=anonymous,inventory=I.inventory(user),
        dry_run_requests=2*totals['awaiting_semantic'],requests_made=0,
        limits='Null means unknown. Basic structure checks fields and mapping only. Anonymous rows, earlier previews and exact replay counts cannot be attributed automatically.'),flags


class Command(BaseCommand):
    help='Audit private inventory without paid calls. Use --sync to refresh assignment eligibility.'

    def add_arguments(self,p):
        p.add_argument('--sync',action='store_true')
        p.add_argument('--sync-only',action='store_true')
        p.add_argument('--user')
        p.add_argument('--output',type=Path)
        p.add_argument('--flags',type=Path)

    def handle(self,**opts):
        if opts['sync']:
            I.sync_private()
        if opts['sync_only']:
            return
        user=Learner.objects.get(username=opts['user']) if opts['user'] else None
        report,flags=audit(user)
        report['inventory_basis']='selected account' if opts['user'] else 'new account'
        for name,data in [('output',report),('flags',flags)]:
            if opts[name]:
                with opts[name].open('x',encoding='utf8') as f:
                    json.dump(data,f,indent=2)
        self.stdout.write(json.dumps(report,indent=2))
