import {useState} from 'react'
import {Link} from 'react-router-dom'
import {Button, Card, CardBody, Input} from '@shd/ui'
import {signOut} from '@shd/frappe-client'

async function applicantCall(method: string, values: Record<string,string>, csrf: string) {
  const response = await fetch('/api/method/shd_platform.applicants.'+method, {
    method:'POST',credentials:'same-origin',cache:'no-store',
    headers:{'Content-Type':'application/json','X-Frappe-CSRF-Token':csrf},body:JSON.stringify(values),
  })
    if (!response.ok) throw new Error(response.status===429?'Đã tới giới hạn gửi. Vui lòng thử lại sau.':'Chưa thực hiện được. Kiểm tra thông tin hoặc liên hệ quản trị nền tảng.')
  const value=await response.json()
  if(value?.message?.status!==(method==='register'?'verification_required':'verified'))throw new Error('Chưa xác nhận được kết quả. Vui lòng kiểm tra lại trạng thái tài khoản.')
  return value.message
}

export function Applicant({csrf,available}:{csrf:string;available:boolean}) {
  const [busy,setBusy]=useState(false),[error,setError]=useState(''),[sent,setSent]=useState(false)
  return <main className="platform-page platform-auth-page"><h1 className="platform-heading">Tạo tài khoản doanh nghiệp</h1>
    <p className="text-sm text-slate-400 mt-3 mb-6">Xác minh email và thiết lập mật khẩu trước khi gửi yêu cầu sử dụng Smart HelpDesk. Quản trị nền tảng xét duyệt từng doanh nghiệp.</p>
    <Card><CardBody className="p-6">{!available?<p role="status">Đăng ký tạm thời chưa mở. Liên hệ quản trị nền tảng.</p>:sent?<div role="status"><h2 className="font-semibold">Kiểm tra email của bạn</h2><p className="text-sm text-slate-400 mt-3">Nếu địa chỉ phù hợp, bạn sẽ nhận hướng dẫn xác minh và thiết lập mật khẩu. Nếu đã có tài khoản, hãy đăng nhập hoặc đặt lại mật khẩu.</p><p className="text-sm text-slate-400 mt-3">Môi trường demo local sử dụng hộp thư riêng của người vận hành. Liên hệ người trình diễn để mở thư xác minh.</p></div>:<form className="space-y-5" onSubmit={async e=>{e.preventDefault();if(busy)return;const values=new FormData(e.currentTarget);setBusy(true);setError('');try{await applicantCall('register',{email:String(values.get('email')).trim(),full_name:String(values.get('full_name')).trim()},csrf);setSent(true)}catch(err){setError((err as Error).message)}finally{setBusy(false)}}}>
      <Input label="Họ và tên người liên hệ" name="full_name" autoComplete="name" minLength={2} maxLength={100} required disabled={busy}/>
      <Input label="Email" name="email" type="email" autoComplete="email" maxLength={140} required disabled={busy}/>
      {error&&<p role="alert" className="text-orbit-danger">{error}</p>}
      <Button type="submit" loading={busy}>Gửi hướng dẫn xác minh</Button>
    </form>}</CardBody></Card><Link to="/sign-in" className="inline-block text-orbit-primary-light mt-6">Về đăng nhập</Link>
  </main>
}

export function CompleteRegistration({csrf,reload}:{csrf:string;reload:()=>Promise<void>}) {
  const [busy,setBusy]=useState(false),[error,setError]=useState('')
  return <main className="platform-page platform-auth-page"><h1 className="platform-heading">Hoàn tất tài khoản</h1><p className="text-sm text-slate-400 my-5">Sau khi xác minh email và thiết lập mật khẩu qua thư, tiếp tục để gửi hồ sơ doanh nghiệp.</p>
    {error&&<p role="alert" className="text-orbit-danger mb-4">{error}</p>}
    <Button loading={busy} onClick={async()=>{setBusy(true);setError('');try{await applicantCall('complete',{},csrf);await reload()}catch(err){setError((err as Error).message)}finally{setBusy(false)}}}>Tiếp tục đăng ký doanh nghiệp</Button>
    <Button className="ml-3" variant="ghost" disabled={busy} onClick={async()=>{setBusy(true);try{await signOut();await reload()}catch{setError('Chưa đăng xuất được. Vui lòng thử lại.')}finally{setBusy(false)}}}>Đăng xuất</Button>
  </main>
}
