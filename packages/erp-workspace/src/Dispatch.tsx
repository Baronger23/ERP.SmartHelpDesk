import {useState} from 'react'
import {Link} from 'react-router-dom'
import {Button} from './button'
import {object,record,type RecordDetail} from '@shd/contracts/staff'
import {read} from '@shd/frappe-client/staff'
import {useData,useSession} from './runtime'
import {Title,Panel,Loading,ErrorBox,Empty,Status,Field,date,recordPath} from './components'
import {CommandForm} from './CommandForm'
type Card={work_order:string;scope:string;status:string;technician:string|null;scheduled_start:string|null;scheduled_end:string|null;revision:number;material_readiness?:{ready:boolean|null}}
type Tech={user:string;full_name:string;skills:string[];available_from:string;available_until:string}
type Candidate={technician:string;full_name:string;eligible:boolean;reasons:string[];skills:string[];has_conflict:boolean}
const day=(zone:string)=>new Date().toLocaleDateString('en-CA',{timeZone:zone})
export default function Dispatch(){
 const {boot,mode}=useSession(),[from,setFrom]=useState(()=>day(boot.timezone)),[to,setTo]=useState(()=>day(boot.timezone)),[window,setWindow]=useState({start_date:from,end_date:to}),[selected,setSelected]=useState<RecordDetail>(),[error,setError]=useState<unknown>(),[assign,setAssign]=useState<Record<string,unknown>>()
 const {data,error:readError,reload}=useData('dispatch',object,{...window,...(mode==='technician'?{technician:boot.user}:{})})
 const bookings=(data?.data.bookings||[]) as Card[],backlog=(data?.data.unassigned_work_orders||[]) as Card[],techs=(data?.data.technicians||[]) as Tech[]
 const open=async(id:string)=>{try{setSelected((await read('record',record,{doctype:'SHD Work Order',name:id})).data);setError(undefined)}catch(e){setError(e)}}
 return <><Title title={mode==='technician'?'Lịch của tôi':'Trung tâm điều phối'} description={'Lịch theo giờ doanh nghiệp '+boot.timezone+'. Kiểm tra kỹ năng, thời gian khả dụng, vật tư và lịch trùng trước khi xác nhận.'}/>
 <form className="erp-filter-row" onSubmit={e=>{e.preventDefault();setWindow({start_date:from,end_date:to})}}><Field name="from" title="Từ ngày" type="date" value={from} onChange={setFrom}/><Field name="to" title="Đến ngày" type="date" value={to} onChange={setTo}/><Button type="submit">Xem lịch</Button><Button variant="outline" onClick={reload}>Tải lại lịch</Button></form>
 {Boolean(error)&&<ErrorBox error={error}/>}
 {readError?<ErrorBox error={readError} retry={reload}/>:!data?<Loading/>:<>
 <div className="erp-two-columns"><Panel title="Lịch đã phân công">{!bookings.length?<Empty text="Chưa có lịch trong khoảng ngày này."/>:<div className="erp-record-list">{bookings.map(x=><article key={x.work_order} className="erp-booking"><div><Link to={mode==='technician'?'/work/'+encodeURIComponent(x.work_order):recordPath('SHD Work Order',x.work_order)}>{x.scope}</Link><Status value={x.status}/></div><p>{x.technician}</p><p>{date(x.scheduled_start||'')} → {date(x.scheduled_end||'')}</p>{mode==='operations'&&['Planned','Assigned'].includes(x.status)&&boot.commands.some(x=>x.command==='assign')&&<Button variant="outline" onClick={()=>void open(x.work_order)}>Kiểm tra hoặc đổi lịch</Button>}</article>)}</div>}</Panel>
 <Panel title="Gói chờ phân công">{!backlog.length?<Empty/>:backlog.map(x=><article className="erp-booking" key={x.work_order}><Link to={recordPath('SHD Work Order',x.work_order)}>{x.scope}</Link><p>{x.work_order} · <Status value={x.status}/></p><p>{x.material_readiness?.ready===true?'Vật tư sẵn sàng theo quan sát hiện tại':x.material_readiness?.ready===false?'Vật tư chưa sẵn sàng':'Cần kiểm tra vật tư'}</p>{mode==='operations'&&boot.commands.some(x=>x.command==='assign')&&<Button onClick={()=>void open(x.work_order)}>Kiểm tra ứng viên</Button>}</article>)}</Panel></div>
 <Panel title="Kỹ thuật viên và khả dụng">{!techs.length?<Empty/>:<div className="erp-tech-roster">{techs.map(t=><article key={t.user}><h3>{t.full_name}</h3><p>{t.user}</p><div className="flex flex-wrap gap-2 my-3">{t.skills.map(s=><span className="erp-tag" key={s}>{s}</span>)}</div><p>{date(t.available_from)} → {date(t.available_until)}</p></article>)}</div>}</Panel></>}
 {selected&&!assign&&<Candidates detail={selected} onClose={()=>setSelected(undefined)} onChoose={setAssign}/>}
 {selected&&assign&&<CommandForm command="assign" record={selected} extra={assign} onClose={()=>{setAssign(undefined);setSelected(undefined)}} onSuccess={()=>{setAssign(undefined);setSelected(undefined);reload()}}/>}
 </>
}
function Candidates({detail,onChoose,onClose}:{detail:RecordDetail;onChoose:(v:Record<string,unknown>)=>void;onClose:()=>void}){
 const [start,setStart]=useState(''),[end,setEnd]=useState(''),[skill,setSkill]=useState(''),[filter,setFilter]=useState<Record<string,unknown>>(),[error,setError]=useState<unknown>(),[data,setData]=useState<{candidates:Candidate[];material_readiness?:unknown}>(),[busy,setBusy]=useState(false)
 return <Panel title={'Kiểm tra lịch · '+detail.record.title} action={<Button variant="ghost" onClick={onClose}>Đóng kiểm tra</Button>}>
 <form className="erp-filter-row" onSubmit={async e=>{e.preventDefault();setBusy(true);setError(undefined);const payload={work_order_id:detail.record.source.name,starts_at:start,ends_at:end,required_skill:skill};try{const v=await read('candidates',object,payload);setData(v.data as typeof data);setFilter(payload)}catch(e){setError(e)}finally{setBusy(false)}}}><Field name="starts_at" type="datetime-local" value={start} onChange={setStart} required/><Field name="ends_at" type="datetime-local" value={end} onChange={setEnd} required/><Field name="required_skill" value={skill} onChange={setSkill} required/><Button type="submit" loading={busy}>Kiểm tra lịch và vật tư</Button></form>
 {Boolean(error)&&<ErrorBox error={error}/>}
 {data&&<div className="erp-tech-roster">{data.candidates.map(t=><article key={t.technician}><h3>{t.full_name}</h3><p>{t.technician}</p><p>{t.skills.join(' · ')}</p>{t.reasons.map(r=><p className="text-orbit-warning mt-2" key={r}>{r}</p>)}<Button className="mt-4" disabled={!t.eligible||JSON.stringify(filter)!==JSON.stringify({work_order_id:detail.record.source.name,starts_at:start,ends_at:end,required_skill:skill})} onClick={()=>onChoose({...filter,technician:t.technician,expected_revision:detail.record.source.revision})}>Chọn kỹ thuật viên</Button></article>)}</div>}
 <p className="text-xs text-slate-500 mt-4">Kết quả này là tư vấn tại thời điểm đọc. Command assign khóa và kiểm lại lịch, eligibility, revision và vật tư khi ghi.</p>
 </Panel>
}
