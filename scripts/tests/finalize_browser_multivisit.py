"""Reconcile existing G02 evidence without browser/site writes."""
from pathlib import Path
import json
from datetime import datetime,timezone
r=Path('docs/evidence/runs/2026-12-02-browser-inventory-002')
def read(name):return json.loads((r/name).read_text(encoding='utf-8'))
n,s,ids=read('native-final.json'),read('steps.json'),read('document-ids.json')
assert n['bins']=={'Stores':0,'Van':0,'Reject':1.0} and len(n['uses'])==2 and len(n['visits'])==2
assert sum(x['quantity'] for x in n['uses'])==2
assert all(x['remaining_qty']==0 for x in n['reservations'])
assert all(x['status']=='Completed' for x in n['visits'])
s[-1].update(expected='Kết thúc visit chỉ lưu visit; WO chuyển Technically complete bằng restore riêng.',actual='WO In progress revision6 đúng quy tắc finish_visit. Hai visit đều Completed; chưa chứng minh nhánh Incomplete.',status='PASS')
(r/'steps.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
result={'run_id':r.name,'started_at':s[0]['at'],'finished_at':datetime.now(timezone.utc).isoformat(),'task_ids':['C01','C05'],'layer':'browser','code_ref':n['code_ref'],'environment':{**n['environment'],'site':n['site'],'browser':'Native Chrome UI via CUA'},'commands':[{'command':'Browser transfer/start/consume/finish twice; read_browser_inventory.py','exit_code':0,'artifact':'steps.json'}],'results':[
 {'id':'G02-custody','acceptance_ids':['T07'],'status':'PASS','document_ids':ids,'expected':'Assign at Stores then transfer2 to Van; visit2 uses remaining1 without re-reserving2','actual':'Two uses1 each; Stores0 Van0 holds0; issues00036/00037 each100. Overconsume2 denied with no extra use.','artifacts':['native-final.json','native-after-overconsume-denied.json','steps.json','screens.html']},
 {'id':'G02-incomplete-branch','acceptance_ids':['T08'],'status':'NOT RUN','expected':'First visit Incomplete, true shortage blocks visit2','actual':'Both visits persisted Completed; exact subbranches require a fresh fixture. Do not alter existing visits.'},
 {'id':'C-BR-002','status':'FAIL','expected':'Route and displayed record agree after command success','actual':'Material-use route blank after both consume commands; new visit2 route displayed prior Completed visit. Read-only reload recovered correct records without replay.','artifacts':[x['screenshot'] for x in s if x['status'] in ('FAIL','BLOCKED')]}],
 'limitations':['Native/API seeded plan/assign/approval/opening stock, not browser proof.','First7 screenshot metadata separated from G01; raw metadata-before-correction.json preserved there.','Visit1 checkbox screenshot ambiguous; persisted Completed overrides intended Incomplete.','No restore/acceptance/invoice proof; no network fault testing.','C-BR-002 observed; root cause not established.'],'overall_status':'FAIL'}
(r/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print({'steps':len(s),'business':'PASS limited','UI':'FAIL','T08':'NOT RUN exact branch'})
