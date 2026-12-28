import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { useEffect, useRef } from 'react'
import type { Point } from '../shared/api'

const START: [number, number] = [17.53, 78.26] // around Patancheru, until a place is known

interface Props { from?: Point | null; to?: Point | null; line?: [number, number][]; centre?: Point | null; onTap: (point: Point) => void }

export default function MapView({ from, to, line, centre, onTap }: Props) {
  const box = useRef<HTMLDivElement>(null)
  const map = useRef<L.Map | null>(null)
  const drawn = useRef<L.LayerGroup | null>(null)
  const tap = useRef(onTap)
  tap.current = onTap

  useEffect(() => {
    const made = L.map(box.current!).setView(centre ? [centre.lat, centre.lng] : START, 13)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, referrerPolicy: 'strict-origin-when-cross-origin', attribution: '&copy; OpenStreetMap' }).addTo(made)
    made.on('click', (e) => tap.current({ lat: e.latlng.lat, lng: e.latlng.lng }))
    drawn.current = L.layerGroup().addTo(made)
    map.current = made
    return () => { made.remove() }
    // created once
  }, [])

  useEffect(() => {
    drawn.current!.clearLayers()
    const marks: [number, number][] = []
    for (const [point, letter, color] of [[from, 'A', '#0f6b4f'], [to, 'B', '#d9480f']] as const) {
      if (!point) continue
      marks.push([point.lat, point.lng])
      L.circleMarker([point.lat, point.lng], { radius: 9, color, fillOpacity: 0.9 })
        .bindTooltip(letter, { permanent: true, direction: 'top' }).addTo(drawn.current!)
    }
    if (line) L.polyline(line, { color: '#0f6b4f', weight: 5 }).addTo(drawn.current!)
    if (marks.length === 2) map.current!.fitBounds(L.latLngBounds([...marks, ...(line ?? [])]), { padding: [30, 30] })
    else if (marks.length === 1) map.current!.setView(marks[0], Math.max(map.current!.getZoom(), 14))
  }, [from, to, line])

  return <div className="map tall" ref={box} />
}
