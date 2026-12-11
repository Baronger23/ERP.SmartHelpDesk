import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button } from '@shd/ui'
import { equipment, sites } from '@shd/contracts'
import { useQuery } from '../lib/query'
import { useSession } from '../lib/session'
import { Confirm, Empty, ErrorBox, Heading, Loading, Pagination, Panel } from '../components/common'
import { useCommand } from './useCommand'
export default function CreateRequest(){
  const {boot}=useSession(),maxLength=boot.subject_max_length||140
  const [offset,setOffset]=useState(0),catalog=useQuery('catalog',sites,{kind:'sites',offset,limit:50},true),[site,setSite]=useState(''),[selected,setSelected]=useState(''),[subject,setSubject]=useState(''),[draft,setDraft]=useState<Record<string,unknown>>(),command=useCommand(),navigate=useNavigate()
  useEffect(()=>{if(catalog.data){setSite(catalog.data.data.items[0]?.name||'');setSelected('')}},[catalog.data])
  return <><Link to="/requests" className="portal-back">← Yêu cầu dịch vụ</Link><Heading title="Tạo yêu cầu dịch vụ" description="Mô tả hiện tượng bạn gặp phải. Đơn vị bảo trì sẽ xác nhận phạm vi và cam kết phục vụ sau khi tiếp nhận."/>{catalog.error?<ErrorBox error={catalog.error} retry={catalog.reload}/>:!catalog.data?<Loading/>:!catalog.data.data.items.length?<Empty text="Chưa có địa điểm được cấp quyền. Liên hệ đơn vị bảo trì."/>:<Panel title="Thông tin yêu cầu"><form className="space-y-6 max-w-2xl" onSubmit={e=>{e.preventDefault();const chosen=catalog.data!.data.items.find(s=>s.name===site);if(chosen&&selected&&subject.trim())setDraft({company:chosen.company,customer:chosen.customer,site,equipment:selected,subject:subject.trim()})}}>
    <div><label className="portal-label" htmlFor="intake-site">Địa điểm</label><select id="intake-site" className="portal-input" value={site} required disabled={command.locked} onChange={e=>{setSite(e.target.value);setSelected('')}}>{catalog.data.data.items.map(s=><option key={s.name} value={s.name}>{s.title}</option>)}</select><Pagination page={catalog.data.page} onPage={setOffset}/></div>
    {site&&<EquipmentSelector key={site} site={site} selected={selected} onSelect={setSelected} locked={command.locked}/>}
    <div><label className="portal-label" htmlFor="intake-subject">Hiện tượng / nội dung cần hỗ trợ</label><textarea id="intake-subject" className="portal-input min-h-32" required maxLength={maxLength} value={subject} disabled={command.locked} onChange={e=>setSubject(e.target.value)} aria-describedby="subject-hint"/><p id="subject-hint" className="text-xs text-slate-500 mt-2">Tối đa {maxLength} ký tự. Không đưa mật khẩu hoặc thông tin nhạy cảm vào yêu cầu.</p></div>
    <Button type="submit" disabled={!selected||!subject.trim()||command.busy}>Kiểm tra và gửi yêu cầu</Button>
  </form></Panel>}
  {draft&&<Confirm title="Gửi yêu cầu bảo trì?" busy={command.busy} onClose={()=>{if(!command.locked)setDraft(undefined)}}><p className="text-sm text-slate-300 leading-relaxed break-words mb-5">{String(draft.subject)}</p><p className="text-xs text-slate-400 mb-5">Yêu cầu sẽ được gửi đến đơn vị bảo trì cho thiết bị đã chọn.</p>{Boolean(command.error)&&<ErrorBox error={command.error}/>}<Button className="mt-4" loading={command.busy} onClick={async()=>{const result=await command.run('receive_request',draft,'intake');if(result)navigate('/requests/'+encodeURIComponent(result.name),{replace:true})}}>{command.locked?'Gửi lại cùng lượt yêu cầu':'Xác nhận gửi'}</Button></Confirm>}
  </>
}
function EquipmentSelector({site,selected,onSelect,locked}:{site:string;selected:string;onSelect:(v:string)=>void;locked:boolean}){
  const [offset,setOffset]=useState(0),{data,error,reload}=useQuery('catalog',equipment,{kind:'equipment',site,offset,limit:50},true)
  useEffect(()=>{if(data)onSelect(data.data.items[0]?.name||'')},[data,onSelect])
  return error?<ErrorBox error={error} retry={reload}/>:!data?<Loading/>:<div><label htmlFor="intake-equipment" className="portal-label">Thiết bị</label>{data.data.items.length?<select id="intake-equipment" className="portal-input" value={selected} required disabled={locked} onChange={e=>onSelect(e.target.value)}>{data.data.items.map(eq=><option key={eq.name} value={eq.name}>{eq.equipment_code} · {eq.model}</option>)}</select>:<Empty text="Chưa có thiết bị được cấp quyền tại địa điểm này."/>}<Pagination page={data.page} onPage={setOffset}/></div>
}
