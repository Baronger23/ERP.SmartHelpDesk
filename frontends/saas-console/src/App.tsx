import { createContext, lazy, Suspense, useCallback, useContext, useEffect, useState } from 'react'
import { Link, Navigate, Outlet, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { ArrowLeft, ArrowRight, Building2, CheckCircle2, ExternalLink, Loader2, LogOut, Menu, Moon, Plus, RefreshCw, ShieldCheck, Sun, Wrench, X } from 'lucide-react'
import { Badge, Button, Card, CardBody, Input } from '@shd/ui'
import { useTheme } from '@shd/ui/theme'
import { SidebarContext, useSidebar, useSidebarState } from '@shd/ui/sidebar'
import { ApiError, rpc, setCsrf, signIn, signOut } from '@shd/frappe-client'
import type { Action, Bootstrap, MutationResult, Operation, Tenant, TenantList } from '@shd/platform-contracts'

const StateChart = lazy(() => import('./StateChart'))

const labels: Record<string, string> = {Requested: 'Chờ xác nhận', Verified: 'Đã xác nhận', Provisioning: 'Đang khởi tạo', Ready: 'Chờ kích hoạt', Active: 'Đang hoạt động', Failed: 'Cần xử lý', Suspended: 'Tạm ngưng', Decommissioning: 'Đang ngừng cung cấp', Archived: 'Đã lưu trữ', Pending: 'Chờ xác nhận', Queued: 'Đang chờ', Running: 'Đang thực hiện', Succeeded: 'Hoàn tất', ManualReview: 'Cần kiểm tra thủ công', Expired: 'Hết hạn', Revoked: 'Đã thu hồi'}
const actionLabels: Record<Action, string> = {confirm: 'Xác nhận & khởi tạo', activate: 'Xác nhận kích hoạt', suspend: 'Tạm ngưng', resume: 'Tiếp tục cung cấp', retry: 'Thử lại khởi tạo', renew: 'Gia hạn quyền sử dụng', decommission: 'Ngừng cung cấp', inspect: 'Kiểm tra dữ liệu hiện có', adopt: 'Tiếp nhận dữ liệu đã kiểm tra'}
const errorLabels: Record<string, string> = {AUTH_FAILED: 'Email hoặc mật khẩu chưa đúng.', AUTH_REQUIRED: 'Phiên đã hết hạn. Vui lòng đăng nhập lại.', FORBIDDEN: 'Bạn không có quyền thực hiện thao tác này.', NOT_FOUND: 'Không tìm thấy doanh nghiệp trong phạm vi của bạn.', SLUG_UNAVAILABLE: 'Mã doanh nghiệp đã được sử dụng.', VERSION_CONFLICT: 'Trạng thái đã thay đổi. Hãy tải lại trước khi thực hiện.', IDEMPOTENCY_CONFLICT: 'Lượt yêu cầu này có nội dung khác. Hãy kiểm tra trạng thái trước khi tạo lượt mới.', OPERATION_IN_PROGRESS: 'Một thao tác đang được xử lý. Vui lòng chờ kết quả.', INVALID_SLUG: 'Mã cần 3–40 ký tự thường, số hoặc dấu gạch ngang, bắt đầu bằng chữ.', POOL_CAPACITY_REACHED: 'Hệ thống chưa đủ tài nguyên để nhận thêm yêu cầu.'}
function message(error: unknown) { return error instanceof ApiError ? errorLabels[error.code] || `Chưa thực hiện được yêu cầu (${error.code}).` : 'Chưa xác nhận được kết quả. Hãy kiểm tra kết nối và thử lại cùng lượt yêu cầu.' }
function Status({value}: {value: string}) { return <Badge dot variant={value === 'Active' || value === 'Succeeded' ? 'success' : value === 'Failed' || value === 'ManualReview' ? 'danger' : value === 'Suspended' ? 'warning' : 'neutral'}>{labels[value] || value}</Badge> }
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
  return <Auth.Provider value={{boot, reload}}><Routes key={(boot.user || 'guest') + ':' + boot.is_admin + ':' + boot.can_register}>
    <Route path="/sign-in" element={authorized ? <Navigate to="/tenants" replace/> : boot.user ? <AccessDenied/> : <Login/>}/>
    <Route element={authorized ? <Layout/> : boot.user ? <AccessDenied/> : <Navigate to="/sign-in" replace/>}>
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
  const {reload} = useContext(Auth)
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
        <Input id="login-email" label="Email" name="email" type="email" autoComplete="username" required/>
        <Input id="login-password" label="Mật khẩu" name="password" type="password" autoComplete="current-password" required/>
        {error && <ErrorBox text={error}/>}<Button className="w-full" size="lg" loading={busy} type="submit" icon={<ArrowRight size={16}/>} iconPosition="right">Đăng nhập</Button>
      </form><p className="text-xs text-slate-400 mt-7 leading-relaxed">Cần tài khoản hoặc đặt lại mật khẩu? Liên hệ quản trị nền tảng để được hỗ trợ.</p>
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
      </nav><div className="p-4 border-t border-orbit-border"><p className="text-sm text-slate-300 truncate" title={boot.user || ''}>{compact ? boot.user?.slice(0,2).toUpperCase() : boot.user}</p>{!compact && <p className="text-xs text-slate-500 mt-1">{boot.is_admin ? 'Platform Admin' : 'Tenant Owner'}</p>}</div>
    </motion.aside>
    <motion.div animate={{marginLeft: isMobile ? 0 : compact ? 72 : 256}} className="relative flex flex-col flex-1 min-w-0 h-screen" inert={isMobile && mobileOpen}>
      <header className="h-16 border-b border-orbit-border bg-orbit-surface/80 backdrop-blur-xl flex items-center px-4 sm:px-6 gap-3 shrink-0"><button id="nav-toggle" aria-label="Ẩn hoặc mở điều hướng" aria-expanded={isMobile ? mobileOpen : !collapsed} onClick={toggle} className="p-2 rounded-lg text-slate-400 hover:bg-white/5"><Menu size={19}/></button><span className="text-sm text-slate-400">Nền tảng</span><span className="text-slate-600">/</span><span className="text-sm text-slate-200 truncate">{location.pathname === '/register' ? 'Đăng ký' : 'Doanh nghiệp'}</span>
        <div className="ml-auto flex gap-2"><button aria-label={theme === 'dark' ? 'Chuyển sang giao diện sáng' : 'Chuyển sang giao diện tối'} onClick={toggleTheme} className="p-2 text-slate-400 rounded-lg hover:bg-white/5">{theme === 'dark' ? <Sun size={18}/> : <Moon size={18}/>}</button><button aria-label="Đăng xuất" title="Đăng xuất" onClick={async () => {try {await signOut(); await reload()} catch(err) {setError(message(err))}}} className="p-2 text-slate-400 rounded-lg hover:bg-white/5"><LogOut size={18}/></button></div>
      </header><main id="main-content" className="flex-1 min-h-0 overflow-y-auto">{error && <div className="px-6 pt-4"><ErrorBox text={error}/></div>}<Outlet/></main><footer className="border-t border-orbit-border bg-orbit-surface px-6 py-3 shrink-0"><Attribution/></footer>
    </motion.div>
  </div>
}

