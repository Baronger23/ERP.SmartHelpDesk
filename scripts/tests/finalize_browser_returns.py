"""Validate captured return/quarantine browser run; no site writes."""
from pathlib import Path
from datetime import datetime,timezone
import json
r=Path('docs/evidence/runs/2026-12-02-browser-inventory-003')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
n=read(r/'native-ledger-final.json');b=read(r/'native-after-denials.json');s=read(r/'steps.json');ids=read(r/'document-ids.json')
assert b['bins']=={'Stores':0,'Van':1.0,'Reject':1.0} and len(b['returns'])==0
assert n['bins']=={'Stores':1.0,'Van':0,'Reject':1.0} and len(n['returns'])==len(n['uses'])==1
assert n['work_order']['status']=='Technically complete'
assert next(x for x in n['native_entries'] if x['name']==ids['quarantine_issue_draft'])['docstatus']==0
assert next(x for x in n['native_entries'] if x['name']==ids['return_transfer'])['docstatus']==1
result={'run_id':r.name,'started_at':s[0]['at'],'finished_at':datetime.now(timezone.utc).isoformat(),'task_ids':['C01','C02','C05'],'layer':'browser','code_ref':n['code_ref'],'environment':{**n['environment'],'site':n['site'],'browser':'Native Chrome UI via CUA'},'commands':[{'command':'Browser return validation and valid return, native quarantine Submit; read_browser_inventory.py','exit_code':0,'artifact':'steps.json'}],'results':[{'id':'G03-expired-terminal-return','acceptance_ids':['T12','T15','T42'],'status':'PASS','document_ids':ids,'expected':'Overreturn/negative/stale/same warehouse/quarantine denied; return1 from expired hold after technical completion succeeds','actual':'Five validation denials preserve Stores0 Van1 Reject1 and returns0; valid return00042 yields Stores1 Van0, one use1 one return1, WO remains Technically complete.','artifacts':['steps.json','screens.html','native-after-denials.json','native-ledger-final.json']},{'id':'G03-native-quarantine-issue','acceptance_ids':['T04','T43'],'status':'PASS','expected':'Native Submit cannot issue rejected stock','actual':'Stock User confirmed native Submit00041; QUARANTINED_STOCK denied, draft docstatus0 and Reject1 preserved.'}],'limitations':['Opening/plan/reserve/transfer/consume/finish/restore and explicit expired timestamp are isolated native/API prerequisites, not browser proof.','Return checked at Technically complete; Closed/Cancelled WO not claimed.','No wrong-WO consume, foreign-company, quarantine reserve/transfer/consume or rejected receipt binding proof in this run.','Stock Settings permission notice appeared on native form startup; actual subsequent Submit reached quarantine guard.','No network faults or replay of previous completed cases.'],'overall_status':'PASS'}
(r/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print({'G03':'PASS limited','screenshots':len(s)})
