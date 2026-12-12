const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const ctx={window:{},frappe:{utils:{escape_html:v=>String(v)}}};vm.runInNewContext(fs.readFileSync(path.resolve(__dirname,'../../apps/smart_helpdesk/smart_helpdesk/public/js/c_records.js'),'utf8'),ctx);
const filter=ctx.window.shd_c_records.knowledgeFamilyFilters,plain=v=>JSON.parse(JSON.stringify(v));let checks=0;
const equal=(a,b)=>{assert.deepEqual(plain(a),plain(b));checks++;};
const doc={company:'C',customer:'A',site:'S',model:'PUMP',source_reference:'DOC-001',title:'Old',document_version:'1'};
equal(filter(doc),{company:'C',customer:'A',site:'S',model:'PUMP',source_reference:'DOC-001'});
equal(filter({...doc,title:'Renamed',document_version:'2'}),filter(doc));
for(const key of ['company','customer','site','model','source_reference']){assert.notDeepEqual(plain(filter({...doc,[key]:'OTHER'})),plain(filter(doc)));checks++;}
for(const key of ['company','model','source_reference'])equal(filter({...doc,[key]:''}),null);
equal(filter({...doc,source_reference:'   '}),null);
equal(filter({...doc,site:null}).site,['is','not set']);equal(filter({...doc,customer:null}).customer,['is','not set']);
equal(filter({...doc,source_reference:'a%_b'}).source_reference,'a%_b');
console.log(JSON.stringify({status:'PASS',checks,layer:'pure Knowledge family filter',limitations:'No native query permissions or browser acceptance inferred.'}));
