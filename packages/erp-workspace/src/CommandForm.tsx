import {useEffect,useId,useRef,useState} from 'react'
import {Button} from './button'
import meta from '@shd/contracts/legacy-ui'
import type {RecordDetail,Field as ContractField,Json} from '@shd/contracts/staff'
import {useMutation,useSession} from './runtime'
import {Modal,Field,ErrorBox,label,Status} from './components'
import {read} from '@shd/frappe-client/staff'
import {lookup} from '@shd/contracts/staff'
import {initialPayload} from './command-model'
export {valuesOf,initialPayload} from './command-model'

type Values=Record<string,unknown>
type Column={fieldname:string;fieldtype:string;label:string;reqd?:number;options?:string;default?:unknown}
const tables=meta.tables as Record<string,Column[]>,selects=meta.selects as Record<string,string[]>
const automatic=new Set(['receive_request','acknowledge','start_visit','finish_visit','restore','accept_work','complete_pm'])
const contextKeys:Record<string,string>={'SHD Request':'request','SHD Incident':'incident','SHD Work Order':'work_order_id','SHD Visit':'visit','SHD Reservation':'reservation','SHD Demand':'demand','SHD Demand Supply':'supply','SHD PM Plan':'plan','SHD PM Occurrence':'occurrence','SHD Finding':'finding','SHD Wait Interval':'interval','SHD Estimate':'estimate','SHD Charge':'source_name','SHD Stock Review':'review'}
export function CommandForm({command,record,extra={},onClose,onSuccess}:{command:string;record?:RecordDetail;extra?:Values;onClose:()=>void;onSuccess:(value:unknown)=>void}){
  const {boot}=useSession(),config=boot.commands.find(x=>x.command===command),mutation=useMutation()
  const [values,setValues]=useState(()=>initialPayload(command,record,{...(command==='triage'?{owner:boot.user}:{}),...extra},config?.arguments||[])),[confirm,setConfirm]=useState(false),[checked,setChecked]=useState(false)
  const [validation,setValidation]=useState('')
  const form=useRef<HTMLFormElement>(null)
  useEffect(()=>{
    const node=form.current,dialog=node?.closest('dialog')
    if(!node||!dialog?.open)return
    // Disabled edit fields lose focus on review; keep keyboard focus in the
    // current step, including after an ambiguous or failed submission.
    if(!node.contains(document.activeElement)||document.activeElement?.matches(':disabled')){
      const next=node.querySelector<HTMLElement>('input:not(:disabled),select:not(:disabled),textarea:not(:disabled),button:not(:disabled)')
      ;(next||dialog).focus({preventScroll:true})
    }
  },[confirm,mutation.busy,mutation.locked])
  if(!config)return <Modal title="Thao tác không khả dụng" busy={false} onClose={onClose}><p>Vai trò hiện tại không được thực hiện thao tác này. Tải lại hồ sơ để kiểm tra quyền.</p></Modal>
  const update=(key:string,value:unknown)=>setValues(x=>({...x,[key]:value}))
  const fixed=new Set(['expected_revision','expected_modified','binding_hash',...(record?['record_type','name',contextKeys[record.record.source.doctype]]:[]),...(command==='receive_purchase'&&record?.record.source.doctype==='SHD Demand Supply'?['demand','purchase_order']:[])])
  const timeFields=config.arguments.filter(a=>automatic.has(command)&&['occurred_at','reported_at','received_at'].includes(a.name)).map(a=>a.name)
  const submit=async()=>{
    const payload={...values}
    for(const arg of config.arguments){
      const value=payload[arg.name]
      if(timeFields.includes(arg.name)){delete payload[arg.name];continue}
      if(value===''&&!arg.required)payload[arg.name]=arg.default
      if(arg.name==='evidence'&&command==='finish_visit')payload[arg.name]={note:String(value).trim()}
      if(['requirements','lines','counts','quantities','observations','findings','measurements'].includes(arg.name)&&!Array.isArray(payload[arg.name]))payload[arg.name]=[]
      if(arg.name==='evidence_refs'&&typeof value==='string')payload[arg.name]=value.split(/[\s,]+/).filter(Boolean)
    }
    const value=await mutation.run(command,payload,timeFields)
    if(value!==undefined)onSuccess(value)
  }
  return <Modal title={label(command)} busy={mutation.busy} onClose={onClose}>
    {record&&<div className="erp-context"><p>{record.record.title}</p><span>{record.record.source.doctype} · {record.record.source.name}</span><Status value={record.record.status}/></div>}
    <p className="text-xs text-slate-400 mb-5">Giờ doanh nghiệp: {boot.timezone}. Thời điểm thực tế được lấy từ máy chủ tại lượt gửi; retry giữ nguyên thời điểm và nội dung.</p>
    {command==='close_request'&&<p className="erp-callout">Khi đóng yêu cầu, hệ thống giải phóng vật tư còn giữ tại kho cấp cho gói đã nghiệm thu. Nếu đã chuyển vật tư sang kho tác nghiệp, nhân viên kho cần ghi nhận phần chưa dùng trả về kho trước.</p>}
    <form ref={form} className="space-y-4" onSubmit={e=>{e.preventDefault();if(!confirm){const tableRequired=command==='restore'?['measurements']:command==='propose_estimate'?['lines']:command==='complete_pm'?['observations']:[];const missing=config.arguments.filter(a=>(a.required||tableRequired.includes(a.name))&&!timeFields.includes(a.name)&&((tableRequired.includes(a.name)&&Array.isArray(values[a.name])&&!(values[a.name] as unknown[]).length)||values[a.name]===null||values[a.name]===undefined||typeof values[a.name]==='string'&&!String(values[a.name]).trim()));if(missing.length){setValidation('Điền đủ: '+missing.map(a=>label(a.name)).join(', '));return}setValidation('');setConfirm(true);return}void submit()}}>
      {config.arguments.filter(a=>!timeFields.includes(a.name)&&!fixed.has(a.name)).map(arg=>{
        const key=arg.name,value=values[key],disabled=mutation.busy||mutation.locked||confirm
        if(tables[key])return <Grid key={key} record={record} name={key} rows={(value||[]) as Values[]} onChange={v=>update(key,v)} disabled={disabled}/>
        if(typeof arg.default==='boolean'||['approve','completed','required_for_restoration','auto_revision'].includes(key))return <label key={key} className="erp-check"><input type="checkbox" checked={Boolean(value)} onChange={e=>update(key,e.target.checked)} disabled={disabled}/>{label(key)}</label>
        const options=selects[key]
        if(options)return <Field key={key} name={key} value={String(value??'')} onChange={v=>update(key,v)} required={arg.required}><select aria-label={label(key)} value={String(value??'')} onChange={e=>update(key,e.target.value)} required={arg.required} disabled={disabled}><option value="">Chọn {label(key).toLowerCase()}</option>{options.map(x=><option key={x} value={x}>{label(x)}</option>)}</select></Field>
        if((meta.links as Record<string,string>)[key]||key==='price_list')return <RelationField key={key} name={key} kind={key==='price_list'?'Price List':(meta.links as Record<string,string>)[key]} record={record} value={String(value??'')} onChange={v=>update(key,v)} required={arg.required} disabled={disabled}/>
        const dateOnly=['delivery_date','new_due','needed_at'].includes(key)||key==='eta'&&record?.record.source.doctype==='SHD Demand'
        const type=dateOnly?'date':key==='eta'||/(_at|starts_at|ends_at|period_start|period_end|as_of|expires_at|cut_off)$/.test(key)?'datetime-local':['reason','response','scope_text','outcome','evidence','criteria'].includes(key)?'textarea':'text'
        return <Field key={key} name={key} type={type} value={typeof value==='object'?JSON.stringify(value):String(value??'')} onChange={v=>update(key,v)} required={arg.required} disabled={disabled}/>
      })}
      {confirm&&<div className="erp-confirm"><p className="font-medium">Kiểm tra nội dung trước khi ghi nhận</p><p className="mt-2 text-sm">{label(command)}{record?' cho '+record.record.title:''}. Máy chủ sẽ kiểm tra lại quyền, trạng thái và dữ liệu hiện tại.</p><label className="erp-check mt-4"><input type="checkbox" checked={checked} onChange={e=>setChecked(e.target.checked)} required disabled={mutation.busy||mutation.locked}/>Tôi xác nhận đúng hồ sơ và nội dung trên.</label></div>}
      {Boolean(mutation.error)&&<ErrorBox error={mutation.error}/>}
      {validation&&<p role="alert" className="erp-error">{validation}</p>}
      {mutation.locked&&!mutation.busy&&<p role="status" className="text-sm text-slate-400">Có thể quay lại để kiểm tra receipt hoặc đăng nhập lại. Khóa, dấu vân tay nội dung và thời điểm vẫn được giữ; không gửi thao tác khác khi kết quả này chưa rõ.</p>}
      <div className="flex flex-wrap gap-3"><Button type="submit" loading={mutation.busy} disabled={confirm&&!checked}>{mutation.locked?'Gửi lại cùng lượt':confirm?'Xác nhận ghi nhận':'Kiểm tra thao tác'}</Button>{confirm&&!mutation.locked&&<Button variant="outline" onClick={()=>{setConfirm(false);setChecked(false)}}>Sửa nội dung</Button>}</div>
    </form>
  </Modal>
}
function Grid({name,rows,onChange,disabled,record}:{name:string;rows:Values[];onChange:(v:Values[])=>void;disabled:boolean;record?:RecordDetail}){
  const columns=tables[name],set=(index:number,key:string,value:unknown)=>onChange(rows.map((x,i)=>i===index?{...x,[key]:value}:x))
  return <fieldset className="erp-grid-field"><legend>{label(name)}</legend>{rows.map((row,i)=><div className="erp-grid-row" key={i}>{columns.map(c=>c.fieldtype==='Link'?<RelationField key={c.fieldname} name={c.fieldname} title={c.label+' '+(i+1)} kind={c.options||''} record={record} value={String(row[c.fieldname]??'')} onChange={v=>set(i,c.fieldname,v)} required={Boolean(c.reqd)} disabled={disabled}/>:<Field key={c.fieldname} name={c.fieldname} title={c.label+' '+(i+1)} type={c.fieldtype==='Datetime'?'datetime-local':'text'} value={String(row[c.fieldname]??'')} onChange={v=>set(i,c.fieldname,v)} required={Boolean(c.reqd)} disabled={disabled}>{c.fieldtype==='Select'?<select aria-label={c.label+' '+(i+1)} value={String(row[c.fieldname]||c.default||'')} onChange={e=>set(i,c.fieldname,e.target.value)} disabled={disabled}>{(c.options||'').split('\n').map(v=><option key={v} value={v}>{label(v)}</option>)}</select>:undefined}</Field>)}<Button variant="ghost" disabled={disabled} onClick={()=>onChange(rows.filter((_,at)=>at!==i))}>Bỏ dòng {i+1}</Button></div>)}<Button variant="outline" disabled={disabled||rows.length>=200} onClick={()=>onChange([...rows,Object.fromEntries(columns.map(c=>[c.fieldname,c.default??'']))])}>Thêm {label(name).toLowerCase().startsWith('dòng ')?'':'dòng '}{label(name).toLowerCase()}</Button></fieldset>
}
function RelationField({name,title,kind,record,value,onChange,required,disabled}:{name:string;title?:string;kind:string;record?:RecordDetail;value:string;onChange:(v:string)=>void;required?:boolean;disabled:boolean}){
 const id=useId(),{boot}=useSession(),[items,setItems]=useState<{name:string;label:string}[]>([]),[error,setError]=useState<unknown>(),[busy,setBusy]=useState(false)
 const native=['Item','Warehouse','Supplier','Price List'].includes(kind)
 const supported=kind==='Company'||kind==='Customer'||kind.startsWith('SHD ')&&kind!=='SHD Event'||native&&Boolean(record)&&boot.can_ops
 useEffect(()=>{let active=true;setItems([]);setError(undefined);if(!supported||disabled)return;setBusy(true);const timer=setTimeout(()=>{void read('lookup',lookup,{kind,search:value,limit:20,...(native&&record?{reference_doctype:record.record.source.doctype,reference_name:record.record.source.name}:{})}).then(r=>{if(active)setItems(r.data.items)}).catch(e=>{if(active)setError(e)}).finally(()=>{if(active)setBusy(false)})},250);return()=>{active=false;clearTimeout(timer)}},[kind,value,record?.record.source.name,disabled,supported])
 return <div><Field name={name} title={title} value={value} onChange={onChange} required={required} disabled={disabled}><input aria-label={title||label(name)} list={supported?id:undefined} value={value} onChange={e=>onChange(e.target.value)} required={required} disabled={disabled} autoComplete="off"/><datalist id={id}>{items.map(x=><option value={x.name} key={x.name}>{x.label}</option>)}</datalist></Field>{supported&&busy&&!disabled&&<p role="status" className="text-xs text-slate-500">Đang tìm gợi ý…</p>}{Boolean(error)&&!disabled&&<p role="status" className="text-xs text-slate-400">Không tải được gợi ý theo quyền hiện tại. Nhập ID hồ sơ; máy chủ sẽ kiểm tra.</p>}</div>
}
