import { useEffect } from 'react'
import { useLanguage } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import { api } from '../shared/api'
import { Loading, useData } from '../shared/form'

interface Message { id: number; booking_id: number; name: string; mobile: string; body: string; status: 'queued' | 'sent' | 'manual' | 'failed' | 'done'; error: string; whatsapp_ok: boolean }

const STATE = { queued: msg('Sending'), sent: msg('Sent'), manual: msg('To send'), failed: msg('Not sent'), done: msg('Done') }

export default function Messages() {
  const { t } = useLanguage()
  const { data, error, reload } = useData<{ automatic: boolean; items: Message[] }>('/admin/messages')
  useEffect(() => {
    const timer = setInterval(reload, 15000)
    return () => clearInterval(timer)
  }, [reload])
  if (!data) return <Loading error={error} />

  const done = async (id: number) => (await api(`/admin/messages/${id}/done`, 'POST'), reload())
  return (
    <>
      {!data.automatic && <p className="card warn">{t('Automatic WhatsApp is not set up. Send each message with the button, or phone the person.')}</p>}
      {!data.items.length && <p className="muted">{t('No messages yet.')}</p>}
      {data.items.map((m) => {
        const waiting = m.status === 'manual' || m.status === 'failed' || m.status === 'queued'
        return (
          <section className="card" key={m.id}>
            <div className="between">
              <strong>{m.name}</strong>
              <span className={`badge ${m.status === 'failed' ? 'rejected' : m.status === 'manual' ? 'requested' : 'accepted'}`}>{t(STATE[m.status])}</span>
            </div>
            <div>{m.body}</div>
            {m.error && <small className="error">{m.error}</small>}
            {!m.whatsapp_ok && waiting && <small className="muted">{t('Has not agreed to WhatsApp messages. Please phone.')}</small>}
            <div className="row">
              <a className="button quiet" href={`tel:${m.mobile}`}>{t('Call')} {m.mobile}</a>
              {waiting && m.whatsapp_ok && <a className="button" href={`https://wa.me/91${m.mobile}?text=${encodeURIComponent(m.body)}`} target="_blank" rel="noreferrer">{t('Open WhatsApp')}</a>}
            </div>
            {waiting && <button className="link" onClick={() => done(m.id)}>{t('Mark as done')}</button>}
          </section>
        )
      })}
    </>
  )
}
