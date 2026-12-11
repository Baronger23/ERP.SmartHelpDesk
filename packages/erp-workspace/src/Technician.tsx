import {useRef,useState} from 'react'
import {Link,useParams} from 'react-router-dom'
import {Button} from './button'
import {object,record,rows,type Json,type RecordDetail} from '@shd/contracts/staff'
import {read,upload,TenantError} from '@shd/frappe-client/staff'
import {useData,useSession} from './runtime'
import {Title,Panel,Loading,ErrorBox,Empty,Status,Paginator,Field,recordPath,date,label} from './components'
import {CommandForm} from './CommandForm'
import {Value} from './Records'
type FileRef={name:string;file_name:string;file_url:string;file_size:number;attached_to_doctype:string;attached_to_name:string}
type Visit={visit:string;status:string;sequence:number;technician:string;started_at:string;ended_at:string|null;outcome:string;evidence:Json;remaining_loggable_hours:number|null;time_logs:Json[];material_uses:Json[];attachments:FileRef[]}
type Reservation={reservation:string;item:string;item_name:string;warehouse:string;quantity:string;remaining_qty:string;used_qty:string;status:string;expires_at:string;can_consume:boolean}
type Card={work_order:string;scope:string;status:string;technician:string;equipment_code:string;equipment_model:string;site_title:string;customer:string;scheduled_start:string|null;scheduled_end:string|null;restoration_due:string|null;origin_doctype:string;origin_id:string;pm_occurrence_status?:string;material_readiness:{ready:boolean|null;items:Json[]}}
type Execution={work_order:Card;estimate_gate:{has_estimate:boolean;gate_visible?:boolean;status?:string;approved_ready?:boolean;note?:string};workflow_state:Record<string,boolean|string|null>;visits:Visit[];reservations:Reservation[];wo_attachments:FileRef[];inventory_scope_restricted:boolean}
const execution=(v:unknown):Execution=>{const x=object(v);object(x.work_order);object(x.workflow_state);object(x.estimate_gate);if(!Array.isArray(x.visits)||!Array.isArray(x.reservations)||!Array.isArray(x.wo_attachments))throw Error('INVALID_CONTRACT');return x as unknown as Execution}
export default function TechnicianHome(){
 const [offset,setOffset]=useState(0),{data,error,reload}=useData('records',rows,{doctype:'SHD Work Order',offset,limit:20},true)
 return <><Title title="Công việc hiện trường" description="Công việc được phân công cho bạn. Kiểm tra kết nối và trạng thái đồng bộ trước khi gửi."/>
 {error?<ErrorBox error={error} retry={reload}/>:!data?<Loading/>:<Panel title="Công việc của tôi" action={<Button variant="outline" onClick={reload}>Tải lại</Button>}>{!data.data.items.length?<Empty text="Chưa có công việc được giao trong scope hiện tại."/>:<div className="erp-job-grid">{data.data.items.map(x=><Link className="erp-job" key={x.source.name} to={'/work/'+encodeURIComponent(x.source.name)}><Status value={x.status}/><h2>{x.title}</h2><p>{x.source.name}</p><p>{x.customer}</p><p>{x.scheduled_start?date(x.scheduled_start):'Chưa có lịch'}{x.scheduled_end?' → '+date(x.scheduled_end):''}</p><span>Mở công việc →</span></Link>)}</div>}<Paginator offset={offset} hasMore={Boolean(data.page?.has_more)} onPage={setOffset}/></Panel>}
 </>}
