import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { Link, Navigate, NavLink, Outlet, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { ClipboardList, History, Home, LogOut, Menu, Moon, Plus, Sun, UserRound, Wrench, X } from 'lucide-react'
import { Button, Input } from '@shd/ui'
import { useTheme } from '@shd/ui/theme'
import { useSidebarState } from '@shd/ui/sidebar'
import { query, resetTenantSession, setTenantCsrf, tenantSignIn, tenantSignOut } from '@shd/frappe-client/tenant'
import { bootstrap, outcome, type Bootstrap } from '@shd/contracts'
import { Attribution, Brand, ErrorBox, Heading, Loading } from './components/common'
import { Session, useSession } from './lib/session'
import { fingerprint, forgetIntent, pendingIntent, type Intent } from './lib/intent'
import { setTimezone } from './lib/format'
import Dashboard from './features/Dashboard'
const Requests=lazy(()=>import('./features/Requests'))
const RequestDetail=lazy(()=>import('./features/RequestDetail'))
const CreateRequest=lazy(()=>import('./features/CreateRequest'))
const Equipment=lazy(()=>import('./features/Equipment'))

export default function App(){
  const [boot,setBoot]=useState<Bootstrap>(),[error,setError]=useState<unknown>(),request=useRef<Promise<void>|null>(null),previous=useRef<string|null|undefined>(undefined),generation=useRef(0)
  const reload=useCallback(async()=>{
    if(request.current)return request.current
    const current=generation.current
    const work=(async()=>{try{const value=(await query('bootstrap',bootstrap)).data;if(current!==generation.current)return;if(previous.current!==undefined&&previous.current!==value.user)resetTenantSession();previous.current=value.user;setTenantCsrf(value.csrf_token);setTimezone(value.timezone);setBoot(value);setError(undefined)}catch(err){if(current!==generation.current)return;resetTenantSession();setBoot(undefined);setError(err)}})()
    request.current=work;try{await work}finally{if(request.current===work)request.current=null}
  },[])
  useEffect(()=>{void reload();const check=()=>void reload(),visible=()=>{if(document.visibilityState==='visible')void reload()};window.addEventListener('shd-tenant-session-check',check);window.addEventListener('focus',check);window.addEventListener('pageshow',check);document.addEventListener('visibilitychange',visible);const timer=setInterval(check,60000);return()=>{window.removeEventListener('shd-tenant-session-check',check);window.removeEventListener('focus',check);window.removeEventListener('pageshow',check);document.removeEventListener('visibilitychange',visible);clearInterval(timer)}},[reload])
  useEffect(()=>{
    const channel=typeof BroadcastChannel!=='undefined'?new BroadcastChannel('shd-tenant-session'):undefined
    const invalidate=(announce:boolean)=>{if(announce)channel?.postMessage('changed');generation.current++;resetTenantSession();setBoot(undefined);setError(undefined);request.current=null;void reload()}
    const local=()=>invalidate(true);if(channel)channel.onmessage=e=>{if(e.data==='changed')invalidate(false)}
    window.addEventListener('shd-tenant-auth-changed',local)
    return()=>{window.removeEventListener('shd-tenant-auth-changed',local);channel?.close()}
  },[reload])
  const logout=async()=>{await tenantSignOut();setBoot(undefined);await reload()}
  if(!boot)return <main className="portal-page">{error?<ErrorBox error={error} retry={()=>void reload()}/>:<Loading/>}</main>
  return <Session.Provider value={{boot,reload,logout}}><Routes key={(boot.user||'guest')+':'+boot.can_access}>
    <Route path="sign-in" element={boot.can_access?<Navigate to="/" replace/>:<Login/>}/>
    <Route element={boot.can_access?<Layout/>:boot.user?<Denied/>:<Navigate to="/sign-in" replace/>}>
      <Route index element={<Dashboard/>}/><Route path="requests" element={<Requests/>}/><Route path="requests/new" element={<CreateRequest/>}/><Route path="requests/:requestId" element={<RequestDetail/>}/>
      <Route path="equipment" element={<Equipment/>}/><Route path="equipment/:equipmentId" element={<Equipment/>}/><Route path="history" element={<Requests completed/>}/><Route path="account" element={<Account/>}/>
      <Route path="*" element={<><Heading title="Không tìm thấy trang"/><Link to="/">Về tổng quan</Link></>}/>
    </Route>
  </Routes></Session.Provider>
}
function Login(){
  const {boot,reload}=useSession(),[busy,setBusy]=useState(false),[error,setError]=useState<unknown>(),guard=useRef(false)
  if(boot.user)return <Denied/>
  return <div className="min-h-screen grid lg:grid-cols-2 bg-orbit-bg"><aside className="hidden lg:flex flex-col justify-between p-12 border-r border-orbit-border"><Brand/><div><p className="text-xs tracking-widest text-orbit-primary-light mb-5">DỊCH VỤ BẢO TRÌ</p><h2 className="text-4xl leading-tight font-semibold text-slate-100">Thiết bị luôn sẵn sàng.<br/>Thông tin luôn rõ ràng.</h2><p className="text-slate-400 mt-6 leading-relaxed max-w-md">Gửi yêu cầu, theo dõi tiến độ và xác nhận công việc của doanh nghiệp bạn trong cùng một không gian.</p></div><Attribution/></aside><main className="grid place-items-center px-6 py-12"><div className="w-full max-w-sm"><div className="lg:hidden mb-10"><Brand/></div><h1 className="portal-heading">Chào mừng trở lại</h1><p className="text-sm text-slate-400 mt-3 mb-8">Đăng nhập tài khoản khách hàng được đơn vị bảo trì cấp.</p><form className="space-y-5" onSubmit={async e=>{e.preventDefault();if(guard.current)return;guard.current=true;const form=new FormData(e.currentTarget);setBusy(true);try{await tenantSignIn(String(form.get('email')),String(form.get('password')));await reload()}catch(err){setError(err)}finally{guard.current=false;setBusy(false)}}}><Input label="Email" id="login-email" name="email" type="email" autoComplete="username" required/><Input label="Mật khẩu" id="login-password" name="password" type="password" autoComplete="current-password" required/>{Boolean(error)&&<ErrorBox error={error}/>}<Button className="w-full" type="submit" loading={busy}>Đăng nhập</Button></form><p className="text-xs text-slate-500 leading-relaxed mt-6">Cần cấp quyền hoặc đặt lại mật khẩu? Liên hệ đơn vị bảo trì của bạn.</p></div></main></div>
}
function Denied(){const {logout}=useSession();return <main className="portal-page"><Heading title="Tài khoản chưa có quyền khách hàng" description="Liên hệ quản trị doanh nghiệp để kiểm tra vai trò và phạm vi truy cập."/><SignOutAction/></main>}
function Recovery(){
  const {boot}=useSession(),navigate=useNavigate(),[actor,setActor]=useState<string>(),[pending,setPending]=useState<Intent>(),[error,setError]=useState<unknown>()
  useEffect(()=>{let active=true;void fingerprint(boot.user).then(value=>{if(active)setActor(value)});return()=>{active=false}},[boot.user])
  const check=useCallback(async()=>{if(!actor)return;const intent=pendingIntent(actor);if(!intent){setPending(undefined);return}try{const result=(await query('command_outcome',outcome,{command:intent.command,idempotency_key:intent.key})).data;if(pendingIntent(actor)?.key!==intent.key)return;if(result.status==='Applied'&&result.result){forgetIntent(actor);setPending(undefined);if(intent.command==='receive_request')navigate('/requests/'+encodeURIComponent(result.result.name),{replace:true})}else setPending(intent)}catch(err){setError(err)}},[actor,navigate])
  useEffect(()=>{void check();const cleared=()=>setPending(actor?pendingIntent(actor):undefined);window.addEventListener('shd-intent-changed',cleared);return()=>window.removeEventListener('shd-intent-changed',cleared)},[actor,check])
  return pending?<div role="status" className="mb-6 rounded-xl border border-orbit-warning/30 bg-orbit-warning/10 p-4 text-sm text-slate-300"><p>Còn lượt gửi đang chờ xác nhận. Giữ nguyên nội dung và kiểm tra kết quả trước khi gửi lại.</p><Button variant="outline" className="mt-3" onClick={()=>void check()}>Kiểm tra lượt gửi</Button>{Boolean(error)&&<ErrorBox error={error}/>}</div>:null
}
const navigation=[['/','Tổng quan',Home],['/requests','Yêu cầu dịch vụ',ClipboardList],['/equipment','Thiết bị',Wrench],['/history','Lịch sử dịch vụ',History],['/account','Tài khoản',UserRound]] as const
function Layout(){
  const {boot,logout}=useSession(),{theme,toggle:toggleTheme}=useTheme(),{collapsed,isMobile,mobileOpen,toggle,closeMobile}=useSidebarState(),location=useLocation(),compact=collapsed&&!isMobile,[error,setError]=useState<unknown>()
  const close=useCallback(()=>{closeMobile();requestAnimationFrame(()=>document.getElementById('portal-nav-toggle')?.focus())},[closeMobile])
  useEffect(()=>{if(!isMobile||!mobileOpen)return;const nav=document.getElementById('portal-sidebar')!,items=[...nav.querySelectorAll<HTMLElement>('a,button')];items[0]?.focus();const key=(e:KeyboardEvent)=>{if(e.key==='Escape'){e.preventDefault();close()}else if(e.key==='Tab'){const first=items[0],last=items.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus()}}};document.addEventListener('keydown',key);return()=>document.removeEventListener('keydown',key)},[isMobile,mobileOpen,close])
  useEffect(()=>{closeMobile();document.getElementById('portal-main')?.scrollTo(0,0)},[location.pathname,closeMobile])
  return <div className="flex h-dvh overflow-hidden bg-orbit-bg"><a href="#portal-main" className="skip-link">Đến nội dung</a>{isMobile&&mobileOpen&&<button tabIndex={-1} aria-label="Đóng điều hướng" className="fixed inset-0 bg-black/60 z-30" onClick={close}/>}
    <aside id="portal-sidebar" aria-label="Điều hướng dịch vụ" inert={isMobile&&!mobileOpen} style={{width:compact?76:256,transform:isMobile&&!mobileOpen?'translateX(-100%)':undefined}} className="fixed inset-y-0 left-0 bg-orbit-surface border-r border-orbit-border flex flex-col z-40 transition-[width,transform] duration-200"><div className="p-5 border-b border-orbit-border flex items-center justify-between gap-2">{compact?<Wrench className="text-orbit-primary-light"/>:<Brand/>}{isMobile&&<Button size="icon-sm" variant="ghost" aria-label="Đóng điều hướng" onClick={close}><X size={17}/></Button>}</div><nav className="flex-1 px-3 py-6 space-y-2">{navigation.map(([path,text,Icon])=><NavLink key={path} to={path} end={path==='/'} title={compact?text:undefined} className={({isActive})=>'portal-nav '+(isActive?'active':'')} onClick={closeMobile}><Icon size={18} className="shrink-0"/><span className={compact?'sr-only':''}>{text}</span></NavLink>)}</nav><div className="p-4 border-t border-orbit-border">{!compact&&<a href="/shd_portal" className="text-xs text-slate-400 hover:text-orbit-primary-light">Cổng dịch vụ hiện tại</a>}</div></aside>
    <div inert={isMobile&&mobileOpen} style={{marginLeft:isMobile?0:compact?76:256}} className="flex flex-1 min-w-0 flex-col transition-[margin] duration-200"><header className="h-18 shrink-0 border-b border-orbit-border bg-orbit-surface/80 flex items-center justify-between gap-3 px-4 sm:px-7"><div className="flex items-center gap-3 min-w-0"><Button id="portal-nav-toggle" size="icon" variant="ghost" aria-label="Mở điều hướng" aria-expanded={isMobile?mobileOpen:!collapsed} aria-controls="portal-sidebar" onClick={toggle}>{mobileOpen?<X size={19}/>:<Menu size={19}/>}</Button><span className="text-sm font-medium text-slate-200 truncate">Không gian khách hàng</span></div><div className="flex gap-1 items-center"><Button size="icon" variant="ghost" aria-label={theme==='dark'?'Chế độ sáng':'Chế độ tối'} onClick={toggleTheme}>{theme==='dark'?<Sun size={17}/>:<Moon size={17}/>}</Button><Button size="icon" variant="ghost" aria-label="Đăng xuất" onClick={async()=>{try{await logout()}catch(err){setError(err)}}}><LogOut size={17}/></Button></div></header>
      <main id="portal-main" tabIndex={-1} className="flex-1 overflow-auto"><div className="portal-page">{Boolean(error)&&<ErrorBox error={error}/>}<Recovery/><Suspense fallback={<Loading/>}><Outlet key={location.pathname}/></Suspense></div><footer className="portal-page pt-0 flex flex-wrap justify-between gap-3"><Attribution/><span className="text-xs text-slate-500">{boot.full_name}</span></footer></main>
    </div></div>
}
function Account(){const {boot,logout}=useSession();return <><Heading title="Tài khoản" description="Thông tin đăng nhập của bạn tại doanh nghiệp này."/><dl className="portal-account"><div><dt>Họ tên</dt><dd>{boot.full_name}</dd></div><div><dt>Email</dt><dd>{boot.user}</dd></div><div><dt>Múi giờ doanh nghiệp</dt><dd>{boot.timezone}</dd></div></dl><p className="text-sm text-slate-400 mt-6 mb-5">Đơn vị bảo trì quản lý phạm vi xem và thẩm quyền duyệt, nghiệm thu. Liên hệ quản trị nếu cần thay đổi.</p><SignOutAction/></>}

function SignOutAction(){const {logout}=useSession(),[busy,setBusy]=useState(false),[error,setError]=useState<unknown>();return <><Button variant="outline" loading={busy} onClick={async()=>{if(busy)return;setBusy(true);try{await logout()}catch(err){setError(err)}finally{setBusy(false)}}}>Đăng xuất</Button>{Boolean(error)&&<ErrorBox error={error}/>}</>}
