"""Read-only cross-check of the synthetic PDF rehearsal; never creates a site."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import frappe
from pypdf import PdfReader
from smart_helpdesk.core import digest

ROOT = Path('/mnt/e/DUT.K1N4/HTTT/Project_SmartHelpDesk_Mainternance')
OUT = ROOT / 'docs/evidence/runs/2026-12-12-ai-demo-rehearsal-001'


def unpack(value):
    return json.loads(value) if isinstance(value, str) else value


def sha(value):
    return hashlib.sha256(value).hexdigest()


os.chdir('/home/frappe/frappe-bench/sites')
frappe.init(site='shd-test.full-dev.localhost', sites_path='/home/frappe/frappe-bench/sites')
frappe.connect()
try:
    frappe.db.sql('SET TRANSACTION READ ONLY')
    results = []
    for version, knowledge, generation, run_id, marker in (
        ('v1', 'g74r95u0j0', 'g75ab8aiod', 'gtmvefigvt', 'SEN-XANH-7429'),
        ('v2', 'jonhk9unt4', 'jooit2hks2', 'kmatahsp28', 'SEN-XANH-9631'),
    ):
        doc = frappe.get_doc('SHD Knowledge', knowledge)
        gen = frappe.get_doc('SHD Knowledge Generation', generation)
        source = frappe.get_doc('File', gen.source_file)
        uploaded = Path(source.get_full_path()).read_bytes()
        original = ROOT / f'output/pdf/ai-video/ai-video-source-{version}.pdf'
        original_bytes = original.read_bytes()
        pdf = PdfReader(original)
        chunks = frappe.get_all('SHD Knowledge Chunk', filters={'generation': generation},
            fields=['name', 'page', 'text', 'text_hash', 'embedding'], order_by='page')
        chunk = next(c for c in chunks if int(c.page) == 2 and marker in c.text)
        page = pdf.pages[1].extract_text(extraction_mode='layout')
        run = frappe.get_doc('SHD Agent Run', run_id)
        answer = unpack(run.answer)
        claim = next(c for c in answer['claims'] if c['source_id'] == chunk.name and marker in c['quote'])
        step = frappe.get_doc('SHD Agent Step', {'run': run_id, 'step_id': 'answer-v1'})
        arguments = unpack(step.arguments)
        checks = {
            'uploaded_bytes_match_original': uploaded == original_bytes,
            'original_has_two_pages': len(pdf.pages) == 2,
            'two_chunks': len(chunks) == 2,
            'page2_text_matches_pdf': ' '.join(page.split()) == ' '.join(chunk.text.split()),
            'text_hash_matches_app_digest': digest(chunk.text) == chunk.text_hash,
            'answer_quotes_page2_chunk': claim['quote'] in chunk.text,
            'chunk_was_model_input': chunk.name in arguments['source_ids'],
            'finalize_completed': step.status == 'Completed',
            'marker_not_in_metadata_or_question': marker not in ' '.join(str(v or '') for v in
                (doc.title, doc.content, doc.source_reference, run.objective)),
            'embedding_dimensions_512': len(unpack(chunk.embedding)) == 512,
            'an_phu_scope': doc.site == '1d1i4srevk' and doc.customer == 'DEMO - Nhà máy An Phú',
            'independent_author_reviewer': doc.owner == 'demo.reviewer@example.invalid' and doc.reviewed_by == 'demo.manager@example.invalid',
        }
        results.append({'version': version, 'knowledge': knowledge, 'generation': generation,
            'file_id': source.name, 'file_sha256': sha(uploaded), 'page2_chunk': chunk.name,
            'chunk_text_digest': chunk.text_hash, 'chunk_raw_utf8_sha256': sha(chunk.text.encode()),
            'chunk_digest_convention': 'smart_helpdesk.core.digest(text): SHA256 of canonical JSON string, not raw UTF8 text',
            'run_id': run_id, 'run_status': run.status, 'model': run.model,
            'embedding_model': gen.embedding_model, 'current_document_status': doc.status,
            'checks': checks})
    final_catalog = frappe.get_all('SHD Knowledge', filters={'name': ['in', [
        'g74r95u0j0', 'jonhk9unt4', 'fr00bt1lm1', 'avi16u122j', '6ple3tnj42',
        '1ek2n4684p', '1ek2ltvob7']]}, fields=['name', 'title', 'status', 'customer', 'site'])
    (OUT/'provenance.json').write_text(json.dumps({'at': datetime.now(timezone.utc).isoformat(),
        'layer': 'native-read-only', 'results': results, 'final_catalog': final_catalog},
        ensure_ascii=False, indent=2), encoding='utf-8')
    failed = [(row['version'], name) for row in results for name, passed in row['checks'].items() if not passed]
    print(json.dumps({'checks': sum(len(row['checks']) for row in results), 'failed': failed}))
    assert not failed, failed
finally:
    frappe.db.rollback()
    frappe.destroy()
