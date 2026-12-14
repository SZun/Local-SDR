export type SearchInput = {
  call: string
  hz: number
  mode: string
  grid?: string
  favorites: string[]
  exclusions: string[]
}
export type Position = { lat: number; lon: number }
export type Receiver = Position & {
  id: string
  name: string
  network: string
  url: string
  miles: number
  automatic: boolean
  antenna: string
  minHz: number
  maxHz: number
  quality: number | null
  reason: string
  availability: string
  freeSlots: number | null
  checkedAt: string | null
}
export type StationInfo = { name: string; locality: string; licenseClass: string; source: string }
export type SearchResult = {
  station?: StationInfo | null
  target: Position | null
  grid: string | null
  options: Receiver[]
  warnings: string[]
  needsLocation: boolean
}
export type Status = Pick<Receiver, 'id' | 'availability' | 'freeSlots' | 'checkedAt'>