export function TechnicianWork(){
 const {name=''}=useParams(),{boot}=useSession(),state=useData('execution',execution,{work_order_id:name}),doc=useData('record',record,{doctype:'SHD Work Order',name})
 const [intent,setIntent]=useState<{command:string;record:RecordDetail;extra?:Record<string,unknown>}>(),[error,setError]=useState<unknown>(),[notice,setNotice]=useState('')
 const uploadState=useUpload()
 if(state.error||doc.error)return <ErrorBox error={state.error||doc.error} retry={()=>{state.reload();doc.reload()}}/>
 if(!state.data||!doc.data)return <Loading/>
 const d=state.data.data,wo=d.work_order,w=d.workflow_state,allowed=boot.commands.map(x=>x.command),active=d.visits.find(v=>v.status==='Started')
 const open=async(command:string,type='SHD Work Order',id=name,extra?:Record<string,unknown>)=>{try{const target=type==='SHD Work Order'?doc.data!.data:(await read('record',record,{doctype:type,name:id})).data;setError(undefined);setIntent({command,record:target,extra})}catch(e){setError(e)}}
 const refresh=()=>{state.reload();doc.reload()}
 const can=(command:string,condition:unknown)=>allowed.includes(command)&&Boolean(condition)
 const gateBlocked=d.estimate_gate.has_estimate&&d.estimate_gate.gate_visible&&!d.estimate_gate.approved_ready
 return <><Link to="/" className="erp-back">← Công việc của tôi</Link><Title title={wo.scope} description={wo.work_order+' · '+wo.site_title} action={<Status value={wo.status}/>}/>
 {notice&&<p role="status" className="erp-success">{notice}</p>}{Boolean(error)&&<ErrorBox error={error}/>}
 <div className="erp-tech-context"><div><span>Thiết bị</span><strong>{wo.equipment_code||'Theo hồ sơ nguồn'}</strong><p>{wo.equipment_model}</p></div><div><span>Lịch</span><strong>{date(wo.scheduled_start||'')}</strong><p>Đến {date(wo.scheduled_end||'')}</p></div><div><span>Khách hàng</span><strong>{wo.customer}</strong><p>Hạn khôi phục: {date(wo.restoration_due||'')}</p></div></div>
 <Panel title="Bước tiếp theo" action={<Button variant="outline" onClick={refresh}>Đồng bộ hồ sơ</Button>}>
 {w.awaiting_customer_acceptance?<p className="erp-callout">Đã hoàn tất kỹ thuật. Đang chờ khách hàng nghiệm thu trên Customer Portal.</p>:w.is_customer_accepted?<p className="erp-callout">Khách đã nghiệm thu. Đơn vị dịch vụ tiếp tục đối soát và đóng yêu cầu theo quyền.</p>:<p className="text-sm text-slate-400 mb-4">{active?'Đang có lượt thực hiện. Ghi bằng chứng, vật tư và kết quả trước khi kết thúc.':'Kiểm tra thiết bị, vật tư và trạng thái phê duyệt trước khi bắt đầu.'}</p>}
 {d.estimate_gate.has_estimate&&<p className="erp-callout mb-4">{d.estimate_gate.gate_visible?'Trạng thái phê duyệt: '+labelGate(d.estimate_gate.status):d.estimate_gate.note||'Gói có dự toán; máy chủ kiểm duyệt trước khi thực hiện.'}</p>}
 <div className="erp-actions">{can('start_visit',w.can_start_visit)&&<Button disabled={wo.material_readiness.ready===false||Boolean(gateBlocked)} onClick={()=>void open('start_visit')}>Bắt đầu lượt thực hiện</Button>}
 {active&&can('finish_visit',w.can_finish_visit)&&<Button onClick={()=>void open('finish_visit','SHD Visit',active.visit)}>Kết thúc lượt thực hiện</Button>}
 {can('restore',w.can_restore)&&<Button onClick={()=>void open('restore')}>Xác nhận hoàn tất kỹ thuật</Button>}
 {wo.origin_doctype==='SHD PM Occurrence'&&wo.pm_occurrence_status==='Scheduled'&&allowed.includes('complete_pm')&&['In progress','Technically complete'].includes(wo.status)&&<Button variant="outline" onClick={()=>void open('complete_pm','SHD PM Occurrence',wo.origin_id)}>Ghi checklist bảo trì</Button>}</div>
 {wo.material_readiness.ready===false&&<p className="text-orbit-warning text-sm mt-4">Vật tư chưa đủ. Liên hệ điều phối/kho, không bắt đầu công việc từ dữ liệu đọc cũ.</p>}</Panel>
 <Panel title="Chuẩn bị vật tư">{d.inventory_scope_restricted?<p>Quyền inventory bị giới hạn; liên hệ điều phối để xác nhận chuẩn bị.</p>:<><Value value={wo.material_readiness.items as Json}/><div className="space-y-4 mt-5">{d.reservations.map(r=><article className="erp-booking" key={r.reservation}><h3>{r.item_name}</h3><p>{r.warehouse} · còn giữ {r.remaining_qty} / {r.quantity} · {label(r.status)}</p><p>Hiệu lực đến: {date(r.expires_at)}</p>{r.can_consume&&active&&allowed.includes('consume')&&<Button className="mt-3" onClick={()=>void open('consume','SHD Reservation',r.reservation,{visit:active.visit})}>Ghi xuất dùng {r.item}</Button>}</article>)}</div></>}</Panel>
 <Panel title="Lượt thực hiện và giờ công">{!d.visits.length?<Empty text="Chưa bắt đầu lượt thực hiện."/>:<div className="space-y-5">{d.visits.map(v=><article className="erp-visit" key={v.visit}><div className="flex flex-wrap justify-between gap-3"><h3>Lượt {v.sequence} · {v.visit}</h3><Status value={v.status}/></div><p>{date(v.started_at)} → {date(v.ended_at||'')}</p>{v.outcome&&<p className="whitespace-pre-wrap">{v.outcome}</p>}{v.evidence&&<Value value={v.evidence}/>}<h4 className="text-sm font-medium mt-4 mb-2">Giờ công đã ghi</h4><Value value={v.time_logs as Json}/>{v.remaining_loggable_hours!==null&&v.remaining_loggable_hours>0&&can('log_time',w.can_log_time)&&<Button className="mt-3" variant="outline" onClick={()=>void open('log_time','SHD Visit',v.visit)}>Ghi giờ công · tối đa còn {v.remaining_loggable_hours} giờ</Button>}<h4 className="text-sm font-medium mt-4 mb-2">Vật tư đã dùng</h4><Value value={v.material_uses as Json}/><Files items={v.attachments}/></article>)}</div>}</Panel>
 <Panel title="Hình ảnh và bằng chứng">{w.can_upload_evidence&&<Uploader state={uploadState} parent={{doctype:active?'SHD Visit':'SHD Work Order',name:active?.visit||name}} reload={refresh}/>}<Files items={d.wo_attachments}/>{!w.can_upload_evidence&&<p className="text-sm text-slate-500">Upload được kiểm theo phân công và trạng thái của lượt/gói. Tài liệu hiện có vẫn dùng quyền native File.</p>}</Panel>
 {intent&&<CommandForm command={intent.command} record={intent.record} extra={intent.extra} onClose={()=>setIntent(undefined)} onSuccess={()=>{setIntent(undefined);setNotice('Đã đồng bộ thao tác với máy chủ.');refresh()}}/>}
 </>}
