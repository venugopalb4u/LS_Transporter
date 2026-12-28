import { msg } from '../i18n/msg'
import type { Category, Slot, Status, Unit } from './api'

export const CATEGORIES: Record<Category, { label: string; hint: string }> = {
  ride: { label: msg('Travel'), hint: msg('Bike, auto, 7 seater') },
  goods: { label: msg('Transport'), hint: msg('Vegetables, paddy, cotton') },
  farm: { label: msg('Farm work'), hint: msg('Tractor, harvester, JCB') },
}
export const SLOTS: Record<Slot, string> = { morning: msg('Morning'), afternoon: msg('Afternoon'), evening: msg('Evening'), full: msg('Full day') }
export const STATUSES: Record<Status, string> = {
  requested: msg('Waiting for the owner'), accepted: msg('Accepted'), started: msg('In progress'),
  completed: msg('Completed'), rejected: msg('Not accepted'), cancelled: msg('Cancelled'),
}
export const PER: Record<Unit, string> = { km: msg('per km'), seat: msg('per seat'), trip: msg('per trip'), hour: msg('per hour'), acre: msg('per acre') }
export const HOW_MANY: Record<Unit, string> = { km: msg('Distance in km'), seat: msg('Number of seats'), trip: msg('Number of trips'), hour: msg('Number of hours'), acre: msg('Number of acres') }

export const fare = (km: number, rate: number, minimum: number) => Math.max(Math.round(km * rate), minimum)
export const money = (value: number) => `₹${value.toLocaleString('en-IN')}`
// Dates are the Indian calendar day, as yyyy-mm-dd
export const today = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata' }).format(new Date())
export const showDay = (day: string) => day.split('-').reverse().join('-')
