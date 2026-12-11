"""Independent PM assignment and KPI snapshot oracles after real browser writes."""
import argparse
import json
from decimal import Decimal
from pathlib import Path
from workspace_common import WorkspaceClient, Evidence

p=argparse.ArgumentParser()
p.add_argument('--runtime',required=True)
p.add_argument('--evidence',required=True,type=Path)
a=p.parse_args();c=WorkspaceClient(a.runtime)
t=next(t for t in c.fixtures()['tenants'] if t['key']=='alpha')
e=Evidence(a.evidence,['P4-PM','P4-T4'],'native-http',{'site':t['site_key']});error=None
try:
    for who in ('fieldtech','racefieldtech','othertech'):
        s=c.tenant_session(t,who)
        for dt,name in (('SHD PM Occurrence','si8gunigtp'),('SHD Finding','tjtd1s6et4')):
            r,d,_=c.read(s,t,'record',{'doctype':dt,'name':name})
            e.check(who+'-direct-'+dt,r.status_code==(200 if who=='fieldtech' else 403),'PM/Finding follows assigned WO, including same-customer other technician',{'http':r.status_code})
            for method,payload in (('records',{'doctype':dt}),('lookup',{'kind':dt})):
                r,d,_=c.read(s,t,method,payload)
                visible={v['source']['name'] if 'source' in v else v['name'] for v in d['data']['items']} if d else set()
                e.check(who+'-'+method+'-'+dt,r.status_code==200 and ((name in visible)==(who=='fieldtech')),'List and lookup use the same assignment boundary',{'http':r.status_code,'count':len(visible)})
    rows=c.operator('inspect',{'tenant':'alpha','doctype':'SHD PM Occurrence','fields':['name','status','due_original','observations'],'filters':{'name':'si8gunigtp'}})
    observations=json.loads(rows[0]['observations'])
    e.check('zero-measurement',rows[0]['status']=='Completed' and Decimal(str(next(v['value'] for v in observations if v['key']=='pressure')))==0,'Zero is an actual persisted valid measurement; complete retains original due date',{'status':rows[0]['status'],'due_original':rows[0]['due_original'],'observations':observations})
    manager=c.tenant_session(t,'manager')
    r=manager.post(t['url']+'/api/method/smart_helpdesk.service_queries.get_kpi_dashboard',json={'company':t['company'],'period_start':'2026-12-10T00:00','period_end':'2026-12-11T00:00','snapshot_id':'u27ba0gboq'},timeout=45)
    dto=r.json()['message'];(e.root/'snapshot-dto.json').write_text(json.dumps(dto,ensure_ascii=False,indent=2)+'\n')
    f=dto['data']['finance'];cohort=f['cohort_finance']
    e.check('snapshot-native-finance',r.status_code==200 and Decimal(cohort['submitted_net_revenue'])==375000 and Decimal(cohort['known_material_cost'])==110000 and Decimal(f['payment_summary']['allocated_amount'])==375000,'Snapshot source revenue, SLE material cost and native payment agree with independently checked exploratory ledgers',{'revenue':cohort['submitted_net_revenue'],'cost':cohort['known_material_cost'],'allocated':f['payment_summary']['allocated_amount']})
    e.check('missing-valuation-kept-null',cohort['missing_labor_valuations']==1 and cohort['provisional_contribution'] is None,'Unknown labor valuation never becomes zero profit/cost',{'missing':cohort['missing_labor_valuations'],'contribution':cohort['provisional_contribution']})
except Exception as ex:error=ex
finally:e.finish('workspace_pm_checks.py',error,['Snapshot is a historical observation of the exploratory journey; final frozen journey gets its own ledger oracle.'])
raise SystemExit(int(error is not None))
