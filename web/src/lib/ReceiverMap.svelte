<script lang="ts">
  import { onMount } from 'svelte'
  import type { Receiver, Position } from './contracts'
  import type { createMap } from './map'
  let {
    target,
    receivers,
    selected,
  }: { target: Position; receivers: Receiver[]; selected?: string } = $props()
  let container: HTMLDivElement
  let map = $state.raw<ReturnType<typeof createMap>>()
  let noBorders = $state(false)
  let failed = $state(false)
  onMount(() => {
    let closed = false
    void import('./map')
      .then(({ createMap }) => {
        if (!closed) map = createMap(container, target, () => (noBorders = true))
      })
      .catch(() => (failed = true))
    return () => {
      closed = true
      map?.destroy()
    }
  })
  $effect(() => map?.draw(receivers, selected))
</script>

<section aria-label="Station and receivers" class="map-frame relative">
  <div class="map" bind:this={container}></div>
  {#if noBorders}<small class="absolute bottom-1 left-2">
      Borders unavailable. Showing station positions.
    </small>{/if}
  {#if failed}<p class="absolute top-3 left-3">
      Map unavailable. Choose a receiver from the list.
    </p>{/if}
</section>

<style>
  .map-frame {
    border: 1px solid var(--edge);
    border-radius: 1rem;
    overflow: hidden;
    isolation: isolate;
    min-height: 16rem;
  }
  .map {
    position: absolute;
    inset: 0;
    background-color: var(--soft);
  }
  .map :global(.leaflet-tooltip) {
    box-shadow: none;
    border: 0;
    color: var(--ink);
    font: 550 0.875rem system-ui;
    background: var(--paper);
    padding: 0.125rem 0.3rem;
    max-width: 10rem;
    text-overflow: ellipsis;
    overflow: hidden;
  }
  .map :global(.leaflet-control-zoom a) {
    background: var(--paper);
    color: var(--ink);
    height: 2.5rem;
    width: 2.5rem;
    line-height: 2.5rem;
  }
</style>
