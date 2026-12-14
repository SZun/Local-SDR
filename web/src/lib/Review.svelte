<script lang="ts">
  import ReceiverMap from './ReceiverMap.svelte'
  import { formatMHz } from './tuning'
  import { destination, receiverTab } from './handoff'
  import type { SearchInput, SearchResult, Receiver } from './contracts'
  import { onMount, untrack } from 'svelte'
  import { subscribe } from './api'
  import type { Preferences } from './preferences.svelte'
  let { result, input, prefs }: { prefs: Preferences; result: SearchResult; input: SearchInput } =
    $props()
  let updates = $state.raw(untrack(() => result.options))
  let stations = $derived(updates.filter((r) => !prefs.exclusions.includes(r.id)))
  function exclude(id: string) {
    if (selected === id) next()
    prefs.toggle('exclusions', id)
  }
  function eligible(r: Receiver) {
    return !['full', 'offline'].includes(r.availability) && !!destination(r.url)
  }
  let selected = $state(untrack(() => stations.find(eligible)?.id))
  let choice = $derived(stations.find((r) => r.id === selected))
  let href = $derived(choice && eligible(choice) && destination(choice.url))
  let opened = $state<string>()
  let skipped = $state('')
  function failed() {
    if (!choice || choice.id !== opened) return
    skipped = choice.name
    next()
    updates = updates.filter((r) => r.id !== opened)
    opened = undefined
  }
  let blocked = $state<string>()
  const launch = receiverTab()
  onMount(() =>
    subscribe(
      updates.map((r) => r.id),
      (update) => {
        updates = updates.map((r) => {
          if (update.id !== r.id) return r
          if (
            r.checkedAt &&
            (!update.checkedAt || Date.parse(r.checkedAt) > Date.parse(update.checkedAt))
          )
            return r
          return { ...r, ...update }
        })
      },
    ),
  )
  function next() {
    const current = stations.findIndex((r) => r.id === selected)
    selected = [...stations.slice(current + 1), ...stations.slice(0, current)].find(eligible)?.id
  }
  function open() {
    if (!href) return
    opened = launch(href) ? selected : undefined
    blocked = opened ? undefined : selected
  }
</script>

