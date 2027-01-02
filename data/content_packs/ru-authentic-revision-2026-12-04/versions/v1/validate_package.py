"""Validate this standalone bank with Python 3; ffmpeg adds media checks if installed."""
from pathlib import Path
from collections import Counter
import base64,hashlib,json,re,shutil,subprocess,sys
from html.parser import HTMLParser

ROOT=Path(__file__).resolve().parent
bank=json.loads((ROOT/'bank.json').read_text())
errors=[];warnings=[];checks=Counter()
def check(ok,msg):
    checks['assertions']+=1
    if not ok:errors.append(msg)
def wc(s):return len(re.findall(r"[A-Za-z0-9]+(?:[’'–-][A-Za-z0-9]+)*",s))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def clean(s):return re.sub(r'\s+',' ',s).strip()

try:
    import jsonschema
except ImportError:
    warnings.append('Optional jsonschema package absent; semantic and structural checks still run.')
else:
    try:jsonschema.Draft202012Validator(json.loads((ROOT/'schema.json').read_text())).validate(bank);checks['json_schema_validated']=1
    except Exception as e:errors.append('JSON schema: '+str(e))

items=bank['items'];ids=[i['id'] for i in items]
check(len(ids)==len(set(ids)),'Duplicate item IDs')
check(Counter(i['skill'] for i in items)=={'reading':6,'listening':6},'Expected 6 reading and 6 listening')
qids=[];answers=Counter()
for i in items:
    check(i['english_word_count']==wc(i['english_translation']),i['id']+': translation count mismatch')
    check(len(i['questions'])==3,i['id']+': expected three questions')
    check(i['review_status']=='draft_teacher_review' and i['diagnostic_eligible'] is False,i['id']+': review status changed without package revision')
    check(i['source']['url'].startswith('https://') and i['source']['attribution'],i['id']+': missing source')
    if i['skill']=='reading':
        units={u['id']:u for u in i['passage']['paragraphs']}
        slug=i['id'].split('-')[-1]
        source=json.loads((ROOT/'provenance'/f'{slug}_source_paragraphs.json').read_text())
        for u in units.values():check(u['text']==clean(source[u['source_paragraph_index']]),i['id']+': Russian source wording altered')
        check(i['passage']['text']=='\n\n'.join(u['text'] for u in units.values()),i['id']+': passage joining mismatch')
        check(i['english_word_count']<=bank['measurement_guide']['limits'][i['provisional_ilr']]['reading_english_words_max'],i['id']+': reading exceeds guide maximum')
        check(i['length_check']['status']=='pass',i['id']+': invalid reading pass')
        checks['reading_items']+=1
    else:
        units={u['id']:u for u in i['transcript']['cues']}
        dur=i['audio']['original_duration_seconds']
        for u in units.values():check(0<=u['start_seconds']<u['end_seconds']<=dur+.001,i['id']+': invalid cue time '+u['id'])
        for path_key,hash_key in [('path','sha256'),('original_path','original_sha256')]:
            p=ROOT/i['audio'][path_key];check(p.is_file(),i['id']+': missing audio');check(p.is_file() and sha(p)==i['audio'][hash_key],i['id']+': media hash mismatch')
        check(abs(i['audio']['mp3_container_duration_seconds']-dur)<.2,i['id']+': unexpected duration change')
        check(i['length_check']['status']=='unresolved_translation_timing_basis',i['id']+': listening timing incorrectly marked resolved')
        check(i['length_check']['english_translation_rendition_seconds'] is None,i['id']+': fabricated English rendition duration')
        if shutil.which('ffmpeg'):
            r=subprocess.run(['ffmpeg','-v','error','-i',str(ROOT/i['audio']['path']),'-f','null','-'],capture_output=True,text=True)
            check(r.returncode==0 and not r.stderr.strip(),i['id']+': MP3 decode error '+r.stderr[:150]);checks['audio_decoded']+=1
        if i['length_check']['source_duration_comparison_advisory_only']=='above_numeric_maximum':warnings.append(i['id']+': original source duration exceeds the numerical guide limit; translation-based compliance is unresolved.')
        checks['listening_items']+=1
    for q in i['questions']:
        qids.append(q['id']);answers[q['correct_option_id']]+=1
        check([o['id'] for o in q['options']]==list('ABCD'),q['id']+': invalid option IDs')
        check(len(set(o['text'] for o in q['options']))==4,q['id']+': duplicate options')
        check(q['correct_option_id'] in 'ABCD' and len(q['correct_option_id'])==1,q['id']+': invalid key')
        check(set(q['option_rationales'])==set('ABCD'),q['id']+': missing option explanation')
        check(bool(q['evidence']),q['id']+': missing evidence')
        for e in q['evidence']:
            check(e['unit_id'] in units and e['quote']==units[e['unit_id']]['text'],q['id']+': evidence differs from source unit')
        checks['questions']+=1
