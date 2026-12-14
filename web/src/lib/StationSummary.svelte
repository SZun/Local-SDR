<script lang="ts">
  import type { SearchInput, SearchResult } from './contracts'
  let { input, result }: { input: SearchInput; result: SearchResult } = $props()
  const station = $derived(result.station)
  const manual = $derived(input.grid?.trim())
</script>

<section
  aria-label={manual ? 'Entered station location' : 'Station registration'}
  class="min-w-0 wrap-anywhere grow basis-64 leading-tight border-l-[3px] border-[#d8502b] pl-3.5"
>
  <div class="flex flex-wrap items-baseline gap-x-3">
    <strong class="font-mono text-xl">{input.call}</strong>
    {#if manual}
      <span>Entered location · {manual}</span>
    {:else if station?.locality}
      <strong class="text-xl">{station.locality}</strong>
    {/if}
    {#if !manual && station?.name}<span>{station.name}</span>{/if}
  </div>
  <small class="block text-[0.9375rem]">
    {#if !manual}Registered location{station?.source ? ' via ' + station.source : ''} ·
    {/if}
    {#if result.grid && result.grid !== manual}Grid {result.grid}{/if}
    {#if !manual && station?.licenseClass}
      · {station.licenseClass} license{/if}
  </small>
</section>
