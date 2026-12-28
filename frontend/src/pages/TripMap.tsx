import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { useEffect, useRef } from 'react'

export default function TripMap({ lat, lng }: { lat: number; lng: number }) {
  const box = useRef<HTMLDivElement>(null)
  const parts = useRef<{ map: L.Map; dot: L.CircleMarker } | null>(null)

  useEffect(() => {
    const map = L.map(box.current!).setView([lat, lng], 14)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, referrerPolicy: 'strict-origin-when-cross-origin', attribution: '&copy; OpenStreetMap' }).addTo(map)
    parts.current = { map, dot: L.circleMarker([lat, lng], { radius: 10, color: '#d9480f', fillOpacity: 0.9 }).addTo(map) }
    return () => { map.remove() }
    // created once; later positions only move the dot
  }, [])

  useEffect(() => {
    parts.current?.dot.setLatLng([lat, lng])
    parts.current?.map.panTo([lat, lng])
  }, [lat, lng])

  return <div className="map" ref={box} />
}
