import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button, Input } from '@shd/ui'
import { rpc } from '@shd/frappe-client'

type Challenge = { challenge_id: string; expires_in: number; resend_after: number }

function PasswordFields({ disabled }: { disabled: boolean }) {
  return <>
    <Input id="signup-password" label="Mật khẩu" name="password" type="password" autoComplete="new-password" minLength={12} maxLength={128} hint="Tối thiểu 12 ký tự." required disabled={disabled}/>
    <Input id="signup-confirm" label="Nhập lại mật khẩu" name="confirm_password" type="password" autoComplete="new-password" minLength={12} maxLength={128} required disabled={disabled}/>
  </>
}

export function Signup({ formatError, demoWithoutVerification }: { formatError: (error: unknown) => string; demoWithoutVerification: boolean }) {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [challenge, setChallenge] = useState<Challenge>()
  const [retryAt, setRetryAt] = useState(0)
  const [resendSeconds, setResendSeconds] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!retryAt) return
    const tick = () => setResendSeconds(Math.max(0, Math.ceil((retryAt - Date.now()) / 1000)))
    tick()
    const timer = window.setInterval(tick, 1000)
    return () => window.clearInterval(timer)
  }, [retryAt])

  async function sendCode() {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      const issued = await rpc<Challenge>('start_console_signup', { email, full_name: fullName }, true)
      setChallenge(issued)
      setResendSeconds(issued.resend_after)
      setRetryAt(Date.now() + issued.resend_after * 1000)
    } catch (failure) {
      setError(formatError(failure))
    } finally {
      setBusy(false)
    }
  }

  async function completeSignup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if ((!demoWithoutVerification && !challenge) || busy) return
    const fields = new FormData(event.currentTarget)
    const password = String(fields.get('password'))
    if (password !== fields.get('confirm_password')) {
      setError('Hai mật khẩu chưa khớp.')
      return
    }
    setBusy(true)
    setError('')
    try {
      if (demoWithoutVerification) {
        await rpc('complete_demo_console_signup', { email, full_name: fullName, password }, true)
      } else if (challenge) {
        await rpc('verify_console_signup', {
          challenge_id: challenge.challenge_id, code: String(fields.get('code')), password,
        }, true)
      }
      const signupMessage = demoWithoutVerification
        ? 'Tài khoản demo đã được tạo. Đăng nhập để gửi yêu cầu tạo site.'
        : 'Email đã được xác minh. Đăng nhập để gửi yêu cầu tạo site.'
      navigate('/sign-in', { replace: true, state: { signupMessage, email: email.trim().toLowerCase() } })
    } catch (failure) {
      setError(formatError(failure))
    } finally {
      setBusy(false)
    }
  }

  return <main className="min-h-screen grid place-items-center bg-orbit-bg px-6 py-12">
    <section className="w-full max-w-md rounded-2xl border border-orbit-border bg-orbit-surface p-6 sm:p-8">
      <Link to="/sign-in" className="text-sm font-medium text-orbit-primary-light">Smart HelpDesk Console</Link>
      <h1 className="mt-5 text-2xl font-semibold text-slate-100">{challenge ? 'Xác minh email' : 'Tạo tài khoản Console'}</h1>
      <p className="mt-2 text-sm text-slate-300">
        {challenge
          ? <>Nhập mã 8 chữ số đã gửi đến <strong>{email}</strong>. Mã có hiệu lực trong {challenge.expires_in / 60} phút.</>
          : demoWithoutVerification
            ? 'Dùng email mẫu thuộc example.invalid để tạo tài khoản demo và gửi yêu cầu tạo site.'
            : 'Xác minh email để đăng nhập Console và gửi yêu cầu tạo site cho doanh nghiệp.'}
      </p>
      {error && <p role="alert" className="mt-5 rounded-lg border border-orbit-danger/20 bg-orbit-danger/10 px-4 py-3 text-sm">{error}</p>}
      {challenge ? <form key={challenge.challenge_id} className="mt-6 space-y-5" onSubmit={completeSignup}>
        <Input id="signup-code" label="Mã xác minh" name="code" autoComplete="one-time-code" inputMode="numeric" maxLength={8} pattern="[0-9]{8}" required disabled={busy}/>
        <PasswordFields disabled={busy}/>
        <Button className="w-full" type="submit" loading={busy}>Xác minh và tạo tài khoản</Button>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Button type="button" variant="ghost" disabled={busy} onClick={() => { setChallenge(undefined); setError('') }}>Đổi email</Button>
          <Button type="button" variant="ghost" disabled={busy || resendSeconds > 0} onClick={() => void sendCode()}>
            {resendSeconds > 0 ? 'Gửi lại sau ' + resendSeconds + ' giây' : 'Gửi lại mã'}
          </Button>
        </div>
      </form> : <form className="mt-6 space-y-5" onSubmit={demoWithoutVerification ? completeSignup : event => { event.preventDefault(); void sendCode() }}>
        <Input id="signup-name" label="Họ và tên" name="full_name" autoComplete="name" value={fullName} onChange={event => setFullName(event.target.value)} minLength={2} maxLength={100} required disabled={busy}/>
        <Input id="signup-email" label="Email" name="email" type="email" autoComplete="email" value={email} onChange={event => setEmail(event.target.value)} maxLength={140} required disabled={busy}/>
        {demoWithoutVerification&&<PasswordFields disabled={busy}/>}
        <Button className="w-full" type="submit" loading={busy}>{demoWithoutVerification ? 'Tạo tài khoản demo' : 'Gửi mã xác minh'}</Button>
      </form>}
      <p className="mt-6 text-sm text-slate-300"><Link to="/sign-in" className="text-orbit-primary-light">Quay lại đăng nhập</Link></p>
    </section>
  </main>
}
