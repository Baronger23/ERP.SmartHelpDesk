"""Read-only browser timings on the same owned fixture, no response mocks."""
import json
import argparse
import time
from portal_browser_tools import PortalBrowser,fixture

p=argparse.ArgumentParser();p.add_argument('--run',default='2026-12-10-p3-performance-001');args=p.parse_args()
b=PortalBrowser(args.run);t=fixture()['tenants'][0];page=5
b.call('list_pages');b.call('emulate',pageId=page,viewport='1440x1000x1')
samples=[]
observe='''()=>({navigation:performance.getEntriesByType('navigation').map(n=>({dcl:n.domContentLoadedEventEnd,load:n.loadEventEnd,responseEnd:n.responseEnd})),resources:performance.getEntriesByType('resource').map(r=>({path:new URL(r.name).pathname,kind:r.initiatorType,start:r.startTime,duration:r.duration,responseEnd:r.responseEnd,encoded:r.encodedBodySize,transfer:r.transferSize})),viewport:{width:innerWidth,height:innerHeight}})'''
for kind,path,label in [('react','/portal/requests','Yêu cầu dịch vụ'),('legacy','/shd_portal','Yêu cầu của bạn')]:
    for n in range(3):
        begin=time.perf_counter();b.navigate(page,t['url']+path);b.wait(page,label)
        # Both lists must contain the same scoped real fixture before measuring.
        b.wait(page,'P3 alpha scope A');sample=b.json(page,observe);sample.update({'surface':kind,'sample':n+1,'automation_ready_ms':(time.perf_counter()-begin)*1000});samples.append(sample)
        if n==0:b.capture(page,'perf-'+kind+'-list','Cùng ApproverA, tenantAlpha,20 hồ sơ/trang,desktop1440 và network mặc định.',[label,'P3 alpha scope A'])
b.navigate(page,t['url']+'/portal/requests');b.wait(page,'P3 alpha scope A');before=b.json(page,'()=>performance.getEntriesByType("resource").length');begin=time.perf_counter();b.click(page,'link "emmquevrsp ');b.wait(page,'Tiến độ hiện tại');b.wait(page,'Lịch sử tiến độ');detail=b.json(page,observe);detail['automation_task_ms']=(time.perf_counter()-begin)*1000;detail['initial_resource_count']=before
b.capture(page,'perf-react-detail','Điều hướng client tải chunk chi tiết và ba projection độc lập; số đo task gồm độ trễ MCP.',['Tiến độ hiện tại','Lịch sử tiến độ'])
(b.root/'observations.json').write_text(json.dumps({'samples':samples,'detail':detail,'method':'Same existing Edge profile, same tenant/user/scopes,1440x1000,no network shaping,no forced cache eviction,3 sequential samples per surface. Navigation/resource timings are browser timings; automation_ready_ms includes MCP and is not a user latency SLO. Legacy also renders intake/catalog; React list does not. No speed superiority claim.'},indent=2)+'\n',encoding='utf8');b.source_manifest('end')
