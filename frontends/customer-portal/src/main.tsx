import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import '@shd/ui/orbit.css'
import './portal.css'
import App from './App'
createRoot(document.getElementById('root')!).render(<BrowserRouter basename="/portal"><App/></BrowserRouter>)
