import { createContext, useContext } from 'react'
import type { Bootstrap } from '@shd/contracts'
export const Session=createContext<{boot:Bootstrap;reload:()=>Promise<void>;logout:()=>Promise<void>}>(null!)
export const useSession=()=>useContext(Session)
