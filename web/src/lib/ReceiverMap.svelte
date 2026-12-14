<script lang="ts">
  import { onMount } from 'svelte'
  import type { Receiver, Position } from './contracts'
  import type { createMap } from './map'
  let {
    target,
    call,
    locality = '',
    receivers,
    selected,
  }: {
    call: string
    locality?: string
    target: Position
    receivers: Receiver[]
    selected?: string
  } = $props()
  let container: HTMLDivElement
  let map = $state.raw<ReturnType<typeof createMap>>()
  let noBorders = $state(false)
  let basic = $state(false)
  let showGrid = $state(true)
  let failed = $state(false)
  onMount(() => {
    let closed = false
    void import('./map')
      .then(({ createMap }) => {
        if (!closed)
          map = createMap(
            container,
            target,
            call,
            locality,
            () => (noBorders = true),
            () => (basic = true),
          )
      })
      .catch(() => (failed = true))
    return () => {
      closed = true
      map?.destroy()
    }
  })
  $effect(() => map?.grid(showGrid))
  $effect(() => map?.draw(receivers, selected))
</script>

<section aria-label="Station and receivers" class="map-frame relative">
  <div class="map" bind:this={container}></div>
  {#if map}
    <div class="tools">
      <button onclick={() => map?.fit([])}>Station</button>
      <button onclick={() => map?.fit(receivers)}>Fit all</button>
      <button
        aria-label="Maidenhead grid"
        aria-pressed={showGrid}
        onclick={() => (showGrid = !showGrid)}
      >
        Grid
      </button>
    </div>
    <div class="credit">
      {#if basic}Basic map{:else}© <a
          href="https://www.openstreetmap.org/copyright"
          target="_blank"
          rel="noopener noreferrer"
        >
          OpenStreetMap
        </a> contributors{/if}
    </div>
  {/if}
  {#if noBorders}<small class="absolute bottom-6 left-2 z-[1000] bg-white text-black!">
      Borders unavailable. Showing station positions.
    </small>{/if}
  {#if failed}<p class="absolute top-3 left-3">
      Map unavailable. Choose a receiver from the list.
    </p>{/if}
</section>

<style>
  .tools,
  .credit {
    position: absolute;
    z-index: 1000;
    right: 0;
    color: #142d40;
  }
  .tools {
    display: flex;
    top: 10px;
    right: 10px;
    gap: 5px;
  }
  .tools button {
    background: white;
    border: 1px solid #8fa1aa;
    border-radius: 7px;
    padding: 0 8px;
    min-height: 44px;
    box-shadow: 0 1px 5px #10274025;
    font-size: 16px;
  }
  .tools button:hover {
    background: #eef6ff;
  }
  .tools button[aria-pressed='true'] {
    background: #164d82;
    color: white;
  }
  .credit {
    bottom: 0;
    background: #fffffff2;
    padding: 2px 6px;
    font-size: 12px;
  }
  .credit a {
    text-decoration: underline;
  }
  .map :global(.locator) {
    text-align: center;
    color: #452c75;
    background: #fffe;
    font: bold 13px/20px monospace;
    border-radius: 4px;
  }
  .map :global(.leaflet-tooltip.station-label) {
    color: #972c11;
    text-align: center;
    white-space: normal;
    overflow-wrap: anywhere;
    width: max-content;
    max-width: min(13rem, 44vw);
    padding: 4px 8px;
    line-height: 1.25;
    font-weight: 700;
    box-shadow: 0 1px 4px #142d4033;
  }
  .map :global(.station-label span) {
    display: block;
    color: #142d40;
    font-weight: 550;
  }
  .map-frame {
    border: 1px solid var(--edge);
    border-radius: 1rem;
    overflow: hidden;
    isolation: isolate;
    min-height: 16rem;
  }
  @media (min-width: 920px) {
    .map-frame {
      min-height: 360px;
    }
  }
  .map {
    position: absolute;
    inset: 0;
    background-color: #acd8eb;
    color-scheme: light;
  }
  .map :global(.leaflet-tooltip) {
    box-shadow: none;
    border: 0;
    color: #064da5;
    font: 550 0.875rem system-ui;
    background: white;
    padding: 0.125rem 0.3rem;
    max-width: 10rem;
    text-overflow: ellipsis;
    overflow: hidden;
  }
  .map :global(.leaflet-control-zoom a) {
    background: white;
    color: #064da5;
    height: 44px;
    width: 44px;
    line-height: 44px;
  }
</style>