{#if stations.length && !eligible(stations[0]) && selected !== stations[0].id}
  <p role="status">Skipped receivers that are full, offline or have invalid links.</p>
{/if}
<div class="review">
  {#if result.target}<ReceiverMap
      call={input.call}
      locality={result.station?.locality}
      target={result.target}
      receivers={stations}
      {selected}
    />{/if}
  <fieldset class="grid gap-2 min-w-0">
    <legend class="sr-only">Receivers</legend>
    {#each stations as receiver, index (receiver.id)}
      <div class="station">
        <div class="flex items-center gap-1">
          <label class="grow flex! items-center cursor-pointer gap-3">
            <input
              type="radio"
              name="receiver"
              bind:group={selected}
              disabled={!eligible(receiver)}
              onchange={() => (blocked = undefined)}
              value={receiver.id}
            />
            <span>
              {receiver.name}<small class="block">
                {index === 0 && eligible(receiver)
                  ? 'Recommended · '
                  : ''}{receiver.availability === 'unknown'
                  ? 'Status unknown'
                  : receiver.availability}
              </small>
            </span>
            <small class="ml-auto">{Math.round(receiver.miles)} mi</small>
          </label>
          <button
            class="icon"
            aria-pressed={prefs.favorites.includes(receiver.id)}
            aria-label={'Favorite ' + receiver.name}
            onclick={() => prefs.toggle('favorites', receiver.id)}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 3l2.8 5.8 6.4.9-4.6 4.5 1.1 6.4-5.7-3-5.7 3 1.1-6.4L2.8 9.7l6.4-.9Z" />
            </svg>
          </button>
          <button
            class="icon"
            aria-label={'Exclude ' + receiver.name}
            onclick={() => exclude(receiver.id)}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="12" cy="12" r="9" /><path d="M7 12h10" />
            </svg>
          </button>
        </div>
        <details>
          <summary>Details</summary>
          {receiver.network} · {receiver.antenna || 'Antenna unknown'} · {formatMHz(
            receiver.minHz,
          )}–{formatMHz(receiver.maxHz)} MHz
          <br />{receiver.automatic ? 'Automatic' : 'Manual'} tuning · {receiver.freeSlots ??
            'Unknown'} free slots
          {#if receiver.quality !== null}
            · Quality {receiver.quality}{/if}
          {#if receiver.checkedAt}<br />Checked {new Date(receiver.checkedAt).toLocaleString()}{/if}
        </details>
      </div>
    {/each}
  </fieldset>
</div>
{#if skipped}<p role="status">
    Skipped {skipped} for this search. {choice
      ? 'Confirm the next receiver with Open SDR.'
      : 'Run Find receivers again to retry.'}
  </p>{/if}
{#if choice}
  <div class="flex flex-wrap gap-3 items-center justify-between mt-4">
    <div class="grow basis-60" aria-live="polite">
      <strong>{choice.name} · {formatMHz(input.hz)} MHz · {input.mode}</strong>
      {#if !href}<small class="block">
          This receiver is {choice.availability}. Select another receiver and confirm with Open SDR.
        </small>{/if}
      {#if !choice.automatic}<small class="block">Tune manually on the receiver page.</small>{/if}
      {#if choice.url.startsWith('http:')}<small class="block">
          HTTP only · Connection is unencrypted.
        </small>{/if}
      <small class="block">{choice.reason}</small>
    </div>
    {#if (opened || !href) && stations.some((r) => r.id !== selected && eligible(r))}<button
        onclick={next}
      >
        Try Next Receiver
      </button>{/if}
    <button class="primary" disabled={!href} onclick={open}>
      Open SDR <span aria-hidden="true">↗</span>
    </button>
  </div>
  {#if blocked === selected && href}
    <p role="alert">
      Popup blocked. <a
        class="underline"
        onclick={() => {
          opened = selected
          blocked = undefined
        }}
        {href}
        target="_blank"
        rel="external noopener noreferrer"
      >
        Open SDR directly
      </a>
    </p>
  {/if}
  {#if opened === selected}
    <div class="flex flex-wrap items-center gap-2 mt-3">
      <p>Press Play or Start on the receiver page if needed.</p>
      <button onclick={failed}>Couldn’t connect? Skip this receiver</button>
    </div>
  {/if}
{:else}<p>No available receiver. Try another search.</p>{/if}

<style>
  .review {
    display: grid;
    gap: 1rem;
    margin-top: 0.75rem;
  }
  @media (min-width: 56rem) {
    .review {
      grid-template-columns: minmax(0, 1.5fr) minmax(22rem, 1fr);
    }
  }

  .icon {
    padding: 0;
    width: 2.5rem;
    min-height: 2.5rem;
    flex: none;
    border: none;
    background: transparent;
  }
  .icon[aria-pressed='true'] svg {
    fill: currentColor;
  }
  details {
    margin-left: 2rem;
    font-size: 0.875rem;
    color: var(--mid);
  }
  summary {
    width: fit-content;
    line-height: 1.5rem;
  }
  .station {
    overflow-wrap: anywhere;
    border: 1px solid var(--edge);
    border-radius: 0.8rem;
    padding: 0.625rem 0.875rem;
    background: var(--paper);
    cursor: pointer;
  }
  .station:has(:checked) {
    border-color: var(--ink);
    box-shadow: inset 0 0 0 1px var(--ink);
  }
  .station input {
    width: 1.25rem;
    height: 1.25rem;
    flex: none;
    accent-color: var(--ink);
  }
  @media (min-width: 56rem) and (max-height: 50rem) {
    .station {
      padding-block: 0.25rem;
    }
  }
</style>
