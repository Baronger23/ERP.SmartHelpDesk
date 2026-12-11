import {createRoot} from 'react-dom/client'
import {BrowserRouter} from 'react-router-dom'
import {Workspace} from '@shd/erp-workspace'
import '@shd/erp-workspace/style.css'
createRoot(document.getElementById('root')!).render(<BrowserRouter basename="/tech"><Workspace mode="technician"/></BrowserRouter>)
