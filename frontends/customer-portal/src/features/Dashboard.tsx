import { Link } from 'react-router-dom'
import { ArrowRight, ClipboardList, FileCheck2, Plus, Wrench } from 'lucide-react'
import { Button, Card, CardBody } from '@shd/ui'
import { dashboard } from '@shd/contracts'
import { useQuery } from '../lib/query'
import { useSession } from '../lib/session'
import { ActionLink, ErrorBox, Heading, Loading, RequestCards } from '../components/common'
export default function Dashboard(){
  const {boot}=useSession(),{data,error,reload}=useQuery('dashboard',dashboard)
  const totals=data?.data.counts||[],sum=(statuses:string[])=>totals.filter(r=>statuses.includes(r.status)).reduce((n,r)=>n+r.total,0)
  return <><Heading title={'Xin chào, '+(boot.full_name||'bạn')} description="Theo dõi dịch vụ và những việc cần phản hồi tại các địa điểm bạn được cấp quyền." action={<ActionLink to="/requests/new"><Plus size={16}/>Tạo yêu cầu</ActionLink>}/>{error?<ErrorBox error={error} retry={reload}/>:!data?<Loading/>:<>
    <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-7">{[
      ['Đang tiếp nhận & xử lý',sum(['Received','Ready','Active']),ClipboardList,'/requests'],
      ['Dự toán chờ quyết định',data.data.awaiting_estimates,FileCheck2,'/requests'],
      ['Đã khôi phục',sum(['Restored']),Wrench,'/requests'],
      ['Đã nghiệm thu & đóng',sum(['Accepted','Closed']),FileCheck2,'/history'],
    ].map(([label,total,Icon,path])=>{const Symbol=Icon as typeof ClipboardList;return <Link key={String(label)} to={String(path)}><Card className="h-full hover:border-orbit-primary/50"><CardBody className="p-5"><div className="flex justify-between gap-3"><p className="text-xs text-slate-400 leading-relaxed">{String(label)}</p><Symbol size={18} className="text-orbit-primary-light shrink-0"/></div><p className="text-3xl font-semibold text-slate-100 mt-4">{String(total)}</p></CardBody></Card></Link>})}</div>
    <p className="text-xs text-slate-500 mb-6">Chỉ số chỉ gồm hồ sơ trong phạm vi xem. Khả năng duyệt hoặc nghiệm thu được kiểm tra riêng tại từng hồ sơ.</p>
    <Card><CardBody className="p-0"><div className="flex items-center justify-between px-5 py-5 border-b border-orbit-border"><h2 className="font-semibold text-slate-200">Yêu cầu gần đây</h2><Link className="text-sm text-orbit-primary-light inline-flex items-center gap-2" to="/requests">Xem tất cả<ArrowRight size={14}/></Link></div><RequestCards items={data.data.recent}/></CardBody></Card>
    <div className="mt-6 rounded-xl border border-orbit-border p-5 bg-orbit-surface2"><h2 className="text-sm font-semibold text-slate-200">Cần hỗ trợ thiết bị?</h2><p className="text-sm text-slate-400 mt-2">Chọn đúng địa điểm và thiết bị để đơn vị bảo trì tiếp nhận yêu cầu.</p><Link className="inline-flex text-sm text-orbit-primary-light mt-4" to="/equipment">Xem thiết bị của bạn →</Link></div>
  </>}</>
}
