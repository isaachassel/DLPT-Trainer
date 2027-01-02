"""Build an allowlisted deployment ZIP locally; never upload or publish anything."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def hosted_files(root: Path):
    """Shared package inputs. Keep the local vocabulary studio out of both Spaces."""
    local_only = {
        'core/ales.py', 'core/lesson_study.py', 'core/study_content.py',
        'core/study_scheduler.py', 'core/study_store.py', 'core/vocabulary.py',
        'core/vocabulary_check.py', 'ui/lesson_study.py', 'ui/study.py',
        'ui/vocabulary_check.py',
    }
    for pattern in ('core/*.py', 'ui/*.py', 'ui/*.js', 'data/schemas/*.json', 'data/specs/*.json'):
        for path in root.glob(pattern):
            if path.relative_to(root).as_posix() not in local_only:
                yield path


def validate_authentic_audio(item, root):
    """Separate release path for attributed radio excerpts, never a TTS exception."""
    from core.preset_bank import ContentItem, validate_item
    from core.reading_import import public_url
    native = ContentItem.model_validate(item)
    p, audio = native.passage, native.audio
    if (native.review.status not in {'approved','approved_diagnostic'} or not native.review.reuse_attested or
            not audio or audio.synthetic_tts or audio.source_type != 'authentic/open-licensed' or
            p.source_type != 'authentic/open-licensed' or native.recording.provider != 'authentic radio'):
        raise ValueError('Authentic audio requires explicit named curator approval and reuse attestation')
    provenance = p.provenance
    required = ('source_author', 'source_publisher', 'source_original_url', 'audio_license',
                'audio_license_url', 'caption_author', 'caption_source_url', 'caption_license',
                'caption_license_url', 'selection', 'modifications')
    if any(not provenance.get(k) for k in required):
        raise ValueError('Authentic audio and caption attribution must be complete')
    if (audio.license != 'CC BY 3.0' or provenance['audio_license'] != audio.license or
            provenance['audio_license_url'] != 'https://creativecommons.org/licenses/by/3.0/' or
            provenance['caption_license'] != 'CC BY-SA 4.0' or
            provenance['caption_license_url'] != 'https://creativecommons.org/licenses/by-sa/4.0/' or
            any(not public_url(provenance[k]) for k in required if k.endswith('_url'))):
        raise ValueError('Unsupported or inconsistent authentic source licensing; review release policy')
    if audio.content_hash != native.audio_sha256:
        raise ValueError('Authentic recording checksum review required')
    validate_item(native, root)


def legacy_files(root: Path = ROOT) -> list[Path]:
    paths = [root / name for name in ("app.py", "requirements.txt", "LICENSE")]
    paths.extend(hosted_files(root))
    # Only ship active manifest references, never retired/orphan recordings.
    bank_path = root / "data/assessment/bank.json"
    if not bank_path.is_file():
        raise ValueError("Missing or unsafe package entry: bank.json")
    for item in json.loads(bank_path.read_text(encoding="utf-8"))["items"]:
        if (item.get('passage', {}).get('source_type') == 'authentic/permission-granted'
                or item.get('passage', {}).get('provenance', {}).get('distribution_scope') == 'authorized_trainer_only'):
            raise ValueError('Restricted instructor content cannot be publicly packaged')
        if item.get("review", {}).get("status") not in {"approved","approved_diagnostic"} or item.get('passage',{}).get('provenance',{}).get('diagnostic_eligible')=='false':
            continue
        if item.get("audio"):
            authentic = item['audio'].get('source_type') == 'authentic/open-licensed'
            if authentic:
                validate_authentic_audio(item, root)
            review = item.get("recording", {}).get("license_review") or {}
            if not authentic and (item.get("recording", {}).get("account_tier") not in
                    {"starter", "creator", "pro", "scale", "business", "enterprise"}
                    or review.get("commercial_use") is not True
                    or review.get("attribution_required") is not False
                    or review.get("model_status") != "generally_available"):
                raise ValueError(f"Audio license review required: {item.get('id', 'unknown')}")
            name = item["audio"]["path"]
            asset = root / name
            audio_root = (root / "data/assessment/audio").resolve()
            if (Path(name).is_absolute() or not asset.resolve().is_relative_to(audio_root)
                    or asset.suffix.lower() != ".mp3"):
                raise ValueError("Missing or unsafe package entry: audio path")
            if (not asset.is_file() or (not authentic and review.get("audio_sha256") != item.get("audio_sha256"))
                    or hashlib.sha256(asset.read_bytes()).hexdigest() != item.get("audio_sha256")):
                raise ValueError(f"Audio checksum review required: {item.get('id', 'unknown')}")
            paths.append(asset)
    paths += [root / "data/assessment/bank.json", root / "data/assessment/audio/NOTICE.md",
              root / "data/assessment/audio_license_audit.json"]
    # Only the private trainer retains the draft catalog and historical presets.
    from scripts.prepare_teacher_preview import prepare
    paths.extend(prepare(root))
    # Refuse symlinks/junction escapes, including those at an ancestor directory.
    for path in paths:
        if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Missing or unsafe package entry: {path.name}")
    return sorted(set(paths))


def package_files(root: Path = ROOT) -> list[Path]:
    from core.preset_bank import PUBLIC_INTROS, PublicTestBank
    from core.reading_import import public_url
    manifest = root / 'data/public_test/bank.json'
    if not manifest.is_file():
        raise ValueError('Missing or unsafe public test manifest')
    bank = PublicTestBank(root).load()
    if bank.load_warnings or bank.pending_count or not bank.passages:
        raise ValueError('Invalid public test bank: ' + str(bank.load_warnings))
    paths = [root / name for name in ('app.py', 'requirements.txt', 'LICENSE',
                                      'data/public_test/NOTICE.md')] + [manifest]
    # Fixed English instructions are UI assets, never test recordings.
    introductions = {
        'news': '7bc00d5fbb6e96565fd73f323014faf02477ce2e1a9757930eba0d998e069706',
        'interview': 'f06876d2848715ef7be9d82235e433663ce198a4ce1a4641913b49a84303b711',
        'announcement': 'bf575988846053e94b89ec7383da60e569d0e6ba53975d9eb2c2be5108ce4993',
        'conversation': 'd3e34ea4363f4763f5aafd5cc832f8eec5ff028f8b267be963765c8512cbf9a9',
        'message': '6036c5785d3eb4b9bfb135665dcfe0da904e4de0c955e491807608486d6c9a16',
    }
    if introductions.keys() != PUBLIC_INTROS.keys():
        raise ValueError('Public introduction list does not match the player')
    for genre, digest in introductions.items():
        intro = root / f'data/public_test/audio/intro-{genre}.mp3'
        if not intro.is_file() or hashlib.sha256(intro.read_bytes()).hexdigest() != digest:
            raise ValueError('Missing or changed public audio introduction')
        paths.append(intro)
    paths.extend(p for p in hosted_files(root) if p != root / 'ui/teacher_preview.py')
    for item in bank.reviewed_items.values():
        p = item.passage
        info = p.provenance
        if item.authoring_record:
            raise ValueError('Private authoring record in public test')
        # PublicTestBank already checked the allocation, transcript, recording
        # rights and file digest. Original scenarios have no external source URL.
        if p.source_type == 'synthetic':
            if item.audio:
                paths.append(root / item.audio.path)
            continue
        if (not info.get('attribution') or not public_url(info['source_original_url'])
                or not public_url(info['source_license_url'])):
            raise ValueError('Incomplete or private public-test metadata')
        if item.audio:
            if (p.genre not in ('news', 'interview') or item.recording.provider != 'Voice of America'
                    or info['source_license_url'] != 'https://learningenglish.voanews.com/p/6021.html'
                    or not info['source_original_url'].startswith('https://commons.wikimedia.org/wiki/File')
                    or not info.get('original_sha256')
                    or bank.allocations[p.id]['original_sha256'] != info['original_sha256']
                    or item.audio.content_hash != item.audio_sha256):
                raise ValueError('Unreviewed recording')
            paths.append(root / item.audio.path)
        elif (p.license != 'CC BY-SA 4.0' or not info.get('source_archive_revision_url')
              or not info.get('source_history_url')):
            raise ValueError('Missing reading source attribution')
    if any(not path.is_file() or not path.resolve().is_relative_to(root.resolve()) for path in paths):
        raise ValueError('Missing or unsafe package entry')
    return sorted(set(paths))


SPACE_README = """---
title: "Russian Practice Test"
emoji: 🎧
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: "6.5.1"
python_version: "3.12"
app_file: app.py
pinned: false
license: mit
---

