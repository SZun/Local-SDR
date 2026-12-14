import * as L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { feature } from 'topojson-client'
import type { Topology, GeometryCollection } from 'topojson-specification'
import countries from 'world-atlas/countries-50m.json?url'
import type { Position, Receiver } from './contracts'

export function createMap(container: HTMLElement, target: Position, onMapError: () => void) {
  const map = L.map(container, {
    attributionControl: false,
    minZoom: 0,
    maxZoom: 13,
    zoomAnimation: false,
    fadeAnimation: false,
    scrollWheelZoom: false,
    preferCanvas: false,
  })
  const controller = new AbortController()
  async function drawBorders() {
    const response = await fetch(countries, { signal: controller.signal })
    if (!response.ok) throw new Error('Map data unavailable')
    const topology: Topology<{ countries: GeometryCollection }> = await response.json()
    if (controller.signal.aborted) return
    const land = feature(topology, topology.objects.countries)
    L.geoJSON(land, {
      interactive: false,
      style: { color: 'var(--edge)', weight: 1, fillColor: 'var(--paper)', fillOpacity: 1 },
    })
      .addTo(map)
      .bringToBack()
  }
  void drawBorders().catch(() => {
    if (!controller.signal.aborted) onMapError()
  })
  const layers = L.layerGroup().addTo(map)
  const observer = new ResizeObserver(() => map.invalidateSize())
  observer.observe(container)
  const point = (p: Position) => L.latLng(p.lat, p.lon)
  let previous = ''
  return {
    draw(receivers: Receiver[], selected?: string) {
      const ids = receivers.map((r) => r.id).join(',')
      if (previous !== ids || !previous) {
        map.fitBounds(L.latLngBounds([target, ...receivers].map(point)), {
          padding: [65, 40],
          maxZoom: 10,
          animate: false,
        })
        previous = ids
      }
      layers.clearLayers()
      const choice = receivers.find((r) => r.id === selected)
      const ink = 'var(--ink)'
      const paper = 'var(--paper)'
      if (choice)
        L.polyline([point(target), point(choice)], {
          color: ink,
          weight: 2,
          dashArray: '5 5',
        }).addTo(layers)
      for (const r of receivers) {
        const marker = L.circleMarker(point(r), {
          color: ink,
          weight: 2,
          radius: r === choice ? 8 : 6,
          fillColor: r === choice ? ink : paper,
          fillOpacity: 1,
        }).addTo(layers)
        const label = document.createElement('span')
        label.textContent = r.name.split(' · ')[0]
        marker.bindTooltip(label, {
          permanent: r === choice,
          direction: r.lat < target.lat ? 'bottom' : 'top',
          offset: [0, r.lat < target.lat ? 6 : -6],
        })
      }
      L.circleMarker(point(target), {
        color: ink,
        radius: 10,
        weight: 3,
        fillColor: paper,
        fillOpacity: 1,
      })
        .addTo(layers)
        .bindTooltip('Station', {
          permanent: true,
          direction: choice && choice.lat < target.lat ? 'top' : 'bottom',
          offset: [0, choice && choice.lat < target.lat ? -8 : 8],
        })
      L.circleMarker(point(target), { color: ink, radius: 3, fillOpacity: 1 }).addTo(layers)
    },
    destroy() {
      controller.abort()
      observer.disconnect()
      map.remove()
    },
  }
}
