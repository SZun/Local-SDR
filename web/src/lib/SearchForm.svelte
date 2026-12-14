<script lang="ts">
  import { formatMHz, parseHz } from './tuning'
  import type { SearchInput } from './contracts'
  let {
    onsearch,
    onedit,
    ready,
    grid = $bindable(),
    correction,
    location = $bindable(),
  }: {
    grid: string
    correction: boolean
    location?: HTMLInputElement
    onsearch: (value: SearchInput) => void
    onedit: () => void
    ready: boolean
  } = $props()
  let frequency = $state('')
  let call = $state('')
  let manualMode = $state('')
  let attempted = $state(false)
  let hz = $derived(parseHz(frequency))
  let unit = $derived(
    /hz\s*$/i.test(frequency) ? '' : hz && parseFloat(frequency) >= 1800 ? 'kHz' : 'MHz',
  )
  let mode = $derived(manualMode || (hz && hz < 10000000 ? 'LSB' : 'USB'))
  let station = $derived(call.trim().toUpperCase())
  let valid = $derived(/^(?=.*\d)(?=.*[A-Z])[A-Z0-9]{3,12}$/.test(station))
  function normalize() {
    if (hz) frequency = formatMHz(hz)
  }
  function submit(event: SubmitEvent) {
    event.preventDefault()
    attempted = true
    if (!hz || !valid) return
    normalize()
    onsearch({
      call: station,
      hz,
      mode,
      grid: grid.trim() || undefined,
      favorites: [],
      exclusions: [],
    })
  }
</script>

<form novalidate autocomplete="off" onsubmit={submit} oninput={onedit}>
  <label class="frequency col-span-full">
    Frequency
    <span class="control flex items-center">
      <input
        disabled={!ready}
        bind:value={frequency}
        aria-label="Frequency in MHz or kHz"
        onblur={normalize}
        inputmode="decimal"
        spellcheck="false"
        placeholder="14.250"
        aria-invalid={attempted && !hz}
        aria-describedby="errors"
      />
      <span aria-hidden="true">
        {unit}
      </span>
    </span>
  </label>
  <label>
    Call sign<input
      disabled={!ready}
      oninput={() => (grid = '')}
      bind:value={call}
      class="uppercase"
      spellcheck="false"
      placeholder="W1AW"
      aria-invalid={attempted && !valid}
      aria-describedby="errors"
    />
  </label>
  <label>
    <span class="flex items-center justify-between">
      Mode <small>{manualMode ? 'Manual' : 'Suggested'}</small>
    </span>
    <select value={mode} onchange={(event) => (manualMode = event.currentTarget.value)}>
      {#each ['USB', 'LSB', 'CW', 'AM', 'FM'] as item (item)}<option>{item}</option>{/each}
    </select>
  </label>
  <div role="alert" id="errors" class="col-span-full empty:hidden">
    {#if attempted && !hz}Enter 1.8–30 MHz or 1800–30000 kHz, down to 1 Hz.{/if}
    {#if attempted && !valid}
      Enter a call sign with 3–12 letters and numbers, including at least one of each.{/if}
  </div>
  {#if correction}
    <label class="col-span-full location">
      Grid, city or coordinates
      <input
        bind:this={location}
        bind:value={grid}
        maxlength="100"
        placeholder="FN31 or 41.5, -73"
        aria-describedby="location-tip"
      />
      <small id="location-tip">
        Use a city with country code (Berlin, DE), a Maidenhead grid, or latitude, longitude.
      </small>
    </label>
  {/if}
  <button class="primary col-span-full">
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="10" cy="10" r="7" /><path d="m15 15 6 6" />
    </svg>
    Find receivers
  </button>
</form>
