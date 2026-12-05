'use client'

import { useEffect, useRef, useState } from 'react'
import type { Circle, Map as LeafletMap, Marker } from 'leaflet'
import 'leaflet/dist/leaflet.css'

/** Map to pick one point and show an allowed distance around it.
 *  OpenStreetMap tiles through Leaflet: free, no API key. Click the map or drag
 *  the pin to move the point; the circle shows the radius in metres.
 *  Leaflet reads `window` when loaded, so it is imported inside the effect. */
export default function LocationMapPicker({ latitude, longitude, radiusM, onPick, height = 260 }: {
  latitude: number | null
  longitude: number | null
  radiusM: number
  onPick: (lat: number, lng: number) => void
  height?: number
}) {
  const boxRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<LeafletMap | null>(null)
  const markerRef = useRef<Marker | null>(null)
  const circleRef = useRef<Circle | null>(null)
  const onPickRef = useRef(onPick)
  const [failed, setFailed] = useState(false)
  const [ready, setReady] = useState(false)

  useEffect(() => { onPickRef.current = onPick }, [onPick])

  const hasPoint = latitude != null && longitude != null && !Number.isNaN(latitude) && !Number.isNaN(longitude)
    && Math.abs(latitude) <= 90 && Math.abs(longitude) <= 180

  // Create the map once.
  useEffect(() => {
    let cancelled = false
    import('leaflet').then((L) => {
      if (cancelled || !boxRef.current || mapRef.current) return
      // India when no point yet; zoomed in on the point otherwise.
      const map = L.map(boxRef.current, { zoomControl: true, attributionControl: true })
        .setView([22.5, 79], 4)
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; OpenStreetMap contributors',
      }).addTo(map)
      map.on('click', (e) => onPickRef.current(round(e.latlng.lat), round(e.latlng.lng)))
      mapRef.current = map
      setReady(true)
      // The popup animates open; measure again once it has its final size.
      setTimeout(() => map.invalidateSize(), 250)
    }).catch(() => { if (!cancelled) setFailed(true) })
    return () => {
      cancelled = true
      mapRef.current?.remove()
      mapRef.current = null
      markerRef.current = null
      circleRef.current = null
    }
  }, [])

  // Pin + circle follow the typed / picked values.
  useEffect(() => {
    const map = mapRef.current
    if (!ready || !map) return
    import('leaflet').then((L) => {
      if (!hasPoint) {
        markerRef.current?.remove(); markerRef.current = null
        circleRef.current?.remove(); circleRef.current = null
        return
      }
      const pos: [number, number] = [latitude as number, longitude as number]
      const r = radiusM > 0 ? radiusM : 200
      if (!markerRef.current) {
        // A drawn pin: Leaflet's default image pin breaks under bundlers.
        const icon = L.divIcon({
          className: '',
          html: '<div style="width:22px;height:22px;border-radius:50% 50% 50% 0;background:#2563EB;border:3px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.4);transform:rotate(-45deg)"></div>',
          iconSize: [22, 22],
          iconAnchor: [11, 22],
        })
        markerRef.current = L.marker(pos, { icon, draggable: true, keyboard: true, title: 'Drag to move the punch location' }).addTo(map)
        markerRef.current.on('dragend', () => {
          const p = markerRef.current!.getLatLng()
          onPickRef.current(round(p.lat), round(p.lng))
        })
        circleRef.current = L.circle(pos, { radius: r, color: '#2563EB', weight: 2, fillOpacity: 0.12 }).addTo(map)
        map.fitBounds(circleRef.current.getBounds(), { padding: [24, 24], maxZoom: 17 })
      } else {
        markerRef.current.setLatLng(pos)
        circleRef.current?.setLatLng(pos).setRadius(r)
        if (!map.getBounds().contains(pos)) map.panTo(pos)
      }
    })
  }, [ready, hasPoint, latitude, longitude, radiusM])

  if (failed) {
    return <p style={{ fontSize: 12.5, color: '#B45309', margin: 0 }}>The map could not load. Check the internet connection, or type the latitude and longitude instead.</p>
  }
  return (
    <div
      ref={boxRef}
      role="application"
      aria-label="Map: click to set the punch location, or drag the pin"
      // isolation keeps Leaflet's own z-indexes inside the popup.
      style={{ height, width: '100%', borderRadius: 10, border: '1px solid rgba(15,23,42,.12)', overflow: 'hidden', isolation: 'isolate', background: '#F1F5F9' }}
    />
  )
}

function round(v: number): number {
  return Math.round(v * 1e7) / 1e7
}
