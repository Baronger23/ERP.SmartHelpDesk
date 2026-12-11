import {Link} from 'react-router-dom'
import {ResponsiveContainer,BarChart,Bar,XAxis,YAxis,Tooltip} from 'recharts'
import {summary,object} from '@shd/contracts/staff'
import {useData,useSession} from './runtime'
import {Title,Panel,Loading,ErrorBox,Empty,recordPath,label,date,Paginator} from './components'
import {useState} from 'react'
export default function Overview(){
 const {boot}=useSession(),{data,error,reload}=useData('dashboard',summary)
 return <><Title title="Tổng quan tác nghiệp" description="Chỉ số từ hồ sơ được phép đọc tại giờ máy chủ. Điều phối, vật tư, tài chính và tri thức dùng cùng backend với Desk." action={<Link className="erp-native" to="/service">Mở hàng đợi dịch vụ →</Link>}/>
 {error?<ErrorBox error={error} retry={reload}/>:!data?<Loading/>:<>
 <div className="erp-metrics">{data.data.metrics.map(m=><Link to={recordPath(m.doctype)} key={m.key} className="erp-metric"><span>{m.label}</span><strong>{m.value}</strong><p>{m.definition}</p></Link>)}</div>
 <div className="erp-two-columns"><Panel title="Trạng thái gói công việc">{!data.data.work_status.length?<Empty/>:<div className="h-72"><ResponsiveContainer width="100%" height="100%"><BarChart data={data.data.work_status.map(x=>({...x,title:label(x.status)}))} margin={{left:0,right:20,bottom:32}}><XAxis dataKey="title" tick={{fontSize:11}} interval={0} angle={-15}/><YAxis allowDecimals={false}/><Tooltip/><Bar dataKey="total" name="Gói công việc" fill="var(--color-orbit-primary)" radius={[6,6,0,0]}/></BarChart></ResponsiveContainer></div>}<p className="text-xs text-slate-500 mt-4">Số lượng theo trạng thái hiện hành; gồm cả gói đã kết thúc, trong scope được cấp.</p></Panel>
 <Panel title="Điểm vào công việc"><div className="erp-links">{[['service','Hàng đợi yêu cầu và SLA'],['dispatch','Lịch điều phối'],['inventory','Vật tư và giữ chỗ'],['procurement','Mua hàng và mua bù'],['finance','Đối soát, hóa đơn và thanh toán'],['kpi','KPI theo kỳ'],['knowledge','Tri thức được duyệt']].filter(([key])=>boot.capabilities.includes(key)).map(([key,text])=><Link key={key} to={key==='kpi'?'/reports':'/'+key}>{text}<span>→</span></Link>)}</div></Panel></div></>}
 {boot.capabilities.includes('service')&&<Attention/>}
 </>
}
export function Attention(){
 const [offset,setOffset]=useState(0),{data,error,reload}=useData('attention',object,{offset,limit:20},true),items=(data?.data.items||[]) as {source:{doctype:string;name:string};kind:string;due_kind:string;attention:string;due_at:string|null}[]
 const names:Record<string,string>={RESPONSE:'Phản hồi',RESTORATION:'Khôi phục',PM_ORIGINAL:'Hạn bảo trì gốc',FINDING:'Bất thường',OVERDUE:'Quá hạn',DUE_SOON:'Sắp đến hạn',WAITING:'Đang chờ',MISSING_DATA:'Thiếu dữ liệu'}
 return <Panel title="Cần theo dõi" action={<Link to="/service">Hàng đợi dịch vụ →</Link>}>{error?<ErrorBox error={error} retry={reload}/>:!data?<Loading/>:!items.length?<Empty text="Chưa có mục cần theo dõi trong scope hiện tại."/>:<><div className="erp-record-list">{items.map(x=><div className="erp-record-row" key={x.source.name+x.due_kind}><div><Link to={recordPath(x.source.doctype,x.source.name)}>{x.source.doctype.replace('SHD ','')} · {x.source.name}</Link><p>{names[x.due_kind]||x.due_kind} · {names[x.attention]||x.attention} · {date(x.due_at||'')}</p></div></div>)}</div><Paginator offset={offset} hasMore={Boolean(data.page?.has_more)} onPage={setOffset}/></>}<p className="text-xs text-slate-500 mt-4">20 nghĩa vụ mỗi trang theo IC-06; một hồ sơ có thể có nhiều nghĩa vụ.</p></Panel>
}
