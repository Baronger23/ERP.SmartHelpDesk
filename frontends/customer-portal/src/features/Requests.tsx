import { Link } from 'react-router-dom'
import { Plus, RefreshCw } from 'lucide-react'
import { Button, Card } from '@shd/ui'
import { requests } from '@shd/contracts'
import { useQuery } from '../lib/query'
import { usePage } from '../lib/pagination'
import { ActionLink, ErrorBox, Heading, Loading, Pagination, RequestCards } from '../components/common'
export default function Requests({completed=false,equipment}:{completed?:boolean;equipment?:string}){
  const [offset,setOffset]=usePage(),{data,error,reload}=useQuery('requests',requests,{offset,limit:20,completed,...(equipment?{equipment}:{})},true)
  return <><Heading title={equipment?'Lịch sử yêu cầu thiết bị':completed?'Lịch sử dịch vụ':'Yêu cầu dịch vụ'} description={completed?'Các yêu cầu đã khôi phục, nghiệm thu hoặc đóng trong phạm vi của bạn.':'Mở một yêu cầu để xem tiến độ, tài liệu và các hành động được phép.'} action={<div className="flex gap-2"><Button variant="outline" aria-label="Tải lại yêu cầu" icon={<RefreshCw size={15}/>} onClick={reload}>Tải lại</Button>{!completed&&!equipment&&<ActionLink to="/requests/new"><Plus size={15}/>Tạo yêu cầu</ActionLink>}</div>}/>{error?<ErrorBox error={error} retry={reload}/>:!data?<Loading/>:<><Card><RequestCards items={data.data.items}/></Card><Pagination page={data.page} onPage={setOffset}/></>}</>
}
