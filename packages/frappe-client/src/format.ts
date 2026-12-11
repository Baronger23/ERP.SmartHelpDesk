let timezone='UTC'
export function setTimezone(value:string){
  // Presentation only; this never selects a site or affects command timestamps.
  new Intl.DateTimeFormat('vi-VN',{timeZone:value});timezone=value
}
export function date(value:string|null|undefined){return value?new Date(value).toLocaleString('vi-VN',{timeZone:timezone}):'Chưa xác định'}
/** Preserve server decimal strings, including amounts beyond Number.MAX_SAFE_INTEGER. */
export function decimal(value:string){
  const match=/^([+-]?)(\d+)(?:\.(\d+))?$/.exec(value)
  if(!match)return value // Exact scientific notation remains exact, never coerced to binary float.
  const fraction=(match[3]||'').replace(/0+$/,'')
  return match[1]+match[2].replace(/\B(?=(\d{3})+(?!\d))/g,'.')+(fraction?','+fraction:'')
}
