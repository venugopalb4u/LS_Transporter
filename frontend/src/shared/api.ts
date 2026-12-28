import { msg } from '../i18n/msg'

export interface Named { name_en: string; name_te: string; name_hi: string }
export interface Village extends Named { id: number; mandal: string; district: string; lat: number | null; lng: number | null }
export type Category = 'ride' | 'goods' | 'farm'
export type Unit = 'km' | 'hour' | 'acre' | 'seat' | 'trip' // seat and trip: older bookings
export interface Point { lat: number; lng: number }
export interface Route { km: number; minutes: number | null; approximate: boolean; line: [number, number][] }
export type Slot = 'morning' | 'afternoon' | 'evening' | 'full'
export type Status = 'requested' | 'accepted' | 'started' | 'completed' | 'rejected' | 'cancelled'
export interface VehicleType extends Named { id: number; code: string; category: Category; unit: Unit; service_pct: number }
export interface Me { id: number; mobile: string; full_name: string; language: 'en' | 'te' | 'hi'; village_id: number | null; address: string; landmark: string; whatsapp_ok: boolean; is_admin: boolean }
export interface Session { token: string; user: Me }
export interface Found { id: number; type_id: number; title: string; owner: string; rate: number; min_fare: number; capacity: number; village: Village; near: number }
export interface Vehicle { id: number; type_id: number; village_id: number; reg_no: string; title: string; rate: number; min_fare: number; capacity: number; driver_name: string; driver_mobile: string; status: 'pending' | 'approved' | 'blocked'; is_available: boolean; busy_days: string[] }
export interface Person { name: string; mobile: string | null }
export interface Booking {
  id: number; status: Status; day: string; slot: Slot; quantity: number; unit: Unit; rate: number; estimate: number; amount: number | null
  pickup: string; drop_place: string; pay_method: 'cash' | 'upi' | null; service_charge: number | null; type: VehicleType; reg_no: string; title: string
  customer: Person; owner: Person; driver: Person | null; village: Village | null; start_code: string | null
  location: { lat: number; lng: number; at: string } | null; is_customer: boolean; is_owner: boolean; by_office: boolean
  min_fare: number; approximate: boolean; from_point: Point | null; to_point: Point | null
}

const TOKEN = 'lsport_token'
export const token = {
  get: () => localStorage.getItem(TOKEN),
  set: (value: string | null) => (value ? localStorage.setItem(TOKEN, value) : localStorage.removeItem(TOKEN)),
}

export class ApiError extends Error {
  status: number
  fields: Record<string, string>
  constructor(status: number, message: string, fields: Record<string, string> = {}) {
    super(message)
    this.status = status
    this.fields = fields
  }
}

export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const headers: Record<string, string> = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const saved = token.get()
  if (saved) headers.Authorization = `Bearer ${saved}`
  const base = import.meta.env.VITE_API_URL ?? ''
  let response: Response
  try {
    response = await fetch(`${base}/api${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) })
  } catch {
    throw new ApiError(0, msg('No network. Please try again'))
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    // The session ended (PIN changed or expired): back to sign in
    if (response.status === 401 && saved && path !== '/auth/login') window.dispatchEvent(new Event('lsport:signed-out'))
    const detail = typeof data?.detail === 'string' ? data.detail : msg('Something went wrong. Please try again')
    throw new ApiError(response.status, detail, data?.fields)
  }
  return data as T
}