function labelGate(status?:string){return status==='Approved'?'Đã duyệt':status==='Awaiting approval'?'Chờ khách duyệt':status==='Rejected'?'Khách từ chối':status||'Chưa xác minh'}
function Files({items}:{items:FileRef[]}){
 const [show,setShow]=useState<string>()
 return !items.length?<Empty text="Chưa có tệp ở nguồn này."/>:<ul className="erp-files">{items.map(f=><li key={f.name}><p>{f.file_name} · {Math.ceil(f.file_size/1024)}KB</p>{f.file_url.startsWith('/private/files/')?<><a className="erp-native" href={f.file_url} download={f.file_name}>Tải bằng chứng riêng tư</a>{/\.(png|jpe?g|gif|webp)$/i.test(f.file_name)&&<Button variant="ghost" onClick={()=>setShow(show===f.name?undefined:f.name)}>{show===f.name?'Ẩn ảnh':'Xem ảnh'}</Button>}{show===f.name&&<img className="erp-image" src={f.file_url} alt={f.file_name}/>}</>:<p>Không có đường dẫn private hợp lệ.</p>}</li>)}</ul>
}
function useUpload(){
 const [file,setFile]=useState<File>(),[busy,setBusy]=useState(false),[error,setError]=useState<unknown>(),[ambiguous,setAmbiguous]=useState(false),[checked,setChecked]=useState(false),guard=useRef(false)
 const send=async(parent:{doctype:string;name:string},reload:()=>void)=>{if(!file||guard.current||ambiguous)return;guard.current=true;setBusy(true);setError(undefined);try{await upload(parent,file);setFile(undefined);reload()}catch(e){setError(e);setAmbiguous(!(e instanceof TenantError&&[400,403,417].includes(e.status)))}finally{guard.current=false;setBusy(false)}}
 return{file,setFile,busy,error,ambiguous,setAmbiguous,checked,setChecked,send}
}
function Uploader({parent,reload,state}:{parent:{doctype:string;name:string};reload:()=>void;state:ReturnType<typeof useUpload>}){
 const {file,setFile,busy,error,ambiguous,setAmbiguous,checked,setChecked,send}=state
 return <form className="erp-upload" onSubmit={e=>{e.preventDefault();void send(parent,reload)}}>
 <p className="text-sm">Tệp gắn với {parent.doctype==='SHD Visit'?'lượt thực hiện':'gói công việc'} · {parent.name}. Tối đa 5MB; tệp riêng tư, không lưu offline.</p><p className="text-sm text-slate-400">{parent.doctype==='SHD Visit'?'Bằng chứng của lượt thực hiện dành cho nội bộ, không tự công bố trên cổng khách hàng.':'Bằng chứng gắn với gói công việc chỉ hiển thị cho tài khoản có quyền xem tệp.'}</p><label className="erp-field"><span>Ảnh / tệp bằng chứng</span><input aria-label="Ảnh / tệp bằng chứng" type="file" accept=".jpg,.jpeg,.png,.gif,.webp,.pdf,.txt,.csv" disabled={busy||ambiguous} onChange={e=>setFile(e.target.files?.[0])}/></label>
 {ambiguous&&<div role="status" className="erp-callout"><p>Chưa rõ upload trước đã thành công. Kiểm tra danh sách tệp và tên/dung lượng trước khi chọn gửi lại; upload không có protocol offline/idempotent riêng.</p><Button variant="outline" className="mt-3" onClick={reload}>Tải lại danh sách bằng chứng</Button><label className="erp-check"><input type="checkbox" checked={checked} onChange={e=>setChecked(e.target.checked)}/>Tôi đã đối chiếu danh sách và muốn thực hiện lượt upload mới.</label>{checked&&<Button variant="outline" onClick={()=>{setAmbiguous(false);setChecked(false)}}>Cho phép chọn lại tệp</Button>}</div>}
 {Boolean(error)&&<ErrorBox error={error}/>}<Button type="submit" loading={busy} disabled={!file||ambiguous}>Upload bằng chứng riêng tư</Button>
 </form>
}
