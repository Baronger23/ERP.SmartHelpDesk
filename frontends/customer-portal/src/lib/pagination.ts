import { useSearchParams } from 'react-router-dom'
/** UI paging only. Tenant identity always comes from the canonical host. */
export function usePage(){
  const [params,setParams]=useSearchParams(),number=Number(params.get('page')||'1')
  const page=Number.isInteger(number)&&number>=1&&number<=5001?number:1
  return [(page-1)*20,(offset:number)=>setParams(offset?{page:String(offset/20+1)}:{})] as const
}
