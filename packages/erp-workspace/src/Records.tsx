import {useState} from 'react'
import {Link,useNavigate,useParams,useSearchParams} from 'react-router-dom'
import {Button} from './button'
import {record,rows,object,type RecordDetail,type Json} from '@shd/contracts/staff'
import {actionsFor} from './action-model'
export {actionsFor} from './action-model'
import {useData,useSession} from './runtime'
import {CommandForm,valuesOf} from './CommandForm'
import {Title,Panel,Loading,ErrorBox,Empty,Status,Field,Paginator,NativeLink,recordPath,label,date,decimal} from './components'

export const titles:Record<string,string>={'SHD Work Source':'Nguồn công việc','SHD Entitlement':'Quyền lợi dịch vụ','SHD Visit':'Lượt thực hiện','SHD Supply Allocation':'Phân bổ nguồn mua','Purchase Order':'Đơn mua hàng','Purchase Receipt':'Phiếu nhập mua','Material Request':'Yêu cầu vật tư','SHD Request':'Yêu cầu dịch vụ','SHD Incident':'Sự cố','SHD Work Order':'Gói công việc','SHD Wait Interval':'Khoảng chờ','Customer':'Khách hàng','SHD Site':'Địa điểm','SHD Equipment':'Thiết bị','SHD Agreement':'Hợp đồng','SHD PM Plan':'Kế hoạch bảo trì','SHD PM Occurrence':'Kỳ bảo trì','SHD Finding':'Bất thường','SHD Reservation':'Giữ chỗ vật tư','SHD Material Use':'Vật tư đã dùng','SHD Time Log':'Giờ công','SHD Demand':'Nhu cầu vật tư','SHD Demand Supply':'Nguồn mua','SHD Charge':'Đối soát khoản phí','SHD Estimate':'Dự toán','SHD Knowledge':'Tri thức dịch vụ','SHD Access Grant':'Phạm vi truy cập','SHD Contact Authority':'Thẩm quyền khách hàng','SHD Technician':'Hồ sơ kỹ thuật viên','SHD Stock Review':'Duyệt kiểm kê'}
export function Records({type}:{type?:string}){
  const params=useParams(),dt=type||params.doctype||'SHD Request',[query,setQuery]=useSearchParams(),page=Math.max(1,Math.min(5001,Number(query.get('page'))||1)),offset=(page-1)*20
  const [search,setSearch]=useState(''),[filter,setFilter]=useState(''),[status,setStatus]=useState('')
  const payload={doctype:dt,offset,limit:20,search:filter,filters:status?{status}:{}}
  const {data,error,reload}=useData('records',rows,payload,true)
  return <><Title title={titles[dt]||dt.replace('SHD ','')} description="Dữ liệu hiện hành trong phạm vi được cấp. Mỗi thao tác ghi đi qua workflow và kiểm tra lại tại máy chủ." action={<NativeLink doctype={dt}>Quản lý trong Desk</NativeLink>}/>
    <form className="erp-filter-row" onSubmit={e=>{e.preventDefault();setFilter(search);setQuery({page:'1'})}}><Field name="search" title="Tìm hồ sơ" value={search} onChange={setSearch}/><Field name="status" title="Trạng thái" value={status} onChange={v=>{setStatus(v);setQuery({page:'1'})}}/><Button type="submit">Áp dụng</Button><Button variant="outline" onClick={reload}>Tải lại</Button></form>
    {error?<ErrorBox error={error} retry={reload}/>:!data?<Loading/>:<Panel title={titles[dt]||'Hồ sơ'}>{!data.data.items.length?<Empty/>:<div className="erp-record-list">{data.data.items.map(x=><Link key={x.source.name} to={recordPath(dt,x.source.name)} className="erp-record-row"><div><h2>{x.title}</h2><p>{x.source.name} · {x.customer||x.company}</p>{x.scheduled_start&&<p>{date(x.scheduled_start)} → {date(x.scheduled_end||'')}</p>}</div><Status value={x.status} doctype={dt}/></Link>)}</div>}<Paginator offset={offset} hasMore={Boolean(data.page?.has_more)} onPage={n=>setQuery({page:String(n/20+1)})}/></Panel>}
  </>
}
export function RecordPage(){
  const {doctype:dt='',name=''}=useParams(),{boot}=useSession(),navigate=useNavigate(),[command,setCommand]=useState<string>(),[notice,setNotice]=useState('')
  const {data,error,reload}=useData('record',record,{doctype:dt,name})
  if(error)return <ErrorBox error={error} retry={reload}/>
  if(!data)return <Loading/>
  const detail=data.data,fields=valuesOf(detail),actions=actionsFor(detail,boot.commands.map(c=>c.command),boot.roles)
  const fallback=dt==='SHD Work Order'&&boot.can_tech?'/tech/work/'+encodeURIComponent(name):undefined
  return <><Link to={recordPath(dt)} className="erp-back">← {titles[dt]||dt}</Link>
    <Title title={detail.record.title} description={(titles[dt]||dt)+' · '+name} action={<NativeLink doctype={dt} name={name}/>}/>
    {notice&&<div role="status" className="erp-success">{notice}</div>}
    {dt==='SHD Work Order'&&<div className="erp-links mb-6">{boot.capabilities.includes('inventory')&&<Link to={'/inventory?work_order='+encodeURIComponent(name)}>Chuẩn bị vật tư cho gói →</Link>}{boot.capabilities.includes('finance')&&<Link to={'/finance?work_order='+encodeURIComponent(name)}>Đối soát và chứng từ của gói →</Link>}</div>}
    <div className="erp-detail-columns"><div className="space-y-6"><Panel title="Hồ sơ hiện tại" action={<Status value={detail.record.status} doctype={dt}/>}>
      <dl className="erp-facts">{detail.fields.filter(f=>!['binding_hash','source_key','version_key','status'].includes(f.fieldname)).map(f=><div key={f.fieldname}><dt>{label(f.fieldname)}</dt><dd><Value value={f.value??null} kind={enumFields.has(f.fieldname)?'Select':f.fieldtype}/></dd></div>)}</dl>
    </Panel>
    <Panel title="Thao tác tiếp theo">{!actions.length?<Empty text="Hiện không có thao tác ghi phù hợp với trạng thái và quyền của bạn."/>:<div className="erp-actions">{actions.map(x=><Button key={x} variant={x==='revoke'?'outline':'primary'} onClick={()=>setCommand(x)}>{label(x)}</Button>)}</div>}{fallback&&<a href={fallback} className="erp-native mt-5">Mở hồ sơ thực hiện cho kỹ thuật viên</a>}<p className="text-xs text-slate-500 mt-4">Quyền thao tác, revision, thẩm quyền, lịch và tồn được kiểm lại ở máy chủ. Ghi nhận chờ hoặc hoàn tất kỹ thuật không đồng nghĩa khách đã nghiệm thu.</p></Panel>
    <Panel title="Hồ sơ liên quan">{!detail.related.length?<Empty text="Chưa có hồ sơ liên quan được phép xem."/>:<div className="erp-related">{detail.related.map(x=><div key={x.doctype+x.name}><span>{titles[x.doctype]||x.label}</span>{x.doctype.startsWith('SHD ')||x.doctype==='Customer'?<Link to={recordPath(x.doctype,x.name)}>{x.name}</Link>:<NativeLink doctype={x.doctype} name={x.name}>{x.name}</NativeLink>}</div>)}</div>}</Panel>
    </div><aside className="space-y-6"><Panel title="Cập nhật hồ sơ"><Button variant="outline" onClick={reload}>Tải lại hồ sơ</Button><p className="text-xs text-slate-400 mt-4">Lần sửa: {date(detail.record.source.modified)}</p></Panel><Timeline type={dt} name={name}/>{Boolean(fields.work_order)&&<Link className="erp-native" to={recordPath('SHD Work Order',String(fields.work_order))}>Về gói công việc nguồn</Link>}</aside></div>
    {command&&<CommandForm command={command} record={detail} onClose={()=>setCommand(undefined)} onSuccess={v=>{setCommand(undefined);setNotice('Đã ghi nhận từ máy chủ.');reload();if(v&&typeof v==='object'&&'doctype'in v&&'name'in v&&typeof v.doctype==='string'&&typeof v.name==='string'){if(v.doctype.startsWith('SHD '))navigate(recordPath(v.doctype,v.name));else if(v.doctype==='Sales Invoice')setNotice('Hóa đơn nháp đã tạo. Mở workspace tài chính hoặc Desk để kiểm tra và submit.')}}}/>}
  </>
}
export function Timeline({type,name}:{type:string;name:string}){
  const [offset,setOffset]=useState(0),{data,error,reload}=useData('timeline',object,{doctype:type,name,offset,limit:20},true)
  const items=(data?.data.items||[]) as {name:string;event_type:string;occurred_at:string;aggregate_version:number}[]
  return <Panel title="Lịch sử thực tế">{error?<ErrorBox error={error} retry={reload}/>:!data?<Loading/>:!items.length?<Empty text="Chưa có sự kiện cho hồ sơ này."/>:<><ol className="erp-timeline">{items.map(x=><li key={x.name}><p>{eventLabel(x.event_type)}</p><time dateTime={x.occurred_at}>{date(x.occurred_at)}</time><details><summary>Tham chiếu sự kiện</summary><p className="break-all text-xs">{x.name} · phiên bản {x.aggregate_version} · {x.event_type}</p></details></li>)}</ol><Paginator offset={offset} hasMore={Boolean(data.page?.has_more)} onPage={setOffset}/></>}</Panel>
}
export function eventLabel(v:string){return ({Created:'Tạo hồ sơ',RequestTriaged:'Phân loại yêu cầu',RequestAcknowledged:'Phản hồi khách',WorkOrderAssigned:'Phân công kỹ thuật viên',VisitStarted:'Bắt đầu thực hiện',VisitCompleted:'Hoàn tất lượt thực hiện',WorkOrderRestored:'Hoàn tất kỹ thuật',CustomerAcceptanceRecorded:'Khách nghiệm thu',ServiceRequestClosed:'Đóng yêu cầu',EstimateProposed:'Công bố dự toán',EstimateApproved:'Khách duyệt dự toán',EstimateRejected:'Khách từ chối dự toán',ReservationConsumed:'Xuất dùng vật tư',IncidentRestorationProjected:'Cập nhật tiến độ tổng hợp'} as Record<string,string>)[v]||(label(v)!==v?label(v):'Cập nhật hồ sơ')}
const enumFields=new Set(['status','priority','service_type','source_type','unit','readiness_status'])
const metadataFields=new Set(['source','doctype','revision','modified','binding_hash','source_key','version_key','native_modified'])
export function Value({value,kind}:{value:Json;kind?:string}){
  if(value===null)return <span>—</span>
  if(kind==='Select'&&typeof value==='string')return <span>{label(value)}</span>
  if(['Datetime','Date'].includes(kind||'')&&typeof value==='string')return <span>{kind==='Date'?value:date(value)}</span>
  if(['Currency','Float','Percent'].includes(kind||'')&&(typeof value==='string'||typeof value==='number'))return <span>{decimal(String(value))}</span>
  if(kind==='Check')return <span>{Number(value)?'Có':'Không'}</span>
  if(typeof value==='boolean')return <span>{value?'Có':'Không'}</span>
  if(Array.isArray(value)){
    if(!value.length)return <span>Chưa có dòng</span>
    const objects=value.filter(x=>x&&typeof x==='object'&&!Array.isArray(x)) as Record<string,Json>[]
    if(objects.length===value.length){const keys=[...new Set(objects.flatMap(Object.keys))].filter(k=>!metadataFields.has(k));return <div className="erp-table-scroll"><table className="erp-table"><thead><tr>{keys.map(k=><th key={k}>{label(k)}</th>)}</tr></thead><tbody>{objects.map((x,i)=><tr key={i}>{keys.map(k=><td key={k}><Value value={x[k]??null} kind={enumFields.has(k)?'Select':undefined}/></td>)}</tr>)}</tbody></table></div>}
    return <ul className="space-y-2">{value.map((v,i)=><li key={i}><Value value={v}/></li>)}</ul>
  }
  if(typeof value==='object')return <dl className="erp-object">{Object.entries(value).filter(([k])=>!metadataFields.has(k)).map(([k,v])=><div key={k}><dt>{label(k)}</dt><dd><Value value={v} kind={enumFields.has(k)?'Select':undefined}/></dd></div>)}</dl>
  return <span className="whitespace-pre-wrap break-words">{String(value)}</span>
}
