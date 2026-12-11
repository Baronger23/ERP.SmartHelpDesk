import { useCallback, useEffect, useState } from 'react'
import { query } from '@shd/frappe-client/tenant'
import type { Envelope, Validator } from '@shd/contracts'

/** No persistent data cache. Cleanup drops old-route/account responses. */
export function useQuery<T>(method: string, check: Validator<T>, payload: Record<string,unknown>={}, paginated=false) {
  const key=JSON.stringify(payload),[version,setVersion]=useState(0),[data,setData]=useState<Envelope<T>>(),[error,setError]=useState<unknown>()
  useEffect(()=>{let active=true;setData(undefined);setError(undefined);query(method,check,JSON.parse(key),paginated).then(value=>{if(active)setData(value)}).catch(err=>{if(active)setError(err)});return()=>{active=false}},[method,check,key,paginated,version])
  return {data,error,reload:useCallback(()=>setVersion(v=>v+1),[])}
}
