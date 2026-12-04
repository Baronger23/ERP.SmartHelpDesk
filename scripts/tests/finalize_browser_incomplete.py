"""Reconcile captured T08 browser steps; no site writes."""
from pathlib import Path
from datetime import datetime,timezone
import json
r=Path('docs/evidence/runs/2026-12-02-browser-inventory-004')
def read(name):return json.loads((r/name).read_text(encoding='utf-8'))
n,b,s,ids=read('native-final.json'),read('native-after-shortage-denied.json'),read('steps.json'),read('document-ids.json')
assert len(b['visits'])==len(b['uses'])==1 and b['visits'][0]['status']=='Incomplete'
assert b['bins']['Stores']==1 and b['reservations'][0]['remaining_qty']==0
assert n['bins']=={'Stores':0,'Van':0,'Reject':1.0}
assert len(n['uses'])==2 and sum(x['quantity'] for x in n['uses'])==2
assert {x['status'] for x in n['visits']}=={'Incomplete','Completed'}
assert all(x['remaining_qty']==0 for x in n['reservations'])
result={'run_id':r.name,'started_at':s[0]['at'],'finished_at':datetime.now(timezone.utc).isoformat(),'task_ids':['C01','C05'],'layer':'browser','code_ref':n['code_ref'],'environment':{**n['environment'],'site':n['site'],'browser':'Native Chrome UI via CUA'},'commands':[{'command':'Browser start/consume/finish Incomplete/release/denied start/reserve1/start/consume/finish; read_browser_inventory.py','exit_code':0,'artifact':'steps.json'}],'results':[{'id':'G04-T08','acceptance_ids':['T08','T27','T41'],'status':'PASS','document_ids':ids,'expected':'Incomplete after use1 leaves required1; true shortage blocks start; reserve1 permits second visit; total use2','actual':'Browser and native agree: first Incomplete, second Completed; denied start creates no visit; Stores0, two uses1, plan2 used2 remaining0, both holds0.','artifacts':['steps.json','screens.html','native-after-shortage-denied.json','native-final.json']},{'id':'C-BR-003','status':'FAIL','expected':'Opening reserve from a persisted reservation shows no invalid default-date warning','actual':'Expiry with microseconds triggers Date...must be in format yyyy-mm-dd; manually normalized to seconds before valid reserve. Root cause not established.','artifacts':['screenshots/G04-15-reserve-default-date-warning.png']}],'limitations':['Initial stock/plan/assign/approval are native/API prerequisites, not browser proof.','Source fingerprint first captured after shortage denial; no pre-first-action fingerprint claimed.','Browser control session reset recovered without replaying completed writes; logins not included in screenshots to avoid credentials.','WO intentionally remains In progress; no restore/invoice claim. No unstable network testing.'],'overall_status':'FAIL'}
(r/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print({'T08':'PASS','UI':'FAIL','screenshots':len(s)})