function Tenants() {
  const {boot} = useContext(Auth), navigate = useNavigate()
  const [data, setData] = useState<TenantList>(), [error, setError] = useState('')
  const load = useCallback(() => rpc<TenantList>('list_tenants', {limit: 100}).then(value => {setData(value); setError('')}).catch(err => {setData(undefined); setError(message(err))}), [])
  useEffect(() => {void load()}, [load])
  const active = data?.items.filter(x => x.lifecycle === 'Active').length || 0
  return <section className="platform-page"><div className="flex flex-wrap items-start justify-between gap-4 mb-7"><div><p className="text-xs text-orbit-primary-light font-medium mb-2">SMART HELPDESK PLATFORM</p><h1 className="platform-heading">{boot.is_admin ? 'Quản lý doanh nghiệp' : 'Doanh nghiệp của tôi'}</h1><p className="text-sm text-slate-400 mt-2">{boot.is_admin ? 'Theo dõi khởi tạo và quyền sử dụng trên nền tảng.' : 'Theo dõi trạng thái và truy cập không gian làm việc của bạn.'}</p></div><div className="flex gap-2"><Button variant="outline" aria-label="Tải lại danh sách" icon={<RefreshCw size={15}/>} onClick={() => void load()}>Tải lại</Button>{boot.can_register && <Button onClick={() => navigate('/register')} icon={<Plus size={15}/>}>Đăng ký doanh nghiệp</Button>}</div></div>
    {error && <ErrorBox text={error}/>}{!data ? !error && <Loading/> : <><div className="grid sm:grid-cols-3 gap-4 mb-6">{[['Doanh nghiệp', data.items.length], ['Đang hoạt động', active], ['Cần theo dõi', data.items.length - active]].map(([label, value]) => <Card key={label}><CardBody><p className="text-xs text-slate-400">{label}</p><p className="text-3xl font-semibold text-slate-100 mt-2">{value}</p></CardBody></Card>)}</div>
      {!data.items.length ? <Card><CardBody className="py-16 text-center"><Building2 className="mx-auto text-orbit-primary-light mb-4" size={32}/><h2 className="text-lg font-semibold text-slate-100">Chưa có doanh nghiệp</h2><p className="text-sm text-slate-400 mt-2 mb-5">Đăng ký doanh nghiệp đầu tiên để bắt đầu.</p><Button onClick={() => navigate('/register')}>Đăng ký doanh nghiệp</Button></CardBody></Card> : <Card><div className="overflow-x-auto"><table className="platform-table"><thead><tr><th>Doanh nghiệp</th><th>Trạng thái</th><th>Quyền sử dụng</th><th>Chủ sở hữu</th><th><span className="sr-only">Chi tiết</span></th></tr></thead><tbody>{data.items.map(tenant => <tr key={tenant.tenant_id}><td><Link className="font-medium text-slate-200 hover:text-orbit-primary-light" to={'/tenants/'+tenant.tenant_id}>{tenant.display_name}</Link><p className="text-xs text-slate-500 mt-1">{tenant.slug}</p></td><td><Status value={tenant.lifecycle}/></td><td><Status value={tenant.license_state}/></td><td className="text-slate-400">{tenant.owner}</td><td><Link aria-label={'Chi tiết '+tenant.display_name} to={'/tenants/'+tenant.tenant_id} className="text-orbit-primary-light"><ArrowRight size={17}/></Link></td></tr>)}</tbody></table></div></Card>}
      {boot.is_admin && data.items.length > 0 && <Card className="mt-6"><CardBody><h2 className="text-sm font-semibold text-slate-200 mb-5">Trạng thái hiện tại</h2><Suspense fallback={<Loading/>}><StateChart tenants={data.items} labels={labels}/></Suspense></CardBody></Card>}
    </>}
  </section>
}

