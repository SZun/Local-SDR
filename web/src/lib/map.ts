import { locatorGrid } from './maidenhead'
import * as L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { feature } from 'topojson-client'
import type { Topology, GeometryCollection } from 'topojson-specification'
import countries from 'world-atlas/countries-50m.json?url'
import type { Position, Receiver } from './contracts'

export function createMap(
  container: HTMLElement,
  target: Position,
  call: string,
  locality: string,
  onMapError: () => void,
  onTileError: () => void,
) {
  const map = L.map(container, {
    attributionControl: false,
    minZoom: 0,
    maxZoom: 16,
    zoomAnimation: false,
    fadeAnimation: false,
    scrollWheelZoom: true,
    preferCanvas: false,
  })
  map.createPane('geography').style.zIndex = '150'
  const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 16,
    referrerPolicy: 'origin',
    noWrap: true,
    updateWhenIdle: true,
  })
  tiles.once('tileerror', () => {
    tiles.remove()
    onTileError()
  })
  tiles.addTo(map)
  const grid = locatorGrid(map)
  const controller = new AbortController()
  async function drawBorders() {
    const response = await fetch(countries, { signal: controller.signal })
    if (!response.ok) throw new Error('Map data unavailable')
    const topology: Topology<{ countries: GeometryCollection }> = await response.json()
    if (controller.signal.aborted) return
    const land = feature(topology, topology.objects.countries)
    L.geoJSON(land, {
      interactive: false,
      pane: 'geography',
      style: { color: '#81988c', weight: 1, fillColor: '#e3edd0', fillOpacity: 1 },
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
  map.setView(point(target), 9, { animate: false })
  function fit(receivers: Receiver[]) {
    map.fitBounds(L.latLngBounds([target, ...receivers].map(point)), {
      paddingTopLeft: [locality ? 95 : 65, locality ? 90 : 65],
      paddingBottomRight: [locality ? 95 : 65, locality ? 78 : 44],
      maxZoom: 10,
      animate: false,
    })
  }
  const stationLabel = document.createElement('div')
  const callsign = document.createElement('strong')
  callsign.textContent = call
  stationLabel.append(callsign)
  if (locality) {
    const place = document.createElement('span')
    place.textContent = locality
    stationLabel.append(place)
  }
  return {
    fit,
    grid,
    draw(receivers: Receiver[], selected?: string) {
      layers.clearLayers()
      const choice = receivers.find((r) => r.id === selected)
      const blue = '#064da5'
      if (choice)
        L.polyline([point(target), point(choice)], {
          color: blue,
          weight: 3,
          dashArray: '5 5',
        }).addTo(layers)
      for (const r of receivers) {
        const marker = L.circleMarker(point(r), {
          color: r === choice ? '#fff' : blue,
          weight: 2,
          radius: r === choice ? 10 : 7,
          fillColor: r === choice ? blue : '#fff',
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
        color: '#fff',
        radius: 10,
        weight: 3,
        fillColor: '#bf311b',
        fillOpacity: 1,
      })
        .addTo(layers)
        .bindTooltip(stationLabel, {
          className: 'station-label',
          permanent: true,
          direction: choice && choice.lat < target.lat ? 'top' : 'bottom',
          offset: [0, choice && choice.lat < target.lat ? -8 : 8],
        })
      L.circleMarker(point(target), { color: '#fff', radius: 2, fillOpacity: 1 }).addTo(layers)
    },
    destroy() {
      controller.abort()
      observer.disconnect()
      map.remove()
    },
  }
}
