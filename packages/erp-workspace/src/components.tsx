import workspaceLabels from './labels.json'
import {useEffect,useRef,type ReactNode} from 'react'
import {Link} from 'react-router-dom'
import {AlertCircle,Loader2,ArrowUpRight,RefreshCw} from 'lucide-react'
import {Badge,Card,CardBody,buttonVariants} from '@shd/ui'
import {Button} from './button'
import {TenantError} from '@shd/frappe-client/staff'
import {date,decimal} from '@shd/frappe-client/format'
import meta from '@shd/contracts/legacy-ui'
export {date,decimal}
export const label=(key:string)=>((workspaceLabels as Record<string,string>)[key])||(meta.fieldLabels as Record<string,string>)[key]||(meta.statusLabels as Record<string,string>)[key]||(meta.labels as Record<string,string>)[key]||key
export function Title({title,description,action}:{title:string;description?:string;action?:ReactNode}){return <div className="erp-title-row"><div><h1>{title}</h1>{description&&<p>{description}</p>}</div>{action}</div>}
export function Panel({title,children,action}:{title:string;children:ReactNode;action?:ReactNode}){return <Card><CardBody className="p-5 sm:p-6"><div className="flex justify-between items-center gap-3 mb-5"><h2 className="font-semibold text-slate-200">{title}</h2>{action}</div>{children}</CardBody></Card>}
export function Status({value}:{value:string}){return <Badge dot variant={['Completed','Customer accepted','Accepted','Closed','Approved','Active','Fulfilled','Published'].includes(value)?'success':['Cancelled','Revoked','Rejected'].includes(value)?'danger':['Waiting','Awaiting approval','Draft','Planned'].includes(value)?'warning':'neutral'}>{label(value)}</Badge>}
export function Loading(){return <div role="status" className="space-y-4 py-8"><p className="flex gap-2 text-sm text-slate-400"><Loader2 size={18} className="animate-spin"/>Đang tải dữ liệu…</p>{[1,2,3].map(x=><div key={x} className="h-16 animate-pulse rounded-xl bg-orbit-surface2"/>)}</div>}
export function Empty({text='Chưa có hồ sơ trong phạm vi này.'}:{text?:string}){return <div className="py-10 text-center text-sm text-slate-400">{text}</div>}
export function ErrorBox({error,retry}:{error:unknown;retry?:()=>void}){
  let message='Chưa xác nhận được kết quả. Kiểm tra kết nối; lượt gửi lại giữ nguyên khóa và nội dung.'
  if(error instanceof TenantError){
    const known:Record<string,string>={STALE_APPROVAL:'Quyết định mua đã thay đổi. Tải lại nguồn mua và binding trước khi duyệt.',MAKER_CHECKER:'Người lập không được tự duyệt đơn mua này. Cần người duyệt có thẩm quyền khác.',SOURCE_RECONCILED:'Nguồn đã được đối soát. Mở khoản phí hiện có để kiểm tra.',STALE_VERSION:'Hồ sơ đã thay đổi. Tải lại phiên bản hiện tại và kiểm tra trước khi xác nhận lại.',BOOKING_CONFLICT:'Kỹ thuật viên đã có lịch trùng. Kiểm tra lại lịch khả dụng.',MATERIAL_NOT_READY:'Vật tư chưa giữ đủ tới cuối lịch dự kiến. Giải quyết thiếu hụt trước khi phân công.',INSUFFICIENT_STOCK:'Tồn khả dụng không đủ; một công việc khác có thể vừa giữ vật tư.',ESTIMATE_STALE:'Dự toán đã thay đổi hoặc hết hiệu lực. Cần quyết định cho phiên bản hiện tại.',AUTHORITY_REQUIRED:'Thẩm quyền hiện tại không cho phép quyết định này.',PROJECTION_LIMIT:'Hồ sơ vượt giới hạn hiển thị. Thu hẹp bộ lọc hoặc mở chứng từ native để xem đầy đủ.',IDEMPOTENCY_CONFLICT:'Khóa đã gắn với nội dung khác. Tra kết quả lượt trước trước khi gửi lệnh mới.',CONCURRENCY_CONFLICT:'Giao dịch đã rollback do tranh chấp. Gửi lại đúng khóa và nội dung để kiểm tra.',AUTH_FAILED:'Email hoặc mật khẩu chưa đúng.'}
    Object.assign(known,{
      MATERIAL_PLAN_CUSTODY:'Gói đã có lịch sử giữ, chuyển hoặc dùng vật tư. Muốn đổi kế hoạch, hãy yêu cầu điều chỉnh phạm vi công việc có phê duyệt.',
      MATERIAL_PLAN_NOT_PLANNED:'Chỉ khai báo vật tư khi gói còn ở trạng thái Lập kế hoạch, trước khi phân công.',
      MATERIAL_PLAN_ROWS:'Mỗi dòng cần có vật tư, kho và số lượng. Mỗi cặp vật tư và kho chỉ được nhập một lần.',
      MATERIAL_EQUIPMENT_REQUIRED:'Gói chưa có thiết bị. Hãy bổ sung thiết bị cho hồ sơ nguồn trước khi khai báo vật tư.',
      MATERIAL_INCOMPATIBLE:'Chưa có phê duyệt tương thích cho vật tư và model thiết bị. Kiểm tra mục Tài sản → Tương thích vật tư.',
      MATERIAL_WAREHOUSE_INVALID:'Chọn kho đang hoạt động, nhận hàng trực tiếp và thuộc đúng công ty.',
      QUARANTINED_STOCK:'Vật tư ở kho cách ly không được cấp cho ca dịch vụ. Hãy chọn kho đủ điều kiện.',
      MATERIAL_RETURN_REQUIRED:'Còn vật tư chưa dùng đã chuyển sang kho tác nghiệp. Nhờ nhân viên kho mở phiếu giữ, chọn “Trả vật tư chưa dùng” và trả hàng về kho cấp trước khi đóng yêu cầu lại.',
      INVALID_QUANTITY:'Nhập số lượng hợp lệ theo yêu cầu của thao tác.',
      MATERIAL_WORK_COMPLETE:'Gói đã hoàn thành. Kho không thể giữ thêm vật tư cho gói này.',
    })
    Object.assign(known,{AI_DISABLED_FOR_SITE:'AI đang tắt trên doanh nghiệp này.',AI_POLICY_CHANGED:'Policy đã thay đổi. Kiểm tra lại nguồn và tạo lượt hỗ trợ mới.',AI_BUDGET_EXCEEDED:'Đã tới budget AI kỹ thuật trong ngày UTC. Quản trị viên có thể kiểm tra usage.',AI_CONCURRENCY_LIMIT:'Đang có đủ lượt AI chạy đồng thời. Hãy đợi lượt hiện tại hoàn tất.',AI_RATE_LIMIT:'Đã tới giới hạn request trong phút. Hãy thử lại sau.',AI_CIRCUIT_OPEN:'Provider đang tạm ngừng sau nhiều lỗi. Hãy đợi trước khi thử lại.',AI_INPUT_LIMIT:'Nội dung vượt giới hạn AI kỹ thuật.',MODEL_NOT_CONFIGURED:'Provider AI chưa được cấu hình hợp lệ.',MODEL_RATE_LIMIT:'Provider đang giới hạn request.',MODEL_UNAVAILABLE:'Provider chưa phản hồi được. Usage chưa rõ vẫn được giữ chỗ.'})
    message=known[error.code]||(error.status===401?'Phiên đã hết hạn. Đăng nhập lại để tiếp tục.':error.status===403?'Quyền, phạm vi kho hoặc phân công không cho phép thao tác này.':error.status===404?'Không tìm thấy hồ sơ trong phạm vi của bạn.':[400,409,417].includes(error.status)?'Trạng thái hoặc nội dung chưa thỏa điều kiện nghiệp vụ. Kiểm tra hồ sơ và tải lại phiên bản hiện tại.':message)
  }else if(error instanceof Error&&error.message==='INVALID_CONTRACT')message='Dữ liệu trả về chưa đúng định dạng an toàn. Tải lại hoặc liên hệ quản trị viên nếu lỗi tiếp diễn.'
  else if(error instanceof Error&&error.message==='PENDING_INTENT')message='Còn lượt gửi chưa xác nhận. Kiểm tra kết quả hoặc nhập lại đúng nội dung để gửi lại cùng khóa.'
  return <div role="alert" className="erp-error"><p><AlertCircle size={18}/>{message}</p>{retry&&<Button variant="outline" className="mt-3" onClick={retry} icon={<RefreshCw size={14}/>}>Thử lại</Button>}</div>
}
export function Field({name,title,type='text',value,onChange,required=false,disabled=false,readOnly=false,children}:{name:string;title?:string;type?:string;value:string;onChange:(v:string)=>void;required?:boolean;disabled?:boolean;readOnly?:boolean;children?:ReactNode}){
  return <label className="erp-field"><span>{title||label(name)}{required?' *':''}</span>{children||(type==='textarea'?<textarea aria-label={title||label(name)} value={value} onChange={e=>onChange(e.target.value)} required={required} disabled={disabled} readOnly={readOnly}/>:<input aria-label={title||label(name)} type={type} value={value} onInput={['date','datetime-local'].includes(type)?e=>onChange(e.currentTarget.value):undefined} onChange={e=>onChange(e.target.value)} required={required} disabled={disabled} readOnly={readOnly}/>)}</label>
}
export function Modal({title,children,busy,onClose}:{title:string;children:ReactNode;busy:boolean;onClose:()=>void}){
  const ref=useRef<HTMLDialogElement>(null),previous=useRef<Element|null>(null)
  useEffect(()=>{previous.current=document.activeElement;ref.current!.showModal();return()=>{ref.current?.close();(previous.current as HTMLElement)?.focus?.()}},[])
  return <dialog ref={ref} className="erp-modal" aria-labelledby="erp-modal-title" onCancel={e=>{e.preventDefault();if(!busy)onClose()}}><header><h2 id="erp-modal-title">{title}</h2></header>{children}<Button variant="ghost" className="mt-4" disabled={busy} onClick={onClose}>Quay lại</Button></dialog>
}
export function NativeLink({doctype,name,children}:{doctype:string;name?:string;children?:ReactNode}){const path='/desk/'+doctype.toLowerCase().replaceAll(' ','-')+(name?'/'+encodeURIComponent(name):'');return <a className="erp-native" href={path} target="_blank" rel="noreferrer">{children||'Mở trong ERPNext Desk'}<ArrowUpRight size={14}/></a>}
export const recordPath=(dt:string,name?:string)=>'/records/'+encodeURIComponent(dt)+(name?'/'+encodeURIComponent(name):'')
export function ActionLink({to,children}:{to:string;children:ReactNode}){return <Link to={to} className={buttonVariants({variant:'primary',size:'md'})}>{children}</Link>}
export function Paginator({offset,hasMore,onPage,limit=20}:{offset:number;hasMore:boolean;onPage:(n:number)=>void;limit?:number}){return <div className="erp-pages"><Button variant="outline" disabled={!offset} onClick={()=>onPage(Math.max(0,offset-limit))}>Trang trước</Button><span>Trang {Math.floor(offset/limit)+1}</span><Button variant="outline" disabled={!hasMore} onClick={()=>onPage(offset+limit)}>Trang tiếp</Button></div>}
