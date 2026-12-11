import {useEffect, useRef} from 'react'

// Capture the dialog itself before React clears its ref on unmount. Native
// modal dialogs provide focus containment and make background content inert.
export function useDialogFocus() {
  const ref=useRef<HTMLDialogElement>(null)
  useEffect(()=>{
    const dialog=ref.current!, trigger=document.activeElement
    dialog.showModal()
    const contain=(event:KeyboardEvent)=>{
      if(event.key!=='Tab')return
      const controls=[...dialog.querySelectorAll<HTMLElement>('a[href],button,input,select,textarea,[tabindex]')]
        .filter(el=>!el.matches(':disabled,[inert],[tabindex="-1"],input[type="hidden"]')&&el.getClientRects().length>0)
      const first=controls[0],last=controls.at(-1),active=document.activeElement
      if(!first){event.preventDefault();dialog.focus();return}
      if(event.shiftKey&&(active===first||active===dialog||!dialog.contains(active))){event.preventDefault();last!.focus()}
      else if(!event.shiftKey&&(active===last||active===dialog||!dialog.contains(active))){event.preventDefault();first.focus()}
    }
    dialog.addEventListener('keydown',contain)
    return ()=>{
      dialog.removeEventListener('keydown',contain)
      dialog.close()
      if(trigger instanceof HTMLElement && trigger.isConnected) trigger.focus({preventScroll:true})
    }
  },[])
  return ref
}
