import {forwardRef,type ComponentProps} from 'react'
import {Button as OrbitButton} from '@shd/ui'
/** Auxiliary actions inside forms never submit unless explicitly requested. */
export const Button=forwardRef<HTMLButtonElement,ComponentProps<typeof OrbitButton>>((props,ref)=><OrbitButton type="button" {...props} ref={ref}/>)
Button.displayName='WorkspaceButton'
