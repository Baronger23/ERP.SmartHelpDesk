import { createContext, lazy, Suspense, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { Link, Navigate, Outlet, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { ArrowLeft, ArrowRight, Building2, CheckCircle2, ExternalLink, Loader2, LogOut, Menu, Moon, Plus, RefreshCw, ShieldCheck, Sun, Wrench, X } from 'lucide-react'
import { Badge, Button, Card, CardBody, Input } from '@shd/ui'
import { useTheme } from '@shd/ui/theme'
import { SidebarContext, useSidebar, useSidebarState } from '@shd/ui/sidebar'
import { ApiError, rpc, setCsrf, signIn, signOut } from '@shd/frappe-client'
import type { Action, AuditList, Bootstrap, MutationResult, Operation, Tenant, TenantList } from '@shd/platform-contracts'
import { Applicant, CompleteRegistration } from './Applicant'
import { Signup } from './Signup'

const StateChart = lazy(() => import('./StateChart'))

const labels: Record<string, string> = {Requested: 'Chưa khởi tạo', Verified: 'Đã xác nhận', Provisioning: 'Đang khởi tạo', Ready: 'Chờ kích hoạt', Active: 'Đang hoạt động', Failed: 'Cần xử lý', Suspended: 'Tạm ngưng', Decommissioning: 'Đang lưu trữ', Archived: 'Đã lưu trữ', Pending: 'Chờ xử lý', Queued: 'Đang chờ', Running: 'Đang thực hiện', Succeeded: 'Hoàn tất', ManualReview: 'Cần kiểm tra thủ công', Expired: 'Hết hạn', Revoked: 'Đã thu hồi', Rejected: 'Đã từ chối'}
function auditLabel(action:string){
  const steps:Record<string,string>={allocate:'Chuẩn bị không gian',install:'Cài đặt ứng dụng',bootstrap:'Cấu hình doanh nghiệp',verify:'Kiểm tra điều kiện',publish:'Công bố truy cập',enable:'Kích hoạt truy cập',disable:'Tạm ngưng truy cập',unpublish:'Ngừng công bố truy cập'}
  const operations:Record<string,string>={provision:'khởi tạo doanh nghiệp',activate:'kích hoạt truy cập',suspend:'tạm ngưng',resume:'khôi phục truy cập',decommission:'lưu trữ doanh nghiệp'}
  if(action==='claim')return 'Tiếp nhận xử lý'
  const [phase,...parts]=action.split('_'),name=parts.join('_')
  if(phase==='step'&&steps[name])return steps[name]
  if(['queue','complete','fail','retry'].includes(phase)&&operations[name])return ({queue:'Xếp hàng',complete:'Hoàn tất',fail:'Xử lý chưa thành công',retry:'Thử lại'} as Record<string,string>)[phase]+' '+operations[name]
  return 'Cập nhật quản trị'
}
const actionLabels: Record<Action, string> = {confirm: 'Chấp thuận & khởi tạo', reject: 'Từ chối yêu cầu', activate: 'Xác nhận kích hoạt', suspend: 'Tạm ngưng', resume: 'Tiếp tục cung cấp', retry: 'Thử lại khởi tạo', renew: 'Gia hạn quyền sử dụng', decommission: 'Lưu trữ doanh nghiệp', inspect: 'Kiểm tra dữ liệu hiện có', adopt: 'Tiếp nhận dữ liệu đã kiểm tra'}
const errorLabels: Record<string, string> = {AUTH_FAILED: 'Email hoặc mật khẩu chưa đúng.', AUTH_REQUIRED: 'Phiên đã hết hạn. Vui lòng đăng nhập lại.', FORBIDDEN: 'Bạn không có quyền thực hiện thao tác này.', NOT_FOUND: 'Không tìm thấy doanh nghiệp trong phạm vi của bạn.', SLUG_UNAVAILABLE: 'Mã doanh nghiệp đã được sử dụng.', VERSION_CONFLICT: 'Trạng thái đã thay đổi. Hãy tải lại trước khi thực hiện.', IDEMPOTENCY_CONFLICT: 'Lượt yêu cầu này có nội dung khác. Hãy kiểm tra trạng thái trước khi tạo lượt mới.', OPERATION_IN_PROGRESS: 'Một thao tác đang được xử lý. Vui lòng chờ kết quả.', INVALID_SLUG: 'Mã cần 3–40 ký tự thường, số hoặc dấu gạch ngang, bắt đầu bằng chữ.', POOL_CAPACITY_REACHED: 'Hệ thống chưa đủ tài nguyên để nhận thêm yêu cầu.', INVALID_COMPANY:'Tên doanh nghiệp cần ít nhất hai ký tự có nội dung.', CONTACT_NAME_REQUIRED:'Vui lòng nhập tên người liên hệ có ít nhất hai ký tự.', INVALID_CONTACT:'Thông tin liên hệ vượt giới hạn hoặc chưa hợp lệ.', INVALID_ADMIN_EMAIL:'Email quản trị phải trùng với tài khoản nền tảng đã đăng nhập.', REASON_REQUIRED:'Vui lòng ghi lý do từ 5 đến 500 ký tự.'}
Object.assign(errorLabels, {
  SIGNUP_DISABLED: 'Tính năng tự đăng ký hiện đang tắt.',
  SIGNUP_ALREADY_SIGNED_IN: 'Bạn đã có phiên đăng nhập. Vui lòng đăng xuất trước khi tạo tài khoản khác.',
  SIGNUP_INVALID_EMAIL: 'Vui lòng nhập một địa chỉ email hợp lệ.',
  SIGNUP_INVALID_NAME: 'Vui lòng nhập họ và tên từ 2 đến 100 ký tự.',
  SIGNUP_DEMO_EMAIL_REQUIRED: 'Hãy dùng email demo thuộc example.invalid, ví dụ khach-demo@example.invalid.',
  SIGNUP_CODE_DISABLED: 'Bản demo đã chuyển sang đăng ký trực tiếp. Hãy tải lại màn đăng ký.',
  SIGNUP_EMAIL_IN_USE: 'Email demo này đã có tài khoản. Hãy đăng nhập hoặc chọn email mẫu khác.',
  SIGNUP_DELIVERY_UNAVAILABLE: 'Chưa gửi được mã xác minh. Vui lòng thử lại sau.',
  SIGNUP_RATE_LIMITED: 'Bạn đã yêu cầu hoặc thử mã quá nhiều lần. Vui lòng chờ rồi thử lại.',
  SIGNUP_CODE_INVALID: 'Mã xác minh sai, đã dùng hoặc hết hạn. Kiểm tra mã mới nhất hoặc gửi lại mã.',
  SIGNUP_PASSWORD_WEAK: 'Mật khẩu cần từ 12 đến 128 ký tự và đủ mạnh. Hãy chọn mật khẩu dài, tránh tên hoặc email của bạn.',
})
function message(error: unknown) { return error instanceof ApiError ? errorLabels[error.code] || `Chưa thực hiện được yêu cầu (${error.code}).` : 'Chưa xác nhận được kết quả. Hãy kiểm tra kết nối và thử lại cùng lượt yêu cầu.' }
function Status({value}: {value: string}) { return <Badge dot variant={value === 'Active' || value === 'Succeeded' ? 'success' : value === 'Failed' || value === 'ManualReview' || value === 'Rejected' ? 'danger' : value === 'Suspended' ? 'warning' : 'neutral'}>{labels[value] || value}</Badge> }
function Brand() { return <div className="flex items-center gap-3"><div className="w-9 h-9 rounded-xl bg-orbit-primary grid place-items-center text-white glow-primary"><Wrench size={19}/></div><span className="text-slate-100 font-semibold tracking-tight">Smart HelpDesk</span></div> }
function ErrorBox({text}: {text: string}) { return <div role="alert" className="rounded-lg bg-orbit-danger/10 border border-orbit-danger/20 px-4 py-3 text-sm text-orbit-danger">{text}</div> }
function Loading() { return <div role="status" className="p-12 flex items-center justify-center gap-3 text-slate-400"><Loader2 className="animate-spin" size={18}/>Đang tải dữ liệu…</div> }
const Auth = createContext<{boot: Bootstrap; reload: () => Promise<void>}>(null!)

export default function App() {
  const [boot, setBoot] = useState<Bootstrap>()
  const [error, setError] = useState('')
  const reload = useCallback(async () => {
    try {
      const value = await rpc<Bootstrap>('bootstrap')
      if (typeof value.csrf_token !== 'string' || value.single_product !== true) throw new Error('Invalid bootstrap')
      setCsrf(value.csrf_token); setBoot(value); setError('')
    } catch (err) { setError(message(err)); throw err }
  }, [])
  useEffect(() => { void reload().catch(() => {}); const check = () => {void reload().catch(() => {})}; window.addEventListener('shd-session-check',check); return () => window.removeEventListener('shd-session-check',check) }, [reload])
  if (error && !boot) return <main className="platform-page"><ErrorBox text={error}/><Button className="mt-4" onClick={() => void reload().catch(() => {})}>Thử kết nối lại</Button></main>
  if (!boot) return <Loading/>
  const authorized = Boolean(boot.user && (boot.is_admin || boot.can_register))
  const pending = boot.user && boot.applicant_pending
  return <Auth.Provider value={{boot, reload}}><Routes key={(boot.user || 'guest') + ':' + boot.is_admin + ':' + boot.can_register}>
    <Route path="/sign-up" element={authorized ? <Navigate to="/tenants" replace/> : boot.user ? <Navigate to="/complete-registration" replace/> : boot.can_sign_up ? <Signup formatError={message} demoWithoutVerification={Boolean(boot.demo_signup_without_verification)}/> : <Applicant csrf={boot.csrf_token} available={boot.signup_available}/>}/>
    <Route path="/complete-registration" element={authorized ? <Navigate to="/register" replace/> : boot.user ? <CompleteRegistration csrf={boot.csrf_token} reload={reload}/> : <Navigate to="/sign-in" replace/>}/>
    <Route path="/sign-in" element={authorized ? <Navigate to="/tenants" replace/> : pending ? <Navigate to="/complete-registration" replace/> : boot.user ? <AccessDenied/> : <Login/>}/>
    <Route element={authorized ? <Layout/> : pending ? <Navigate to="/complete-registration" replace/> : boot.user ? <AccessDenied/> : <Navigate to="/sign-in" replace/>}>
      <Route index element={<Navigate to="/tenants" replace/>}/>
      <Route path="/tenants" element={<Tenants/>}/>
      <Route path="/register" element={boot.can_register ? <Register/> : <ErrorBox text="Tài khoản chưa được cấp quyền đăng ký doanh nghiệp."/>}/>
      <Route path="/tenants/:tenantId" element={<Detail/>}/>
    </Route>
    <Route path="*" element={<main className="platform-page"><h1 className="platform-heading">Không tìm thấy trang</h1><Link to="/tenants" className="text-orbit-primary-light">Về doanh nghiệp</Link></main>}/>
  </Routes></Auth.Provider>
}

function AccessDenied() {
  const {reload} = useContext(Auth)
  const [error,setError] = useState('')
  return <main className="platform-page"><ErrorBox text="Tài khoản chưa được cấp quyền truy cập Console."/>
    <Button className="mt-4" onClick={async()=>{try {await signOut();await reload()}catch(err){setError(message(err))}}}>Đăng xuất</Button>
    {error&&<ErrorBox text={error}/>}</main>
}

function Login() {
  const {boot,reload} = useContext(Auth)
  const signup = useLocation().state as { signupMessage?: string; email?: string } | null
  const [busy, setBusy] = useState(false), [error, setError] = useState('')
  return <div className="min-h-screen bg-orbit-bg flex">
    <aside className="hidden lg:flex w-1/2 flex-col justify-between p-12 border-r border-orbit-border relative"><Brand/>
      <div><p className="text-orbit-primary-light text-sm mb-4">NỀN TẢNG SMART HELPDESK</p><h2 className="text-4xl font-semibold leading-tight text-slate-100 max-w-lg">Một nơi để bắt đầu<br/>và quản lý doanh nghiệp.</h2><p className="text-slate-400 leading-relaxed mt-6 max-w-md">Đăng ký doanh nghiệp, theo dõi quá trình khởi tạo và quản lý quyền sử dụng Smart HelpDesk.</p>
      <div className="space-y-4 mt-10 text-sm text-slate-300">{['Theo dõi trạng thái rõ ràng', 'Quản trị theo đúng vai trò', 'Đầy đủ nghiệp vụ bảo trì và dịch vụ'].map(text => <div key={text} className="flex gap-3 items-center"><CheckCircle2 size={16} className="text-orbit-accent"/>{text}</div>)}</div></div>
      <Attribution/>
    </aside>
    <main className="flex-1 grid place-items-center p-6 relative"><motion.div initial={{opacity: 0, y: 12}} animate={{opacity: 1, y: 0}} className="w-full max-w-sm">
      <div className="lg:hidden mb-10"><Brand/></div><h1 className="text-2xl font-semibold text-slate-100">Đăng nhập</h1><p className="text-slate-400 text-sm mt-2 mb-8">Truy cập tài khoản nền tảng của bạn.</p>
      <form className="space-y-5" onSubmit={async event => {event.preventDefault(); if (busy) return; const form = new FormData(event.currentTarget); setBusy(true); setError(''); try {await signIn(String(form.get('email')), String(form.get('password'))); await reload()} catch(err) {setError(message(err))} finally {setBusy(false)}}}>
        {signup?.signupMessage&&<p role="status" className="rounded-lg border border-orbit-border px-4 py-3 text-sm text-slate-300">{signup.signupMessage}</p>}
        <Input id="login-email" label="Email" name="email" type="email" autoComplete="username" defaultValue={signup?.email} required/>
        <Input id="login-password" label="Mật khẩu" name="password" type="password" autoComplete="current-password" required/>
        {error && <ErrorBox text={error}/>}<Button className="w-full" size="lg" loading={busy} type="submit" icon={<ArrowRight size={16}/>} iconPosition="right">Đăng nhập</Button>
      </form><div className="text-sm mt-7 space-y-3">{(boot.signup_available||boot.can_sign_up)&&<p>Chưa có tài khoản? <Link className="text-orbit-primary-light" to="/sign-up">Tạo tài khoản Console</Link></p>}<p><a className="text-slate-400" href="/login#forgot">Quên mật khẩu?</a></p></div>
    </motion.div></main>
  </div>
}

function Attribution() { return <p className="text-xs text-slate-500">UI từ Orbit · <a href="https://github.com/benjaminnjihianjami-sys" target="_blank" rel="noreferrer">Benjamin Njami</a> · <a href="https://themewagon.com/themes/orbit/" target="_blank" rel="noreferrer">ThemeWagon</a></p> }
function Layout() { const state = useSidebarState(); return <SidebarContext.Provider value={state}><ConsoleLayout/></SidebarContext.Provider> }
function ConsoleLayout() {
  const {boot, reload} = useContext(Auth), {theme, toggle: toggleTheme} = useTheme()
  const {collapsed, isMobile, mobileOpen, toggle, closeMobile} = useSidebar(), location = useLocation()
  const [error, setError] = useState('')
  useEffect(() => {
    if (!isMobile || !mobileOpen) return
    const nav = document.getElementById('platform-sidebar')!
    const focusable = [...nav.querySelectorAll<HTMLElement>('a,button')]
    focusable[0]?.focus()
    const keyboard = (event: KeyboardEvent) => { if (event.key === 'Escape') {event.preventDefault(); closeMobile(); requestAnimationFrame(() => document.getElementById('nav-toggle')?.focus())} else if (event.key === 'Tab') {const first = focusable[0], last = focusable.at(-1); if (event.shiftKey && document.activeElement === first) {event.preventDefault(); last?.focus()} else if (!event.shiftKey && document.activeElement === last) {event.preventDefault(); first?.focus()}} }
    document.addEventListener('keydown', keyboard); return () => document.removeEventListener('keydown', keyboard)
  }, [isMobile, mobileOpen, closeMobile])
  const compact = collapsed && !isMobile
  return <div className="flex h-screen bg-orbit-bg overflow-hidden"><div className="orbit-glow-bg"/>
    <AnimatePresence>{isMobile && mobileOpen && <motion.button aria-label="Đóng điều hướng" className="fixed inset-0 bg-black/60 z-30" initial={{opacity: 0}} animate={{opacity: 1}} exit={{opacity: 0}} onClick={closeMobile}/>}</AnimatePresence>
    <motion.aside id="platform-sidebar" aria-label="Điều hướng nền tảng" inert={isMobile && !mobileOpen} animate={{width: compact ? 72 : 256, x: isMobile && !mobileOpen ? '-100%' : 0}} className="fixed left-0 top-0 h-screen bg-orbit-surface border-r border-orbit-border flex flex-col z-40 overflow-hidden">
      <div className="px-4 py-5 border-b border-orbit-border whitespace-nowrap">{compact ? <Wrench className="mx-auto text-orbit-primary-light"/> : <Brand/>}</div>
      <nav aria-label="Doanh nghiệp" className="flex-1 p-3 space-y-2"><p className="text-xs text-slate-500 px-3 py-3">{!compact && (boot.is_admin ? 'QUẢN TRỊ NỀN TẢNG' : 'KHÔNG GIAN DOANH NGHIỆP')}</p>
        <Link title="Doanh nghiệp" aria-label="Doanh nghiệp" to="/tenants" onClick={closeMobile} className={`flex gap-3 items-center rounded-lg px-3 py-3 text-sm ${location.pathname.startsWith('/tenants') ? 'bg-orbit-primary/15 text-slate-100' : 'text-slate-400'}`}><Building2 size={18}/>{!compact && 'Doanh nghiệp'}</Link>
        {boot.can_register && <Link title="Đăng ký doanh nghiệp" aria-label="Đăng ký doanh nghiệp" to="/register" onClick={closeMobile} className={`flex gap-3 items-center rounded-lg px-3 py-3 text-sm ${location.pathname === '/register' ? 'bg-orbit-primary/15 text-slate-100' : 'text-slate-400'}`}><Plus size={18}/>{!compact && 'Đăng ký doanh nghiệp'}</Link>}
      </nav><div className="p-4 border-t border-orbit-border"><p className="text-sm text-slate-300 truncate" title={boot.user || ''}>{compact ? (boot.full_name||boot.user)?.slice(0,2).toUpperCase() : (boot.full_name||boot.user)}</p>{!compact && <p className="text-xs text-slate-500 mt-1">{boot.is_admin ? 'Platform Admin' : 'Tenant Owner'}</p>}</div>
    </motion.aside>
    <motion.div animate={{marginLeft: isMobile ? 0 : compact ? 72 : 256}} className="relative flex flex-col flex-1 min-w-0 h-screen" inert={isMobile && mobileOpen}>
      <header className="h-16 border-b border-orbit-border bg-orbit-surface/80 backdrop-blur-xl flex items-center px-4 sm:px-6 gap-3 shrink-0"><button id="nav-toggle" aria-label="Ẩn hoặc mở điều hướng" aria-expanded={isMobile ? mobileOpen : !collapsed} onClick={toggle} className="p-2 rounded-lg text-slate-400 hover:bg-white/5"><Menu size={19}/></button><span className="text-sm text-slate-400">Nền tảng</span><span className="text-slate-600">/</span><span className="text-sm text-slate-200 truncate">{location.pathname === '/register' ? 'Đăng ký' : 'Doanh nghiệp'}</span>
        <div className="ml-auto flex gap-2"><button aria-label={theme === 'dark' ? 'Chuyển sang giao diện sáng' : 'Chuyển sang giao diện tối'} onClick={toggleTheme} className="p-2 text-slate-400 rounded-lg hover:bg-white/5">{theme === 'dark' ? <Sun size={18}/> : <Moon size={18}/>}</button><button aria-label="Đăng xuất" title="Đăng xuất" onClick={async () => {try {await signOut(); await reload()} catch(err) {setError(message(err))}}} className="p-2 text-slate-400 rounded-lg hover:bg-white/5"><LogOut size={18}/></button></div>
      </header><main id="main-content" className="flex-1 min-h-0 overflow-y-auto">{error && <div className="px-6 pt-4"><ErrorBox text={error}/></div>}<Outlet/></main><footer className="border-t border-orbit-border bg-orbit-surface px-6 py-3 shrink-0"><Attribution/></footer>
    </motion.div>
  </div>
}

const reviewLabels: Record<string,string> = {Requested: 'Chờ xét duyệt', Verified: 'Đã chấp thuận', Rejected: 'Đã từ chối'}
const time = (value: string | null) => value ? new Date(value.replace(' ','T') + (/[zZ]|[+-]\d\d:\d\d$/.test(value) ? '' : 'Z')).toLocaleString('vi-VN') : 'Chưa ghi nhận'
function Review({tenant}: {tenant: Tenant}) {return <Badge variant={tenant.onboarding.status==='Rejected'?'danger':tenant.onboarding.status==='Verified'?'success':'warning'}>{reviewLabels[tenant.onboarding.status]}</Badge>}

function Tenants() {
  const {boot} = useContext(Auth), navigate = useNavigate()
  const [data,setData]=useState<TenantList>(),[error,setError]=useState(''),[busy,setBusy]=useState(false)
  const [filters,setFilters]=useState({search:'',review_status:'',lifecycle:''}), [draft,setDraft]=useState('')
  const request = useRef(0)
  const load=useCallback(async (cursor?:string)=>{
    const id=++request.current;setBusy(true)
    try {const value=await rpc<TenantList>('list_tenants',{limit:20,...filters,...(cursor?{cursor}:{})});if(id!==request.current)return
      setData(old=>cursor&&old?{...value,items:[...old.items,...value.items]}:value);setError('')
    } catch(err){if(id===request.current){setError(message(err));if(!cursor)setData(undefined)}} finally {if(id===request.current)setBusy(false)}
  },[filters])
  useEffect(()=>{setData(undefined);void load();return()=>{request.current++}},[load])
  return <section className="platform-page"><div className="flex flex-wrap items-start justify-between gap-4 mb-7"><div>
    <p className="text-xs text-orbit-primary-light mb-2">SMART HELPDESK PLATFORM</p><h1 className="platform-heading">{boot.is_admin?'Quản lý doanh nghiệp':'Doanh nghiệp của tôi'}</h1>
    <p className="text-sm text-slate-400 mt-2">Đăng ký, xét duyệt, khởi tạo và trạng thái hoạt động.</p></div>
    <div className="flex gap-2"><Button type="button" variant="outline" disabled={busy} onClick={()=>void load()} icon={<RefreshCw size={15}/>}>Tải lại</Button>{boot.can_register&&<Button type="button" onClick={()=>navigate('/register')} icon={<Plus size={15}/>}>Đăng ký doanh nghiệp</Button>}</div></div>
    <Card className="mb-6"><CardBody><form className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 items-end" onSubmit={e=>{e.preventDefault();setFilters(x=>({...x,search:draft.trim()}))}}>
      <Input id="tenant-search" label="Tìm doanh nghiệp, mã hoặc email" value={draft} maxLength={100} onChange={e=>setDraft(e.target.value)}/>
      <div><label className="platform-label" htmlFor="review-filter">Xét duyệt đăng ký</label><select id="review-filter" className="platform-textarea" value={filters.review_status} onChange={e=>setFilters(x=>({...x,review_status:e.target.value}))}><option value="">Tất cả yêu cầu</option>{Object.entries(reviewLabels).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></div>
      <div><label className="platform-label" htmlFor="tenant-filter">Hoạt động doanh nghiệp</label><select id="tenant-filter" className="platform-textarea" value={filters.lifecycle} onChange={e=>setFilters(x=>({...x,lifecycle:e.target.value}))}><option value="">Tất cả trạng thái</option>{['Requested','Verified','Provisioning','Ready','Active','Failed','Suspended','Decommissioning','Archived'].map(key=><option key={key} value={key}>{labels[key]}</option>)}</select></div>
      <Button type="submit" disabled={busy}>Tìm kiếm</Button>
    </form></CardBody></Card>
    {error&&<ErrorBox text={error}/>} {!data?busy&&<Loading/>:<>
      <p className="text-sm text-slate-400 mb-4" aria-live="polite">Đã tải {data.items.length} doanh nghiệp phù hợp{data.next_cursor?' · còn kết quả':''}.</p>
      {!data.items.length?<Card><CardBody className="py-12 text-center"><Building2 className="mx-auto mb-4 text-orbit-primary-light" size={30}/><h2 className="text-lg font-semibold text-slate-100">Chưa có doanh nghiệp phù hợp</h2><p className="text-sm text-slate-400 mt-2">Điều chỉnh bộ lọc hoặc gửi đăng ký mới.</p></CardBody></Card>:<Card><div className="overflow-x-auto"><table className="platform-table"><thead><tr><th>Doanh nghiệp</th><th>Xét duyệt</th><th>Hoạt động</th><th>Khởi tạo</th><th>Ngày đăng ký</th><th><span className="sr-only">Chi tiết</span></th></tr></thead><tbody>{data.items.map(tenant=><tr key={tenant.tenant_id}><td><Link className="font-medium text-slate-200 hover:text-orbit-primary-light" to={'/tenants/'+tenant.tenant_id}>{tenant.display_name}</Link><p className="text-xs text-slate-500 mt-1">{tenant.slug} · {tenant.owner}</p></td><td><Review tenant={tenant}/></td><td><Status value={tenant.lifecycle}/></td><td><Status value={tenant.provisioning_state}/></td><td className="text-slate-400">{time(tenant.registered_at)}</td><td><Link aria-label={'Chi tiết '+tenant.display_name} to={'/tenants/'+tenant.tenant_id}><ArrowRight size={17}/></Link></td></tr>)}</tbody></table></div></Card>}
      {data.next_cursor&&<Button type="button" className="mt-4" disabled={busy} onClick={()=>void load(data.next_cursor!)}>Xem thêm doanh nghiệp</Button>}
      {boot.is_admin&&data.items.length>0&&<Card className="mt-6"><CardBody><h2 className="text-sm font-semibold text-slate-200 mb-5">Trạng thái trong các kết quả đã tải</h2><Suspense fallback={<Loading/>}><StateChart tenants={data.items} labels={labels}/></Suspense></CardBody></Card>}
    </>}
  </section>
}

function Register() {
  const {boot}=useContext(Auth),navigate=useNavigate(),sending=useRef(false)
  const [busy,setBusy]=useState(false),[error,setError]=useState(''),[intent,setIntent]=useState<{key:string;payload:Record<string,unknown>}>()
  return <section className="platform-page max-w-3xl"><Link to="/tenants" className="text-sm text-slate-400 inline-flex gap-2 mb-6"><ArrowLeft size={14}/>Doanh nghiệp</Link><h1 className="platform-heading">Đăng ký doanh nghiệp</h1>
    <p className="text-sm text-slate-400 mt-2 mb-7">Quản trị nền tảng xét duyệt yêu cầu. Sau khi chấp thuận, hệ thống tự khởi tạo và kích hoạt khi kiểm tra thành công.</p>
    <Card><CardBody className="p-6"><form className="space-y-6" onSubmit={async e=>{e.preventDefault();if(sending.current)return;sending.current=true;setBusy(true);setError('')
      const form=new FormData(e.currentTarget),next=intent||{key:crypto.randomUUID(),payload:{slug:String(form.get('slug')),display_name:String(form.get('display_name')),region:boot.region,profile:boot.profile,activation_policy:'Approval',admin_email:boot.user,contact_name:String(form.get('contact_name')),contact_phone:String(form.get('contact_phone')||''),requirements:String(form.get('requirements')||'')}};setIntent(next)
      try{const value=await rpc<MutationResult>('request_tenant',{payload:next.payload,idempotency_key:next.key},true);navigate('/tenants/'+value.tenant_id)}catch(err){setError(message(err));if(err instanceof ApiError&&err.status<500&&![408,429].includes(err.status))setIntent(undefined)}finally{sending.current=false;setBusy(false)}}}>
      <Input id="company-name" label="Tên doanh nghiệp" name="display_name" required minLength={2} maxLength={100} disabled={busy||Boolean(intent)}/>
      <Input id="admin-email" label="Email quản trị doanh nghiệp" type="email" value={boot.user||''} readOnly hint="Dùng email của tài khoản nền tảng đã đăng nhập."/>
      <Input id="contact-name" label="Người liên hệ" name="contact_name" required minLength={2} maxLength={100} disabled={busy||Boolean(intent)}/>
      <Input id="contact-phone" label="Số điện thoại liên hệ (nếu có)" name="contact_phone" type="tel" maxLength={40} disabled={busy||Boolean(intent)}/>
      <Input id="company-slug" label="Mã doanh nghiệp / subdomain mong muốn" name="slug" required pattern="[a-z](?:[a-z0-9]|-){2,39}" maxLength={40} hint="Ví dụ: bao-tri-minh-an. Mã được giữ riêng cho doanh nghiệp." disabled={busy||Boolean(intent)}/>
      <div><label className="platform-label" htmlFor="requirements">Nhu cầu sử dụng (nếu có)</label><textarea id="requirements" className="platform-textarea" name="requirements" maxLength={2000} rows={4} disabled={busy||Boolean(intent)}/></div>
      <div className="rounded-lg border border-orbit-border bg-orbit-surface2 p-4"><p className="text-sm font-medium text-slate-200">Smart HelpDesk · M01–M10</p><p className="text-sm text-slate-400 mt-2">Đầy đủ nghiệp vụ, Customer Portal, Operations và Technician Portal. AI hoạt động theo điều kiện vận hành thực tế. Quyền từng người dùng do doanh nghiệp quản lý.</p></div>
      {error&&<ErrorBox text={error}/>}<div className="flex justify-end gap-3 items-center"><Link to="/tenants" className="text-sm text-slate-400">Quay lại</Link><Button type="submit" loading={busy} icon={<ArrowRight size={15}/>} iconPosition="right">{intent&&error?'Gửi lại cùng yêu cầu':'Gửi đăng ký'}</Button></div>
    </form></CardBody></Card></section>
}

function Detail() {
  const {tenantId=''}=useParams(),{boot}=useContext(Auth),sending=useRef(false)
  const [tenant,setTenant]=useState<Tenant>(),[operation,setOperation]=useState<Operation>(),[history,setHistory]=useState<AuditList>()
  const [error,setError]=useState(''),[review,setReview]=useState<{kind:Action;version:number}>(),[busy,setBusy]=useState(false),[notice,setNotice]=useState('')
  const [intent,setIntent]=useState<{key:string;payload:Record<string,unknown>}>()
  const loadHistory=useCallback(async(cursor?:string)=>{try{const value=await rpc<AuditList>('get_history',{tenant_id:tenantId,limit:20,...(cursor?{cursor}:{})});setHistory(old=>cursor&&old?{...value,items:[...old.items,...value.items]}:value)}catch(err){setError(message(err))}},[tenantId])
  const load=useCallback(async()=>{try{const item=await rpc<Tenant>('get_tenant',{tenant_id:tenantId});setTenant(item);setOperation(item.operation_id?await rpc<Operation>('get_operation',{operation_id:item.operation_id}):undefined);setError('')}catch(err){if(err instanceof ApiError&&[401,403,404].includes(err.status)){setTenant(undefined);setOperation(undefined);setReview(undefined);setIntent(undefined);setHistory(undefined)}setError(message(err))}},[tenantId])
  useEffect(()=>{setTenant(undefined);setOperation(undefined);setReview(undefined);setIntent(undefined);setHistory(undefined);void load();void loadHistory();const timer=setInterval(()=>void load(),2000);return()=>clearInterval(timer)},[load,loadHistory])
  if(!tenant)return <section className="platform-page">{error?<ErrorBox text={error}/>:<Loading/>}</section>
  const pending=operation?.status==='Queued'||operation?.status==='Running',kind=review?.kind
  return <section className="platform-page"><Link to="/tenants" className="text-sm text-slate-400 inline-flex gap-2 mb-6"><ArrowLeft size={14}/>Doanh nghiệp</Link>
    <div className="flex flex-wrap justify-between gap-4 mb-7"><div><h1 className="platform-heading">{tenant.display_name}</h1><p className="text-sm text-slate-400 mt-2">{tenant.slug}</p><div className="flex flex-wrap gap-2 mt-3"><Review tenant={tenant}/><Status value={tenant.lifecycle}/></div></div>{tenant.site_url&&<a target="_blank" rel="noopener noreferrer" className="self-start inline-flex items-center gap-2 rounded-lg px-4 py-2 bg-orbit-primary text-white text-sm" href={tenant.site_url+'/desk/'}><ExternalLink size={15}/>Mở không gian làm việc</a>}</div>
    {error&&<ErrorBox text={error}/>}<div className="grid lg:grid-cols-3 gap-6"><div className="lg:col-span-2 space-y-6"><Card><CardBody className="p-6"><h2 className="font-semibold text-slate-200 mb-5">Thông tin đăng ký</h2><dl className="grid sm:grid-cols-2 gap-6">
      {[['Email quản trị',tenant.onboarding.admin_email],['Người liên hệ',tenant.onboarding.contact_name||'Chưa cung cấp'],['Điện thoại',tenant.onboarding.contact_phone||'Chưa cung cấp'],['Ngày đăng ký',time(tenant.registered_at)],['Ngày kích hoạt',time(tenant.activated_at)],['Sản phẩm','Smart HelpDesk · M01–M10']].map(([label,value])=><div key={label}><dt className="platform-label">{label}</dt><dd className="platform-value break-words">{value}</dd></div>)}
      </dl>{tenant.onboarding.requirements&&<div className="mt-5"><p className="platform-label">Nhu cầu sử dụng</p><p className="platform-value whitespace-pre-wrap">{tenant.onboarding.requirements}</p></div>}
      <p className="text-sm text-slate-400 mt-5">Quyền sử dụng: <Status value={tenant.license_state}/>{tenant.valid_until&&<> · Giới hạn truy cập đã ghi nhận: {time(tenant.valid_until)}</>}</p>
      {tenant.onboarding.review_reason&&<div className="mt-5 rounded-lg border border-orbit-border p-4"><h3 className="text-sm font-medium text-slate-200">Kết quả xét duyệt</h3><p className="text-sm text-slate-300 whitespace-pre-wrap mt-2">{tenant.onboarding.review_reason}</p><p className="text-xs text-slate-500 mt-2">{time(tenant.onboarding.reviewed_at)} · {tenant.onboarding.reviewed_by}</p></div>}
    </CardBody></Card>
    <Card><CardBody className="p-6"><h2 className="font-semibold text-slate-200 mb-4">Quá trình khởi tạo</h2><div className="flex gap-3 flex-wrap mb-4"><Status value={tenant.provisioning_state}/>{operation&&<Status value={operation.status}/>}</div>
      {operation?<><p className="text-sm text-slate-400">{pending?'Hệ thống đang xử lý. Trang tự cập nhật.':'Thao tác gần nhất'} · {operation.kind==='provision'?'Khởi tạo doanh nghiệp':operation.kind==='activate'?'Kích hoạt truy cập':actionLabels[operation.kind as Action]||'Thao tác quản trị'}</p><ol className="mt-4 space-y-3">{operation.completed_steps.map(step=><li key={step} className="flex gap-3 text-sm text-slate-300"><CheckCircle2 className="text-orbit-success shrink-0" size={16}/>{{allocate:'Đã chuẩn bị không gian',install:'Đã cài đặt ứng dụng',bootstrap:'Đã cấu hình doanh nghiệp',verify:'Đã kiểm tra điều kiện',publish:'Đã cập nhật truy cập',enable:'Đã kích hoạt truy cập',disable:'Đã tạm ngưng truy cập',unpublish:'Đã ngừng công bố'}[step]||step}</li>)}</ol>{operation.error_code&&<p className="text-sm text-orbit-danger mt-4">{pending?'Lần thử trước gặp sự cố; hệ thống đang phục hồi':'Cần quản trị nền tảng kiểm tra và thử lại khi an toàn'} ({operation.error_code}).{pending&&operation.next_retry_at&&<> Dự kiến thử lại: {time(operation.next_retry_at)}.</>}</p>}</>:<p className="text-sm text-slate-400">{tenant.onboarding.status==='Rejected'?'Yêu cầu đã bị từ chối. Chưa tạo không gian ERP.':'Đang chờ quản trị nền tảng xét duyệt.'}</p>}
      {tenant.site_url&&<div className="mt-5 text-sm text-slate-400"><p>Thiết lập tài khoản bằng email quản trị đã đăng ký theo hướng dẫn nhận qua kênh liên hệ. Liên hệ quản trị nền tảng nếu cần hỗ trợ.</p><div className="flex flex-wrap gap-4 mt-3">{[['ERPNext Desk','/desk/'],['Operations','/ops/'],['Technician Portal','/tech/'],['Customer Portal','/portal/']].map(([label,path])=><a key={path} className="text-orbit-primary-light" href={tenant.site_url+path} target="_blank" rel="noopener noreferrer">{label}</a>)}</div><p className="text-xs mt-2">Mỗi giao diện kiểm tra quyền của tài khoản trong doanh nghiệp.</p></div>}
    </CardBody></Card>
    <Card><CardBody className="p-6"><div className="flex justify-between items-center mb-4"><h2 className="font-semibold text-slate-200">Lịch sử quản trị</h2><Button type="button" size="sm" variant="ghost" onClick={()=>void loadHistory()}>Tải lại lịch sử</Button></div>
      {!history?<p className="text-sm text-slate-400">Đang tải lịch sử…</p>:<><ol className="space-y-4">{history.items.map(row=><li key={row.name} className="text-sm border-b border-orbit-border pb-3"><p className="text-slate-200">{{request_tenant:'Gửi hồ sơ doanh nghiệp',confirm:'Chấp thuận hồ sơ',reject:'Từ chối hồ sơ',provision:'Khởi tạo doanh nghiệp',activate:'Kích hoạt truy cập',suspend:'Tạm ngưng truy cập',resume:'Khôi phục truy cập'}[row.action]||actionLabels[row.action as Action]||auditLabel(row.action)} · {labels[row.outcome]||row.outcome}</p><p className="text-xs text-slate-500 mt-1">{time(row.recorded_at)} · {row.principal}</p>{row.reason&&<p className="text-slate-400 mt-2 whitespace-pre-wrap">{row.reason}</p>}</li>)}</ol>{history.next_cursor&&<Button type="button" className="mt-4" variant="outline" onClick={()=>void loadHistory(history.next_cursor!)}>Xem thêm lịch sử</Button>}</>}
    </CardBody></Card>
    </div><Card className="self-start"><CardBody className="p-6"><div className="flex gap-2 mb-4"><ShieldCheck size={18} className="text-orbit-primary-light"/><h2 className="font-semibold text-slate-200">{boot.is_admin?'Xét duyệt và quản trị':'Theo dõi yêu cầu'}</h2></div>
      <p className="text-sm text-slate-400">{boot.is_admin?'Xác nhận đúng doanh nghiệp và lý do. Mọi thao tác được lưu lịch sử.':'Sau khi được chấp thuận, hệ thống tự khởi tạo và kích hoạt khi kiểm tra thành công.'}</p>
      {operation?.inspection&&<div className="mt-4 text-xs text-slate-400 break-all"><p>Bản kiểm tra: {operation.inspection.snapshot_hash}</p>{Object.entries(operation.inspection.business_counts).map(([name,count])=><p key={name}>{name}: {count}</p>)}</div>}
      {notice&&<p role="status" className="mt-4 text-sm text-orbit-success">{notice}</p>}
      {boot.is_admin&&<div className="space-y-2 mt-5">{tenant.actions.filter(action=>action!=='renew').map(action=><Button key={action} type="button" className="w-full justify-start" variant={['reject','suspend','decommission'].includes(action)?'destructive':'outline'} disabled={pending||busy} onClick={()=>{setReview({kind:action,version:tenant.version});setIntent(undefined);setNotice('')}}>{actionLabels[action]}</Button>)}</div>}
      {kind&&<form className="space-y-4 mt-5 border-t border-orbit-border pt-5" onSubmit={async e=>{e.preventDefault();if(sending.current)return;sending.current=true;setBusy(true);setError('');const form=new FormData(e.currentTarget)
        const next=intent||{key:crypto.randomUUID(),payload:{tenant_id:tenant.tenant_id,kind,expected_version:review!.version,reason:String(form.get('reason')),...(kind==='adopt'?{adoption_hash:String(form.get('adoption_hash')||'')}:{})}};setIntent(next)
        try{await rpc<MutationResult>('request_operation',{payload:next.payload,idempotency_key:next.key},true);setReview(undefined);setIntent(undefined);setNotice('Đã tiếp nhận thao tác. Theo dõi trạng thái để biết khi hoàn tất.');await load();await loadHistory()}catch(err){setError(message(err));if(err instanceof ApiError&&err.status<500&&![408,429].includes(err.status))setIntent(undefined)}finally{sending.current=false;setBusy(false)}}}>
        <h3 className="text-sm font-medium text-slate-200">{actionLabels[kind]}</h3><p className="text-sm text-slate-400">Doanh nghiệp: {tenant.display_name} ({tenant.slug})</p><label className="platform-label" htmlFor="action-reason">Lý do {kind==='reject'?'từ chối':'xác nhận'}</label><p className="text-xs text-slate-500">Lý do được lưu trong lịch sử mà chủ doanh nghiệp có thể xem.</p>{kind==='decommission'&&<p className="text-sm text-slate-400">Chặn truy cập và giữ database, tệp cùng lịch sử. Không xóa dữ liệu doanh nghiệp.</p>}<textarea id="action-reason" name="reason" className="platform-textarea" minLength={5} maxLength={500} required rows={4} disabled={busy||Boolean(intent)}/>
        {kind==='adopt'&&<Input label="Mã bản kiểm tra đã đối chiếu" id="adoption-hash" name="adoption_hash" required pattern="[a-f0-9]{64}" disabled={busy||Boolean(intent)}/>}
        <div className="flex flex-wrap gap-2"><Button type="submit" loading={busy}>{intent?'Gửi lại cùng thao tác':'Xác nhận thao tác'}</Button><Button type="button" variant="ghost" disabled={busy} aria-label="Hủy thao tác" onClick={()=>{setReview(undefined);setIntent(undefined)}}><X size={16}/></Button></div>
      </form>}
    </CardBody></Card></div>
  </section>
}
