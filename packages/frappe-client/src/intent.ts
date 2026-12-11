/** Only opaque intent metadata in sessionStorage; never passwords or business payloads. */
export interface Intent { key: string; command: string; fingerprint: string; occurred_at: string; actor: string }
export const storageKey='shd-portal-pending-intent'
export async function fingerprint(value: unknown) {const bytes=new TextEncoder().encode(JSON.stringify(value));return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).map(x=>x.toString(16).padStart(2,'0')).join('')}
export function pendingIntent(actor?:string): Intent | undefined {try{const key=actor?storageKey+':'+actor:storageKey,raw=sessionStorage.getItem(key)||sessionStorage.getItem(storageKey);if(!raw)return;const p=JSON.parse(raw);if(typeof p.key==='string'&&typeof p.command==='string'&&typeof p.fingerprint==='string'&&typeof p.occurred_at==='string'&&typeof p.actor==='string'&&(!actor||p.actor===actor))return p}catch{/* storage disabled/corrupt: memory still protects retry */}}
export function forgetIntent(actor?:string){const current=pendingIntent(),owner=actor||current?.actor;if(owner)sessionStorage.removeItem(storageKey+':'+owner);if(!actor||current?.actor===actor)sessionStorage.removeItem(storageKey);window.dispatchEvent(new Event('shd-intent-changed'))}
export async function prepareIntent(command: string, payload: Record<string,unknown>, actor: string, serverTime: string): Promise<Intent> {
  // Preserve metadata from the earlier single-intent representation as well.
  const previous=pendingIntent()
  if(previous)sessionStorage.setItem(storageKey+':'+previous.actor,JSON.stringify(previous))
  const hash=await fingerprint(payload),owner=await fingerprint(actor),existing=pendingIntent(owner)
  if(existing){if(existing.command!==command||existing.fingerprint!==hash)throw Error('PENDING_INTENT');sessionStorage.setItem(storageKey,JSON.stringify(existing));return Object.freeze(existing)}
  if(!Number.isFinite(Date.parse(serverTime)))throw Error('INVALID_SERVER_TIME')
  const intent=Object.freeze({key:crypto.randomUUID(),command,fingerprint:hash,occurred_at:serverTime,actor:owner})
  sessionStorage.setItem(storageKey+':'+owner,JSON.stringify(intent));sessionStorage.setItem(storageKey,JSON.stringify(intent));window.dispatchEvent(new Event('shd-intent-changed'));return intent
}