function Register() {
  const {boot} = useContext(Auth), navigate = useNavigate()
  const [busy,setBusy]=useState(false),[error,setError]=useState('')
  const [intent,setIntent]=useState<{key:string;payload:Record<string,unknown>}>()
  return <section className="platform-page max-w-3xl"><Link to="/tenants" className="text-sm text-slate-400 inline-flex gap-2 items-center mb-6"><ArrowLeft size={14}/>Doanh nghiệp</Link><h1 className="platform-heading">Đăng ký doanh nghiệp</h1><p className="text-sm text-slate-400 mt-2 mb-7">Yêu cầu sẽ được quản trị nền tảng xác nhận trước khi khởi tạo.</p><Card><CardBody className="p-6"><form className="space-y-6" onSubmit={async event => {event.preventDefault(); if(busy)return; const form=new FormData(event.currentTarget); const next=intent || {key:crypto.randomUUID(),payload:{slug:String(form.get('slug')),display_name:String(form.get('display_name')),region:boot.region,profile:boot.profile}};setIntent(next);setBusy(true);setError('');try {const result=await rpc<MutationResult>('request_tenant',{payload:next.payload,idempotency_key:next.key},true);navigate('/tenants/'+result.tenant_id)}catch(err){setError(message(err));if(err instanceof ApiError && err.status<500)setIntent(undefined)}finally{setBusy(false)}}}>
      <Input label="Tên doanh nghiệp" id="company-name" name="display_name" required minLength={2} maxLength={100} disabled={busy || Boolean(intent)}/>
      <Input label="Mã doanh nghiệp" id="company-slug" name="slug" required pattern="[a-z][a-z0-9-]{2,39}" maxLength={40} hint="Ví dụ: bao-tri-minh-an. Mã được giữ riêng cho doanh nghiệp." disabled={busy || Boolean(intent)}/>
      <div className="rounded-lg bg-orbit-surface2 border border-orbit-border p-4"><p className="text-sm font-medium text-slate-200">Smart HelpDesk</p><p className="text-sm text-slate-400 mt-2 leading-relaxed">Đầy đủ các nghiệp vụ M01–M10. Quyền của từng tài khoản được quản trị trong không gian doanh nghiệp.</p></div>
      {error && <ErrorBox text={error}/>}<div className="flex items-center justify-end gap-3"><Link to="/tenants" className="text-sm text-slate-400">Quay lại</Link><Button type="submit" loading={busy} icon={<ArrowRight size={15}/>} iconPosition="right">{intent && error ? 'Gửi lại cùng yêu cầu' : 'Gửi đăng ký'}</Button></div>
    </form></CardBody></Card></section>
}

