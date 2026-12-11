import {Component,lazy,Suspense,useCallback,useEffect,useRef,useState,type ReactNode} from 'react'
import {Link,NavLink,Navigate,Outlet,Route,Routes,useLocation} from 'react-router-dom'
import {Home,ClipboardList,CalendarDays,Wrench,Users,Package,ShoppingCart,Wallet,BarChart3,BookOpen,Shield,Bell,Menu,X,Sun,Moon,LogOut,UserRound,Bot} from 'lucide-react'
import {Input} from '@shd/ui'
import {Button} from './button'
import {useTheme} from '@shd/ui/theme'
import {useSidebarState} from '@shd/ui/sidebar'
import {tenantSignIn} from '@shd/frappe-client/staff'
import {useIdentity,Session,useSession,useRecovery,RefreshBoundary} from './runtime'
import {Title,Loading,ErrorBox,NativeLink,recordPath} from './components'
const Overview=lazy(()=>import('./Overview'))
const Dispatch=lazy(()=>import('./Dispatch'))
const TechnicianHome=lazy(()=>import('./Technician'))
const TechnicianWork=lazy(()=>import('./Technician').then(x=>({default:x.TechnicianWork})))
const RecordPage=lazy(()=>import('./Records').then(x=>({default:x.RecordPage})))
const Records=lazy(()=>import('./Records').then(x=>({default:x.Records})))
// Named lazy exports keep the module behind role-aware routes.
const Service=lazy(()=>import('./Modules').then(x=>({default:x.Service})))
const Inventory=lazy(()=>import('./Modules').then(x=>({default:x.Inventory})))
const Procurement=lazy(()=>import('./Modules').then(x=>({default:x.Procurement})))
const Finance=lazy(()=>import('./Modules').then(x=>({default:x.Finance})))
const Reports=lazy(()=>import('./Modules').then(x=>({default:x.Reports})))
const Knowledge=lazy(()=>import('./Modules').then(x=>({default:x.Knowledge})))
const AI=lazy(()=>import('./AI'))
const Notifications=lazy(()=>import('./Modules').then(x=>({default:x.Notifications})))
const Masters=lazy(()=>import('./Modules').then(x=>({default:x.Masters})))
class ScreenBoundary extends Component<{children:ReactNode},{failed:boolean}>{
 state={failed:false}
 static getDerivedStateFromError(){return {failed:true}}
 render(){return this.state.failed?<section role="alert" className="erp-error"><h1>Chưa mở được màn hình</h1><p>Kiểm tra kết nối rồi tải lại ứng dụng. Lượt gửi chưa xác nhận vẫn được giữ để tra kết quả sau khi đăng nhập.</p><Button className="mt-4" onClick={()=>window.location.reload()}>Tải lại ứng dụng</Button></section>:this.props.children}
}
export function Workspace({mode}:{mode:'operations'|'technician'}){
 const identity=useIdentity();useTheme()
 if(!identity.boot)return <main className="erp-page">{identity.error?<ErrorBox error={identity.error} retry={()=>void identity.reload()}/>:<Loading/>}</main>
 const boot=identity.boot,allowed=mode==='operations'?boot.can_ops:boot.can_tech
 return <Session.Provider value={{boot,mode,reload:identity.reload,logout:identity.logout}}><ScreenBoundary key={boot.user}><Routes key={[boot.user,boot.authority_epoch,boot.can_ops,boot.can_tech,...boot.roles].join('|')}>
 <Route path="sign-in" element={allowed?<Navigate to="/" replace/>:<Login/>}/>
 <Route element={allowed?<Layout/>:boot.user?<Denied/>:<Navigate to="/sign-in" replace/>}>
 <Route index element={mode==='operations'?<Overview/>:<TechnicianHome/>}/>
 <Route path="service" element={<Cap name="service"><Service/></Cap>}/>
 <Route path="dispatch" element={<Cap name="dispatch"><Dispatch/></Cap>}/>
 <Route path="schedule" element={<Dispatch/>}/>
 <Route path="work/:name" element={<TechnicianWork/>}/>
 <Route path="records/:doctype" element={<Records/>}/><Route path="records/:doctype/:name" element={<RecordPage/>}/>
 <Route path="customers" element={<Cap name="masters"><Masters kind="customers"/></Cap>}/>
 <Route path="assets" element={<Cap name="masters"><Masters kind="assets"/></Cap>}/>
 <Route path="maintenance" element={<Cap name="service"><Masters kind="maintenance"/></Cap>}/>
 <Route path="inventory" element={<Cap name="inventory"><Inventory/></Cap>}/>
 <Route path="procurement" element={<Cap name="procurement"><Procurement/></Cap>}/>
 <Route path="finance" element={<Cap name="finance"><Finance/></Cap>}/>
 <Route path="reports" element={<Cap name="kpi"><Reports/></Cap>}/>
 <Route path="knowledge" element={<Cap name="knowledge"><Knowledge/></Cap>}/>
 <Route path="ai" element={<Cap name="ai"><AI/></Cap>}/>
 <Route path="administration" element={<Cap name="administration"><Masters kind="administration"/></Cap>}/>
 <Route path="notifications" element={<Notifications/>}/><Route path="account" element={<Account/>}/>
 <Route path="*" element={<><Title title="Không tìm thấy trang"/><Link to="/">Về không gian làm việc</Link></>}/>
 </Route></Routes></ScreenBoundary></Session.Provider>
}
function Cap({name,children}:{name:string;children:ReactNode}){return useSession().boot.capabilities.includes(name)?children:<Denied/>}
function Login(){
 const {boot,reload,mode}=useSession(),[busy,setBusy]=useState(false),[error,setError]=useState<unknown>(),guard=useRef(false)
 if(boot.user)return <Denied/>
 return <div className="erp-login"><aside><Brand/><div><p className="erp-eyebrow">SMART HELPDESK · M01–M10</p><h2>{mode==='operations'?'Điều phối rõ ràng.\nDịch vụ xuyên suốt.':'Công việc trong tầm tay.\nBằng chứng tại hiện trường.'}</h2><p>Đúng doanh nghiệp, đúng quyền, cùng hồ sơ nghiệp vụ với ERPNext.</p></div><Attribution/></aside><main><div><Brand/><h1>Đăng nhập {mode==='operations'?'tác nghiệp':'kỹ thuật viên'}</h1><p className="text-sm text-slate-400 mt-3 mb-7">Dùng tài khoản tại doanh nghiệp trên hostname hiện tại.</p><form className="space-y-5" onSubmit={async e=>{e.preventDefault();if(guard.current)return;guard.current=true;setBusy(true);setError(undefined);const f=new FormData(e.currentTarget);try{await tenantSignIn(String(f.get('email')),String(f.get('password')));await reload()}catch(e){setError(e)}finally{guard.current=false;setBusy(false)}}}><Input id="workspace-email" label="Email" name="email" type="email" autoComplete="username" required/><Input id="workspace-password" label="Mật khẩu" name="password" type="password" autoComplete="current-password" required/>{Boolean(error)&&<ErrorBox error={error}/>}<Button className="w-full" type="submit" loading={busy}>Đăng nhập</Button></form></div></main></div>
}
function Denied(){const {logout}=useSession(),[error,setError]=useState<unknown>();return <main className="erp-page"><Title title="Tài khoản chưa có quyền cho khu vực này" description="Vai trò, scope và trạng thái rollout được kiểm tại máy chủ. Liên hệ quản trị doanh nghiệp nếu cần thay đổi."/><a href="/portal/" className="erp-native">Mở Customer Portal</a><Button className="mt-5" onClick={()=>void logout().catch(setError)}>Đăng xuất</Button>{Boolean(error)&&<ErrorBox error={error}/>}</main>}
function Brand(){const {boot}=useSession();return <div className="erp-brand"><span><Wrench size={20}/></span><div>Smart HelpDesk<small>{boot.tenant_label}</small></div></div>}
function Attribution(){return <p className="text-xs text-slate-500">UI từ Orbit · <a href="https://themewagon.com/themes/orbit/" target="_blank" rel="noreferrer">Benjamin Njami / ThemeWagon</a></p>}
const opsNav=[['/','Tổng quan',Home,''],['/service','Dịch vụ & SLA',ClipboardList,'service'],['/dispatch','Điều phối',CalendarDays,'dispatch'],['/customers','Khách hàng & hợp đồng',Users,'masters'],['/assets','Thiết bị',Wrench,'masters'],['/maintenance','Bảo trì định kỳ',CalendarDays,'service'],['/inventory','Vật tư',Package,'inventory'],['/procurement','Mua hàng',ShoppingCart,'procurement'],['/finance','Tài chính',Wallet,'finance'],['/reports','KPI & báo cáo',BarChart3,'kpi'],['/knowledge','Tri thức',BookOpen,'knowledge'],['/administration','Quyền & danh mục',Shield,'administration']] as const
const techNav=[['/','Công việc của tôi',Wrench,''],['/schedule','Lịch của tôi',CalendarDays,''],['/knowledge','Tri thức',BookOpen,'knowledge']] as const
function Layout(){
 const {boot,mode,logout}=useSession(),{theme,toggle:toggleTheme}=useTheme(),{isMobile,mobileOpen,collapsed,toggle,closeMobile}=useSidebarState(),location=useLocation(),compact=collapsed&&!isMobile,[error,setError]=useState<unknown>()
 const close=useCallback(()=>{closeMobile();requestAnimationFrame(()=>document.getElementById('erp-nav-toggle')?.focus())},[closeMobile])
 useEffect(()=>{if(!isMobile||!mobileOpen)return;const nav=document.getElementById('erp-sidebar')!,items=[...nav.querySelectorAll<HTMLElement>('button,a')];items[0]?.focus();const key=(e:KeyboardEvent)=>{if(e.key==='Escape'){e.preventDefault();close()}if(e.key==='Tab'){const first=items[0],last=items.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus()}}};document.addEventListener('keydown',key);return()=>document.removeEventListener('keydown',key)},[isMobile,mobileOpen,close])
 useEffect(()=>{closeMobile();const main=document.getElementById('erp-main');main?.scrollTo(0,0)},[location.pathname,closeMobile])
 const nav=[...(mode==='operations'?opsNav:techNav),['/ai','Trợ lý AI',Bot,'ai'] as const]
 return <div className={'erp-root '+(mode==='technician'?'erp-technician':'')}><a className="erp-skip" href="#erp-main">Đến nội dung</a>{isMobile&&mobileOpen&&<button tabIndex={-1} aria-label="Đóng điều hướng" className="erp-backdrop" onClick={close}/>}
 <aside id="erp-sidebar" className="erp-sidebar" aria-label="Điều hướng tác nghiệp" inert={isMobile&&!mobileOpen} style={{width:compact?76:264,transform:isMobile&&!mobileOpen?'translateX(-100%)':undefined}}>
 <div className="erp-sidebar-brand">{compact?<Wrench/>:<Brand/>}{isMobile&&<Button size="icon" variant="ghost" aria-label="Đóng điều hướng" onClick={close}><X size={18}/></Button>}</div>
 <nav>{nav.filter(([, , ,cap])=>!cap||boot.capabilities.includes(cap)).map(([path,title,Icon])=><NavLink key={path} to={path} end={path==='/'} className={({isActive})=>'erp-nav '+(isActive?'active':'')} title={compact?title:undefined} onClick={closeMobile}><Icon size={19}/><span className={compact?'sr-only':''}>{title}</span></NavLink>)}<NavLink className="erp-nav" to="/notifications" onClick={closeMobile}><Bell size={19}/><span className={compact?'sr-only':''}>Cảnh báo</span></NavLink><NavLink className="erp-nav" to="/account" onClick={closeMobile}><UserRound size={19}/><span className={compact?'sr-only':''}>Tài khoản</span></NavLink></nav>
 <div className="erp-sidebar-footer">{!compact&&<><a href={mode==='technician'?'/shd_work':'/desk/smart-helpdesk'}>Giao diện hiện tại</a>{mode==='operations'&&boot.can_tech&&<a href="/tech/">Khu vực kỹ thuật viên</a>}{mode==='technician'&&boot.can_ops&&<a href="/ops/">Khu vực tác nghiệp</a>}</>}</div></aside>
 <div className="erp-shell" inert={isMobile&&mobileOpen} style={{marginLeft:isMobile?0:compact?76:264}}><header className="erp-topbar"><div className="flex items-center gap-3 min-w-0"><Button id="erp-nav-toggle" size="icon" variant="ghost" aria-label="Mở điều hướng" aria-controls="erp-sidebar" aria-expanded={isMobile?mobileOpen:!collapsed} onClick={toggle}><Menu size={19}/></Button><div className="min-w-0"><p className="font-medium text-sm">{mode==='operations'?'Không gian tác nghiệp':'Kỹ thuật hiện trường'}</p><p className="text-xs text-slate-500 truncate">{locationHost()}</p></div></div><div className="flex items-center gap-1"><Button size="icon" variant="ghost" aria-label={theme==='dark'?'Chế độ sáng':'Chế độ tối'} onClick={toggleTheme}>{theme==='dark'?<Sun size={18}/>:<Moon size={18}/>}</Button><Button size="icon" variant="ghost" aria-label="Đăng xuất" onClick={()=>void logout().catch(setError)}><LogOut size={18}/></Button></div></header>
 <main id="erp-main" tabIndex={-1}><div className="erp-page">{Boolean(error)&&<ErrorBox error={error}/>}<Recovery/><Suspense fallback={<Loading/>}><RefreshBoundary><Outlet key={location.pathname}/></RefreshBoundary></Suspense></div><footer className="erp-footer"><Attribution/><span>{boot.full_name}</span></footer></main></div></div>
}
function locationHost(){return window.location.hostname}
function Recovery(){const {pending,error,result,check}=useRecovery();return <>{pending&&<div role="status" className="erp-callout mb-6"><p>Còn lượt gửi chưa xác nhận. Giữ nguyên nội dung và kiểm tra receipt trước khi gửi thao tác mới.</p><Button variant="outline" className="mt-3" onClick={()=>void check()}>Kiểm tra lượt gửi</Button>{Boolean(error)&&<ErrorBox error={error}/>}</div>}{result&&typeof result==='object'&&'name'in result&&'doctype'in result&&typeof result.name==='string'&&typeof result.doctype==='string'&&<div role="status" className="erp-success mb-5">Đã khôi phục kết quả lượt gửi trước. {result.doctype.startsWith('SHD ')?<Link to={recordPath(result.doctype,result.name)}>Mở {result.name}</Link>:<NativeLink doctype={result.doctype} name={result.name}/>}</div>}</>}
function Account(){const {boot}=useSession();return <><Title title="Tài khoản trong doanh nghiệp"/><dl className="erp-facts"><div><dt>Họ tên</dt><dd>{boot.full_name}</dd></div><div><dt>Email</dt><dd>{boot.user}</dd></div><div><dt>Timezone</dt><dd>{boot.timezone}</dd></div><div><dt>Vai trò</dt><dd>{boot.roles.filter(x=>x.startsWith('AIS ')).join(' · ')}</dd></div></dl><p className="text-sm text-slate-400 mt-6">Quyền được xác minh lại tại từng API và command. Tài khoản Control Plane là realm riêng.</p></>}
