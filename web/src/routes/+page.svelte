<script lang="ts">
  import { onMount, tick } from 'svelte'
  import Header from '../lib/Header.svelte'
  import SearchForm from '../lib/SearchForm.svelte'
  import StationSummary from '../lib/StationSummary.svelte'
  import ReceiverMap from '../lib/ReceiverMap.svelte'
  import Review from '../lib/Review.svelte'
  import { search, startup } from '../lib/api'
  import type { SearchInput, SearchResult } from '../lib/contracts'
  import '../app.css'
  import { Preferences } from '../lib/preferences.svelte'
  const prefs = new Preferences()
  let ready = $state(false)
  let snapshot = $state('')
  let stage = $state('')
  let busy = $state(false)
  let warning = $state('')
  let review = $state.raw<{ result: SearchResult; input: SearchInput }>()
  let active: AbortController | undefined
  let heading = $state<HTMLHeadingElement>()
  let correction = $state(false)
  let location = $state<HTMLInputElement>()
  let grid = $state('')
  onMount(() => {
    prefs.load()
    ready = true
    void startup().then((text) => (snapshot = text))
    return () => active?.abort()
  })
  function reset() {
    active?.abort()
    busy = false
    warning = ''
    review = undefined
  }
  async function find(input: SearchInput) {
    reset()
    active = new AbortController()
    const { signal } = active
    stage = 'Finding the station and checking receivers…'
    busy = true
    try {
      const result = await search(
        { ...input, favorites: [...prefs.favorites], exclusions: [...prefs.exclusions] },
        signal,
        (message) => {
          if (!signal.aborted) stage = message
        },
      )
      if (signal.aborted) return
      review = { result, input }
      await tick()
      if (!signal.aborted) {
        if (result.needsLocation) {
          correction = true
          await tick()
          location?.focus()
        } else heading?.focus()
      }
    } catch {
      if (!signal.aborted) warning = 'Search unavailable. Check your connection and try again.'
    } finally {
      if (!signal.aborted) busy = false
    }
  }
</script>

<svelte:head><title>Local SDR</title></svelte:head>
<main class:compact={!!review}>
  {#if !review}<div class="intro text-center">
      <h1>Find a nearby receiver</h1>
      <p>Use a receiver near the station you want to hear.</p>
    </div>{/if}
  <SearchForm {ready} bind:grid {correction} bind:location onsearch={find} onedit={reset} />
  <section class="mt-6">
    <div role="status">{busy ? stage : warning}</div>
    {#if busy}<progress class="w-full" aria-label="Receiver search"></progress>{/if}
    {#if review}
      <div class="flex gap-3 items-center justify-between flex-wrap">
        <h2 tabindex="-1" bind:this={heading}>
          {review.result.needsLocation ? 'Where is the station?' : 'Choose a receiver'}
        </h2>
        {#if !review.result.needsLocation}
          <StationSummary input={review.input} result={review.result} />
        {/if}
        {#if !correction}<button
            class="text-sm"
            onclick={async () => {
              correction = true
              await tick()
              location?.focus()
            }}
          >
            Correct location
          </button>{/if}
      </div>
      {#each review.result.warnings as message, i (i)}<p class="text-sm">{message}</p>{/each}
      {#if review.result.options.length}
        <Review {prefs} result={review.result} input={review.input} />
      {:else if !review.result.needsLocation}
        {#if review.result.target}<ReceiverMap
            call={review.input.call}
            locality={review.result.station?.locality}
            target={review.result.target}
            receivers={[]}
          />{/if}
        <p>No compatible receivers are available. Check the frequency or mode and try again.</p>
      {/if}
    {/if}
  </section>
  {#if prefs.error}<p>{prefs.error}</p>{/if}
  {#if prefs.exclusions.length}<button
      class="mt-3 mx-auto text-sm"
      onclick={() => prefs.toggle('exclusions')}
    >
      Restore excluded receivers ({prefs.exclusions.length})
    </button>{/if}
  {#if snapshot}<p class="text-center"><small>{snapshot}</small></p>{/if}
</main>
<Header />
