import { useRef, useState } from 'react'
import { execute, query, TenantError } from '@shd/frappe-client/tenant'
import { bootstrap, type CommandResult } from '@shd/contracts'
import { forgetIntent, prepareIntent } from '../lib/intent'
import { useSession } from '../lib/session'

export function useCommand() {
  const {boot}=useSession(),guard=useRef(false),intent=useRef<{key:string;command:string;payload:Record<string,unknown>}|undefined>(undefined)
  const [busy,setBusy]=useState(false),[locked,setLocked]=useState(false),[error,setError]=useState<unknown>()
  const run=async(command:string,base:Record<string,unknown>,time?:'intake'|'accept'):Promise<CommandResult|undefined>=>{
    if(guard.current)return;guard.current=true;setBusy(true);setError(undefined)
    try {
      if(!intent.current){
        // Capture the real tenant server time at intent creation. This preserves
        // native future-event validation despite device clock skew; retry never
        // refreshes the timestamp or payload of an existing intent.
        const clock=await query('bootstrap',bootstrap)
        if(clock.data.user!==boot.user||!clock.data.can_access)throw new TenantError('SESSION_CHANGED',401)
        const next=await prepareIntent(command,base,boot.user!,clock.observed_at)
        intent.current={key:next.key,command,payload:Object.freeze({...base,...(time==='intake'?{reported_at:next.occurred_at,received_at:next.occurred_at}:time==='accept'?{occurred_at:next.occurred_at}:{})})}
      }
      setLocked(true)
      const value=await execute(intent.current.command,intent.current.payload,intent.current.key)
      forgetIntent();intent.current=undefined;setLocked(false);return value
    } catch(err){setError(err);if(err instanceof TenantError&&[400,409,417].includes(err.status)){forgetIntent();intent.current=undefined;setLocked(false)}}
    finally{guard.current=false;setBusy(false)}
  }
  return {run,busy,locked,error}
}
