<script lang="ts">
  import { onMount } from 'svelte'
  let ready = $state(false)
  onMount(() => {
    ready = true
  })
  import { asset } from '$app/paths'
  let help: HTMLDialogElement
  function toggle() {
    const root = document.documentElement
    root.dataset.theme = getComputedStyle(root).colorScheme === 'dark' ? 'light' : 'dark'
  }
</script>

<header class="flex items-center justify-between">
  <div class="brand flex items-center gap-3">
    <img src={asset('logo.svg')} width="36" height="36" alt="" />Local SDR
  </div>
  <div class="flex items-center">
    <button disabled={!ready} onclick={toggle} aria-label="Switch theme">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="9" /><path fill="currentColor" d="M12 3a9 9 0 000 18Z" />
      </svg>
    </button>
    <button disabled={!ready} onclick={() => help.showModal()} aria-label="Help">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="9" /><path d="M9 9a3 3 0 116 0c0 2-3 2-3 5m0 2v2" />
      </svg><span class="hidden sm:inline">Help</span>
    </button>
  </div>
</header>
<dialog bind:this={help} aria-labelledby="help-title">
  <h2 id="help-title">How to listen</h2>
  <p>Enter your radio frequency in MHz or kHz. Both 14.250 and 14250 tune to 14.250 MHz.</p>
  <p>
    Enter the call sign, check the suggested mode and select Find receivers. The registered location
    may differ from where the station is transmitting. You can correct it after searching.
  </p>
  <p>
    Station zooms to the call sign’s estimated location. Fit all shows the receivers too. Grid shows
    Maidenhead locator squares.
  </p>
  <p>
    Choose a receiver, then select Open SDR. Press Play or Start on the receiver page if needed.
  </p>
  <p>
    <small>
      City lookup uses GeoNames (CC BY 4.0). OpenStreetMap contributors provide street maps. Tile
      requests reveal the area in view. The basic map uses bundled Natural Earth outlines.
      Ground-wave calculations use NTIA LFMF when available.
    </small>
  </p>
  <button class="primary w-full mt-6" onclick={() => help.close()}>Close</button>
</dialog>

<style>
  header {
    height: 4.75rem;
    padding: 0 5%;
    border-bottom: 1px solid var(--edge);
    background: var(--paper);
  }
  .brand {
    font-size: 1.1875rem;
    letter-spacing: -0.035em;
    font-weight: 650;
  }
  header button {
    border: none;
    padding: 0.5rem;
    min-width: 2.75rem;
  }
  dialog {
    margin: auto;
    color: inherit;
    background: var(--paper);
    border: 1px solid var(--edge);
    border-radius: 1.5rem;
    width: min(28rem, 92vw);
    padding: 1.75rem;
  }
  dialog::backdrop {
    background: #0007;
  }
  @media (max-width: 38rem) {
    header {
      height: 4rem;
      padding: 0 3%;
    }
    .brand {
      font-size: 1rem;
      gap: 0.4rem;
    }
    .brand img {
      width: 1.75rem;
    }
  }
  @media (max-height: 50rem) {
    header {
      height: 3.625rem;
    }
  }
</style>
