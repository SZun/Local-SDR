import * as L from 'leaflet'

// Integer cell indices keep labels on the correct side of a locator boundary.
function label(x: number, y: number, scale: number) {
  const letter = (n: number) => String.fromCharCode(65 + n)
  let value = letter(Math.floor(x / scale)) + letter(Math.floor(y / scale))
  if (scale >= 10)
    value += String(Math.floor((x * 10) / scale) % 10) + String(Math.floor((y * 10) / scale) % 10)
  if (scale === 240) value += letter(x % 24) + letter(y % 24)
  return value
}

export function locatorGrid(map: L.Map) {
  const layer = L.layerGroup()
  map.createPane('locators').style.zIndex = '350'
  function redraw() {
    layer.clearLayers()
    if (!map.hasLayer(layer)) return
    const zoom = map.getZoom()
    const scale = zoom < 6 ? 1 : zoom < 11 ? 10 : 240
    const height = 10 / scale,
      width = 2 * height
    const bounds = map.getBounds()
    const west = Math.max(0, Math.floor((bounds.getWest() + 180) / width))
    const south = Math.max(0, Math.floor((bounds.getSouth() + 90) / height))
    const east = Math.min(18 * scale, Math.ceil((bounds.getEast() + 180) / width))
    const north = Math.min(18 * scale, Math.ceil((bounds.getNorth() + 90) / height))
    for (let x = west; x < east; x++) {
      for (let y = south; y < north; y++) {
        const lat = y * height - 90,
          lon = x * width - 180
        L.rectangle(
          [
            [lat, lon],
            [lat + height, lon + width],
          ],
          {
            pane: 'locators',
            weight: 1,
            color: '#48376c',
            opacity: 0.55,
            interactive: false,
            fill: false,
          },
        ).addTo(layer)
        if (zoom < 2) continue
        L.marker([lat + height / 2, lon + width / 2], {
          pane: 'locators',
          interactive: false,
          keyboard: false,
          icon: L.divIcon({
            className: 'locator',
            html: label(x, y, scale),
            iconSize: [scale === 240 ? 62 : 46, 20],
          }),
        }).addTo(layer)
      }
    }
  }
  map.on('moveend', redraw)
  return (show: boolean) => {
    if (show) layer.addTo(map)
    else layer.remove()
    redraw()
  }
}
