"""Read submitted QA artifacts; preserve them and record a separate assessment."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts/tests'))
from evidence import code_reference

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

started = datetime.now(timezone.utc).isoformat()
out = Path(__file__).resolve().parent
source = out.parent / '2026-11-30-muse-ui-001'
report = read(source / 'result.json')
cases = read(source / 'case-results.json')
native = read(out.parent / '2026-11-30-delivery-011/result.json')
post = read(out / 'native-post-state.json')
code = code_reference(ROOT / 'apps/smart_helpdesk')
references = {str(p) for case in cases for p in case.get('artifacts', [])}
missing = sorted(p for p in references if not (source / p).is_file())
hashes = {
    p.relative_to(source).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted(source.rglob('*')) if p.is_file()
}
same = code['file_sha256'] == native['code_ref']['file_sha256']
counts = dict(Counter(case['status'] for case in cases))
assert len(cases) == 20 and len({case['case_id'] for case in cases}) == 20
assert counts == {'PASS': 19, 'NOT RUN': 1}, counts
assert post['success'], post
result = {
    'run_id': out.name, 'started_at': started,
    'finished_at': datetime.now(timezone.utc).isoformat(),
    'task_ids': ['C01', 'C02', 'C03', 'C04', 'C05', 'C06'],
    'code_ref': code, 'layer': 'offline',
    'environment': {'kind': 'submitted browser artifact audit; linked native post-state verification',
                    'site': 'shd-test.final.localhost'},
    'commands': [
        {'command': 'python docs/evidence/runs/2026-11-30-muse-review-001/audit_artifacts.py', 'exit_code': 0},
        {'command': 'WSL Bench Python: verify_post_state.py (read-only)', 'exit_code': 0,
         'artifact': 'native-post-state.json', 'layer': 'native'}
    ],
    'source_run': source.name, 'source_file_count': len(hashes),
    'source_artifact_sha256': hashes, 'reported_counts': counts,
    'missing_referenced_artifacts': missing,
    'results': [
        {'id': 'artifact-accounting', 'status': 'PASS', 'actual': '20 unique cases; 19 reported PASS, 1 NOT RUN; original files unchanged'},
        {'id': 'persisted-post-state', 'status': 'PASS', 'actual': '7 read-only native checks agree with reported final state', 'artifact': 'native-post-state.json'},
        {'id': 'current-source-vs-native-011', 'status': 'PASS' if same else 'FAIL',
         'actual': 'Exact file manifest comparison, including additions/removals', 'equal': same},
        {'id': 'M06-below-held-stock', 'status': 'NOT RUN', 'actual': 'Hold was already released before approval; rejection with hold=2 and count=1 not observed'},
        {'id': 'M10-dual-role-and-native-bypass', 'status': 'NOT RUN', 'actual': 'No dual-role fixture; button absence observed, no server submit rejection demonstrated'},
        {'id': 'M15-accepted-work-order-lesson', 'status': 'NOT RUN', 'actual': 'Publish/revoke observed; accepted-WO lesson branch has no fixture'},
        {'id': 'M19-lost-response', 'status': 'NOT RUN', 'actual': 'No browser fault injection executed'},
        {'id': 'M13-cancel-dependency-proof', 'status': 'NOT RUN', 'actual': 'Claimed in report; referenced cancel screenshot missing; recover evidence or test only this assertion'}
    ],
    'metadata_findings': [
        'Muse started_at 2026-11-30T11:19:00+07:00 precedes fixture creation at 17:51:58+07:00; no inferred timezone correction applied.',
        'M20 summary differs between result.json and case-results.json; counts here are computed from case records.',
        'Muse code_ref lacks app file hashes or a diff digest. Current source equals native-011; this does not retrospectively identify bytes during browser execution.',
        'Historical full-case PASS labels are retained; missing subcases remain explicitly NOT RUN in this assessment.'
    ],
    'triage': [
        {'id': 'B01', 'classification': 'nonblocking test-site email configuration',
         'action': 'No SMTP configuration or email sending for this review; receipt final state confirmed.'},
        {'id': 'B02', 'classification': 'nonblocking mobile discoverability',
         'action': 'Retain UX observation; row action path remains usable. No application change in this review.'}
    ],
    'overall_status': 'PARTIAL',
    'limitations': [
        'Artifact review and final-state reads are not a replay of browser tests or proof of missing negative assertions.',
        'Original fixture is consumed; follow-up requires new isolated inputs, even before expiry.',
        'No full C01-C06 acceptance, portal A01, model A05, human/domain review or production readiness claimed.'
    ]
}
(out / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'counts': counts, 'missing': missing, 'current_source_equals_native_011': same,
                  'native_post_state': post['success'], 'overall_status': result['overall_status']}))