check(len(qids)==36 and len(set(qids))==36,'Question IDs not unique or count not 36')

learner=json.loads((ROOT/'learner_preview.json').read_text())
for x in learner['items']:
    check(set(x).issubset({'id','language','skill','learner_context','passage_text','audio_path','questions'}),'Unexpected learner field')
    for q in x['questions']:check(set(q)=={'id','stem','options'},'Answer-bearing learner question field')
    if x['skill']=='listening':check('passage_text' not in x,'Listening transcript exposed in learner preview')
check([i['id'] for i in learner['items']]==ids,'Learner inventory mismatch')
class ReviewHTML(HTMLParser):
    def __init__(self):super().__init__();self.counts=Counter();self.audio=[];self.buttons=[]
    def handle_starttag(self,tag,attrs):
        self.counts[tag]+=1;attrs=dict(attrs)
        if tag=='audio':self.audio.append(attrs['src'])
        if tag=='button':self.buttons.append(attrs)
h=ReviewHTML();h.feed((ROOT/'TEACHER_REVIEW.html').read_text())
check(h.counts['article']==12 and h.counts['fieldset']==36 and len(h.audio)==6,'Review HTML inventory mismatch')
for src,i in zip(h.audio,[i for i in items if i['skill']=='listening']):
    check(src.startswith('data:audio/mpeg;base64,'),'Invalid embedded audio MIME type')
    check(hashlib.sha256(base64.b64decode(src.split(',',1)[1])).hexdigest()==i['audio']['sha256'],'Embedded review audio mismatch')
for b,q in zip(h.buttons,[q for i in items for q in i['questions']]):
    check(b['data-question']==q['id'] and b['data-answer']==q['correct_option_id'],'Review HTML answer mapping mismatch')
checks['html_structure_and_embedded_audio']=1
if (ROOT/'MANIFEST.json').exists():
    for f in json.loads((ROOT/'MANIFEST.json').read_text())['files']:
        p=ROOT/f['path']
        # Report is regenerated on explicit --write-report; exclude it from that one comparison.
        if '--write-report' in sys.argv and p.name=='VALIDATION_REPORT.json':continue
        check(p.is_file() and sha(p)==f['sha256'],'Manifest mismatch: '+f['path'])
warnings.extend(['All items require teacher content/level review; no psychometric calibration performed.','Original recordings were decoded but not independently auditioned.','All listening English-rendition timing measurements remain unresolved.'])
report={'status':'pass' if not errors else 'fail','checks':dict(checks),'correct_option_distribution':dict(answers),'errors':errors,'review_warnings':warnings,'not_validated':['aural transcript fidelity','empirical item difficulty','official DLPT equivalence','English listening-rendition timing','browser rendering and click interaction (local browser executable unavailable)','integration in the destination repository']}
if '--write-report' in sys.argv:(ROOT/'VALIDATION_REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
sys.exit(1 if errors else 0)