# Russian practice test

Choose reading or listening. Both start at Level 2 and adapt from 0+ through 3.
Each full test has six passages and twelve questions. A brief AI-voiced English
introduction precedes two original-speed plays with a beep between them.
Results are unofficial, uncalibrated practice estimates. Browser memory helps
avoid repeats on this device. There are no accounts in this public demo.

Levels 0+ and 1 use AI-generated everyday scenarios with synthetic voices for listening.
Levels 1+ through 3 use authentic material. News and interview recordings are
credited to Voice of America. Russian Wikivoyage and Wikipedia
excerpts and their English translations are licensed under CC BY-SA 4.0.
See the completed review and SOURCE_CREDITS.html for attribution, links and
modifications. The MIT license covers code only. No endorsement is implied.
"""


def build_package(root: Path = ROOT) -> Path:
    files = package_files(root)
    output = root / "storage/exports/deployment"
    output.mkdir(parents=True, exist_ok=True)
    archive = output / "dlpt-demo.zip"
    manifest = []
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for path in files:
            content = path.read_bytes()
            name = path.relative_to(root).as_posix()
            bundle.writestr(name, content)
            manifest.append({"path": name, "bytes": len(content),
                             "sha256": hashlib.sha256(content).hexdigest()})
        bundle.writestr("README.md", SPACE_README)
        manifest.append({"path": "README.md", "bytes": len(SPACE_README.encode()),
                         "sha256": hashlib.sha256(SPACE_README.encode()).hexdigest()})
        from core.preset_bank import read_package
        from core.source_credits import credits_html, source_snapshot
        credits = {i.id: source_snapshot(i.passage)
                   for i in read_package(root / 'data/public_test/bank.json').items}
        notice = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Source credits</title><body>' +
                  credits_html(credits) + '</body></html>').encode('utf-8')
        bundle.writestr('SOURCE_CREDITS.html', notice)
        manifest.append({'path': 'SOURCE_CREDITS.html', 'bytes': len(notice), 'sha256': hashlib.sha256(notice).hexdigest()})
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    # Six flat files can be uploaded using the standard browser file chooser,
    # preserving nested module/audio paths inside the reviewed archive.
    upload = output / "browser-upload"
    upload.mkdir(exist_ok=True)
    shutil.copyfile(archive, upload / archive.name)
    for name in ("requirements.txt", "LICENSE"):
        shutil.copyfile(root / name, upload / name)
    shutil.copyfile(root / "scripts/launch_space.py", upload / "launch_space.py")
    shutil.copyfile(root / "data/public_test/NOTICE.md", upload / "AUDIO_NOTICE.md")
    (upload / "README.md").write_text(
        SPACE_README.replace("app_file: app.py", "app_file: launch_space.py")
        .replace("`data/assessment/audio/NOTICE.md`", "`AUDIO_NOTICE.md`"), encoding="utf-8")
    return archive


if __name__ == "__main__":
    print(build_package())