function Detail() {
  const {tenantId=''}=useParams(),{boot}=useContext(Auth)
  const [tenant,setTenant]=useState<Tenant>(),[operation,setOperation]=useState<Operation>(),[error,setError]=useState('')
  const [kind,setKind]=useState<Action>(),[busy,setBusy]=useState(false),[notice,setNotice]=useState('')
  const [intent,setIntent]=useState<{key:string;payload:Record<string,unknown>}>()
  const load=useCallback(async()=>{try{const item=await rpc<Tenant>('get_tenant',{tenant_id:tenantId});setTenant(item);if(item.operation_id)setOperation(await rpc<Operation>('get_operation',{operation_id:item.operation_id}));setError('')}catch(err){if(err instanceof ApiError && [401,403,404].includes(err.status)){setTenant(undefined);setOperation(undefined);setKind(undefined);setIntent(undefined)}setError(message(err))}},[tenantId])
  useEffect(()=>{setTenant(undefined);setOperation(undefined);setKind(undefined);setIntent(undefined);void load();const timer=setInterval(()=>void load(),2000);return()=>clearInterval(timer)},[load])
  if(!tenant)return <section className="platform-page">{error?<ErrorBox text={error}/>:<Loading/>}</section>
  const pending=operation?.status==='Queued'||operation?.status==='Running'
  return <section className="platform-page"><Link to="/tenants" className="text-sm text-slate-400 inline-flex gap-2 items-center mb-6"><ArrowLeft size={14}/>Doanh nghiệp</Link><div className="flex flex-wrap justify-between items-start gap-4 mb-7"><div><div className="flex items-center gap-3 mb-2"><h1 className="platform-heading">{tenant.display_name}</h1><Status value={tenant.lifecycle}/></div><p className="text-sm text-slate-400">{tenant.slug}</p></div>{tenant.site_url && <a target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 rounded-lg px-4 py-2 bg-orbit-primary text-white text-sm" href={tenant.site_url+'/desk'}><ExternalLink size={15}/>Mở không gian làm việc</a>}</div>
    {error&&<ErrorBox text={error}/>}<div className="grid lg:grid-cols-3 gap-6"><div className="lg:col-span-2 space-y-6"><Card><CardBody className="p-6"><h2 className="font-semibold text-slate-200 mb-5">Thông tin doanh nghiệp</h2><dl className="grid sm:grid-cols-2 gap-6"><div><dt className="platform-label">Chủ sở hữu</dt><dd className="platform-value">{tenant.owner}</dd></div><div><dt className="platform-label">Sản phẩm</dt><dd className="platform-value">Smart HelpDesk · M01–M10</dd></div><div><dt className="platform-label">Quyền sử dụng</dt><dd><Status value={tenant.license_state}/></dd></div><div><dt className="platform-label">Thời hạn</dt><dd className="platform-value">{tenant.valid_until?new Date(tenant.valid_until.replace(' ','T')+'Z').toLocaleString('vi-VN'):'Chưa ấn định thời hạn'}</dd></div></dl></CardBody></Card>
      <Card><CardBody className="p-6"><h2 className="font-semibold text-slate-200 mb-4">Quá trình khởi tạo</h2>{operation?<><div className="flex items-center justify-between"><p className="text-sm text-slate-400">{pending?'Hệ thống đang xử lý yêu cầu. Trang sẽ tự cập nhật.':'Trạng thái thao tác gần nhất'}</p><Status value={operation.status}/></div><ol className="mt-5 space-y-3">{operation.completed_steps.map(step=><li key={step} className="flex gap-3 items-center text-sm text-slate-300"><CheckCircle2 className="text-orbit-success" size={16}/>{{allocate:'Đã chuẩn bị không gian',install:'Đã cài đặt ứng dụng',bootstrap:'Đã cấu hình doanh nghiệp',verify:'Đã kiểm tra điều kiện',publish:'Đã cập nhật truy cập',enable:'Đã kích hoạt truy cập',disable:'Đã tạm ngưng truy cập',unpublish:'Đã ngừng công bố'}[step]||step}</li>)}</ol>{operation.error_code&&<p className="mt-4 text-sm text-orbit-danger">Cần kiểm tra: {operation.error_code}. Quản trị nền tảng sẽ xử lý yêu cầu.</p>}</>:<p className="text-sm text-slate-400">Đang chờ quản trị nền tảng xác nhận đăng ký.</p>}</CardBody></Card>
    </div><Card className="self-start"><CardBody className="p-6"><div className="flex gap-2 items-center mb-4"><ShieldCheck size={18} className="text-orbit-primary-light"/><h2 className="font-semibold text-slate-200">{boot.is_admin?'Quản trị quyền sử dụng':'Theo dõi yêu cầu'}</h2></div><p className="text-sm text-slate-400 leading-relaxed">{boot.is_admin?'Các thay đổi cần lý do và được lưu lịch sử xác nhận.':'Quản trị nền tảng xác nhận khởi tạo và kích hoạt doanh nghiệp. Bạn có thể theo dõi trạng thái tại đây.'}</p>
      {operation?.inspection&&<div className="mt-4 text-xs text-slate-400 break-all"><p>Bản kiểm tra dữ liệu: {operation.inspection.snapshot_hash}</p>{Object.entries(operation.inspection.business_counts).map(([name,count])=><p key={name}>{name}: {count}</p>)}</div>}
      {notice&&<p role="status" className="mt-4 text-sm text-orbit-success">{notice}</p>}
      {boot.is_admin&&<div className="space-y-2 mt-5">{tenant.actions.map(action=><Button key={action} className="w-full justify-start" variant={action==='suspend'||action==='decommission'?'destructive':'outline'} disabled={pending||busy} onClick={()=>{setKind(action);setIntent(undefined);setNotice('')}}>{actionLabels[action]}</Button>)}</div>}
      {kind&&<form className="space-y-4 mt-5 border-t border-orbit-border pt-5" onSubmit={async event=>{event.preventDefault();if(busy)return;const form=new FormData(event.currentTarget);const until=String(form.get('valid_until')||'');const next=intent||{key:crypto.randomUUID(),payload:{tenant_id:tenant.tenant_id,kind,expected_version:tenant.version,reason:String(form.get('reason')),...(until?{valid_until:new Date(until).toISOString()}:{}),reference:String(form.get('reference')||''),...(kind==='adopt'?{adoption_hash:String(form.get('adoption_hash')||'')}:{})}};setIntent(next);setBusy(true);try{await rpc<MutationResult>('request_operation',{payload:next.payload,idempotency_key:next.key},true);setKind(undefined);setIntent(undefined);setNotice('Backend đã tiếp nhận thao tác. Theo dõi trạng thái để biết khi hoàn tất.');await load()}catch(err){setError(message(err));if(err instanceof ApiError&&err.status<500)setIntent(undefined)}finally{setBusy(false)}}}>
        <h3 className="text-sm font-medium text-slate-200">{actionLabels[kind]}</h3><label className="platform-label" htmlFor="action-reason">Lý do xác nhận</label><textarea id="action-reason" name="reason" className="platform-textarea" minLength={5} maxLength={500} required disabled={busy||Boolean(intent)}/>
        {kind==='adopt'&&<Input label="Mã bản kiểm tra đã đối chiếu" id="adoption-hash" name="adoption_hash" required pattern="[a-f0-9]{64}" disabled={busy||Boolean(intent)}/>}
        {(kind==='activate'||kind==='renew'||kind==='resume')&&<><Input label="Thời hạn được xác nhận (nếu có)" id="license-until" name="valid_until" type="datetime-local" disabled={busy||Boolean(intent)}/><Input label="Tham chiếu xác nhận (nếu có)" id="license-reference" name="reference" maxLength={140} disabled={busy||Boolean(intent)}/></>}
        <div className="flex gap-2"><Button type="submit" loading={busy}>{intent?'Gửi lại cùng thao tác':'Xác nhận thao tác'}</Button><Button type="button" variant="ghost" disabled={busy} aria-label="Hủy thao tác" onClick={()=>{setKind(undefined);setIntent(undefined)}}><X size={16}/></Button></div>
      </form>}
    </CardBody></Card></div>
  </section>
}
