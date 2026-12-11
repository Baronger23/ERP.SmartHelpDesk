import {createContext,useCallback,useContext,useEffect,useRef,useState,type ReactNode} from 'react'
import {read,execute,resetTenantSession,setTenantCsrf,tenantSignOut,TenantError,type StaffEnvelope} from '@shd/frappe-client/staff'
import {fingerprint,forgetIntent,pendingIntent,prepareIntent,type Intent} from '@shd/frappe-client/intent'
import {setTimezone} from '@shd/frappe-client/format'
import {staffBoot,receipt,type StaffBoot} from '@shd/contracts/staff'
import type {Validator,Envelope} from '@shd/contracts'

export const Session=createContext<{boot:StaffBoot;mode:'operations'|'technician';reload:()=>Promise<void>;logout:()=>Promise<void>}>(null!)
export const useSession=()=>useContext(Session)
export function useData<T>(method:string,check:Validator<T>,payload:Record<string,unknown>={},paged=false){
  const key=JSON.stringify(payload),[version,setVersion]=useState(0),[data,setData]=useState<StaffEnvelope<T>>(),[error,setError]=useState<unknown>()
  useEffect(()=>{let active=true;setData(undefined);setError(undefined);read(method,check,JSON.parse(key),paged).then(v=>{if(active)setData(v)}).catch(e=>{if(active)setError(e)});return()=>{active=false}},[method,check,key,paged,version])
  return{data,error,reload:useCallback(()=>setVersion(x=>x+1),[])}
}
export function useIdentity(){
  const [boot,setBoot]=useState<StaffBoot>(),[error,setError]=useState<unknown>(),generation=useRef(0),pending=useRef<Promise<void>|null>(null),previous=useRef<string|null|undefined>(undefined)
  const reload=useCallback(async()=>{if(pending.current)return pending.current;const at=generation.current
    const job=(async()=>{try{const v=(await read('bootstrap',staffBoot)).data;if(at!==generation.current)return;if(previous.current!==undefined&&previous.current!==v.user)resetTenantSession();previous.current=v.user;setTenantCsrf(v.csrf_token);setTimezone(v.timezone);setBoot(v);setError(undefined)}catch(e){if(at!==generation.current)return;resetTenantSession();setBoot(undefined);setError(e)}})()
    pending.current=job;try{await job}finally{if(pending.current===job)pending.current=null}
  },[])
  useEffect(()=>{const check=()=>void reload(),visible=()=>{if(document.visibilityState==='visible')check()};check();window.addEventListener('focus',check);window.addEventListener('pageshow',check);window.addEventListener('shd-tenant-session-check',check);document.addEventListener('visibilitychange',visible);const timer=setInterval(check,60000);return()=>{clearInterval(timer);window.removeEventListener('focus',check);window.removeEventListener('pageshow',check);window.removeEventListener('shd-tenant-session-check',check);document.removeEventListener('visibilitychange',visible)}},[reload])
  useEffect(()=>{const channel=new BroadcastChannel('shd-tenant-session');const invalidate=(announce:boolean)=>{if(announce)channel.postMessage('changed');generation.current++;resetTenantSession();setBoot(undefined);setError(undefined);pending.current=null;void reload()};const local=()=>invalidate(true);channel.onmessage=e=>{if(e.data==='changed')invalidate(false)};window.addEventListener('shd-tenant-auth-changed',local);return()=>{channel.close();window.removeEventListener('shd-tenant-auth-changed',local)}},[reload])
  const logout=async()=>{await tenantSignOut();setBoot(undefined);await reload()}
  return{boot,error,reload,logout}
}
export function useMutation(){
  const {boot,mode}=useSession(),guard=useRef(false),intent=useRef<{key:string;command:string;payload:Record<string,unknown>;actor:string}|undefined>(undefined)
  const [busy,setBusy]=useState(false),[locked,setLocked]=useState(false),[error,setError]=useState<unknown>()
  const run=async(command:string,payload:Record<string,unknown>,timeFields:string[]=[]):Promise<unknown>=>{
    if(guard.current)return;guard.current=true;setBusy(true);setError(undefined)
    try{
      if(!intent.current){
        const clock=await read('bootstrap',staffBoot)
        if(clock.data.user!==boot.user||!(mode==='operations'?clock.data.can_ops:clock.data.can_tech))throw new TenantError('SESSION_CHANGED',401)
        const meta=await prepareIntent(command,payload,boot.user!,clock.observed_at)
        intent.current={key:meta.key,command,actor:meta.actor,payload:Object.freeze({...payload,...Object.fromEntries(timeFields.map(k=>[k,meta.occurred_at]))})}
      }
      setLocked(true);const v=await execute(intent.current.command,intent.current.payload,intent.current.key,boot.commands.map(x=>x.command))
      forgetIntent(intent.current.actor);intent.current=undefined;setLocked(false);return v
    }catch(e){setError(e);if(e instanceof TenantError&&[400,409,417].includes(e.status)){if(intent.current)forgetIntent(intent.current.actor);intent.current=undefined;setLocked(false)}}
    finally{guard.current=false;setBusy(false)}
  }
  return{run,busy,locked,error}
}
export function useRecovery(){
  const {boot}=useSession(),[actor,setActor]=useState<string>(),[pending,setPending]=useState<Intent>(),[error,setError]=useState<unknown>(),[result,setResult]=useState<unknown>()
  useEffect(()=>{let active=true;void fingerprint(boot.user).then(v=>{if(active)setActor(v)});return()=>{active=false}},[boot.user])
  const check=useCallback(async()=>{if(!actor)return;const p=pendingIntent(actor);if(!p){setPending(undefined);return}try{const v=(await read('command_outcome',receipt,{command:p.command,idempotency_key:p.key})).data;if(pendingIntent(actor)?.key!==p.key)return;if(v.status==='Applied'){forgetIntent(actor);setPending(undefined);setResult(v.result);window.dispatchEvent(new Event('shd-workspace-refresh'))}else setPending(p)}catch(e){setError(e)}},[actor])
  useEffect(()=>{void check();const change=()=>setPending(actor?pendingIntent(actor):undefined);window.addEventListener('shd-intent-changed',change);return()=>window.removeEventListener('shd-intent-changed',change)},[actor,check])
  return{pending,error,result,check}
}
export function RefreshBoundary({children}:{children:ReactNode}){const [version,setVersion]=useState(0);useEffect(()=>{const f=()=>setVersion(v=>v+1);window.addEventListener('shd-workspace-refresh',f);return()=>window.removeEventListener('shd-workspace-refresh',f)},[]);return <div key={version}>{children}</div>}
