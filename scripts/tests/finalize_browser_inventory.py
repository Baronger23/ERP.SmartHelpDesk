"""Validate recorded G01 facts and package genuine step screenshots, without site writes."""
import argparse
from datetime import datetime,timezone
import html
import json
from pathlib import Path
from PIL import Image

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('run',type=Path)
args=p.parse_args()
r=args.run
steps=json.loads((r/'steps.json').read_text(encoding='utf-8'))
native=json.loads((r/'native-ledger-final.json').read_text(encoding='utf-8'))
before=json.loads((r/'native-after-plan.json').read_text(encoding='utf-8'))
ids=json.loads((r/'document-ids.json').read_text(encoding='utf-8'))
assert native['bins']=={'Stores':1.0,'Van':0,'Reject':1.0}
assert len(native['uses'])==len(native['returns'])==1
assert native['uses'][0]['quantity']==native['returns'][0]['quantity']==1
assert all(x['remaining_qty']==0 for x in native['reservations'])
entries={x['name']:x for x in native['native_entries']}
assert entries[ids['transfer']]['stock_entry_type']=='Material Transfer'
assert entries[ids['issue']]['stock_entry_type']=='Material Issue'
assert entries[ids['issue']]['total_outgoing_value']==100
assert entries[ids['return_transfer']]['stock_entry_type']=='Material Transfer'
assert all(entries[x]['docstatus']==1 for x in ('MAT-STE-2026-00031','MAT-STE-2026-00032','MAT-STE-2026-00033'))
assert before['code_ref']['app_source_sha256']==native['code_ref']['app_source_sha256']
for step in steps:
    img=r/step['screenshot']
    im=Image.open(img)
    if not step.get('image_crop'):
        im.crop((0,120,im.width,im.height)).save(img)
        step['image_crop']='Removed native Chrome tab/address/bookmark strip (top120px); application pixels unchanged.'
(r/'steps.json').write_text(json.dumps(steps,ensure_ascii=False,indent=2),encoding='utf-8')
result={'run_id':r.name,'started_at':steps[0]['at'],'finished_at':datetime.now(timezone.utc).isoformat(),
 'task_ids':['C01','C05'],'layer':'browser','code_ref':native['code_ref'],
 'environment':{**native['environment'],'site':native['site'],'web_port':8000,'browser':'Native Chrome UI via CUA; direct tab access unavailable'},
 'commands':[{'command':'Browser declare/reserve/transfer/assign/start/consume/return; read_browser_inventory.py after plan/transfer/final','exit_code':0,'artifact':'steps.json'}],
 'results':[{'id':'G01','acceptance_ids':['T12','T27','T41'],'status':'PASS','document_ids':ids,
 'expected':'Stores2 → transfer2 to Van → consume1 → return1; Stores1/Van0, one use1, one return1, cost native issue100.',
 'actual':'All business actions through scoped manager/keeper/tech browser sessions; 23 screenshots; native source reads agree. Assignment before hold denied, after hold/transfer succeeds.',
 'artifacts':['steps.json','native-after-plan.json','native-after-transfer.json','native-ledger-final.json','screens.html']}],
 'limitations':['Only G01 custody business sequence verified; remaining groups not completed by this run. No network fault testing.',
 'Initial request/estimate approval/opening stock are API/native prerequisites, not browser proof.',
 'First source manifest captured after browser declaration/failed assignment, before reserve/transfer/consume/return; no retrospective pre-first-action hash claimed.',
 'WO remains In progress with visit Started and plan remaining1 after return. This run does not claim technical completion, invoice/charge reconciliation, or independent review.',
 'Default return dialog quantity reflected original2 rather than remaining1; tester set1 before submit. UX observation retained.'],
 'overall_status':'PASS'}
(r/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
parts=['<!doctype html><html lang="vi"><meta charset="utf-8"><title>G01 — Kho, xe, dùng và trả thừa</title><style>body{font:18px/1.6 Georgia;max-width:1200px;margin:auto;padding:24px}img{max-width:100%}article{border-top:1px solid #aaa;padding:20px 0}small{color:#555}</style><h1>G01 — Kho → xe → dùng1 → trả1</h1><p>Kết quả PASS cho chuỗi custody; không phải nghiệm thu toàn bộ C01–C06.</p>']
for s in steps:
    parts.append('<article><h2>'+html.escape(s['step_id']+' — '+s['purpose'])+'</h2><small>'+html.escape(s['actor']+' / '+s['role'])+'</small><p><b>Thao tác:</b> '+html.escape(s['action'])+'</p><img src="'+s['screenshot']+'"><p><b>Mong đợi:</b> '+html.escape(s['expected'])+'</p><p><b>Thực tế:</b> '+html.escape(s['actual'])+'</p></article>')
(r/'screens.html').write_text(''.join(parts)+'</html>',encoding='utf-8')
print(json.dumps({'G01':'PASS','screenshots':len(steps),'native_issue_cost':100}))
