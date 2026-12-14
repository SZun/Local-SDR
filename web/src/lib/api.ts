import { offline, type Directory, type Health } from './fallback'
import type { SearchInput, SearchResult, Status } from './contracts'
import type { ApolloClient } from '@apollo/client/core'

let snapshot: Promise<Directory> | undefined
const endpoint = import.meta.env.VITE_API_URL as string | undefined
function directory() {
  return (snapshot ??= fetch('./directory.json', {
    cache: 'no-cache',
    signal: AbortSignal.timeout(3800),
  })
    .then(async (r): Promise<Directory> => {
      if (!r.ok) throw Error('Directory unavailable')
      return r.json()
    })
    .catch((err: unknown) => {
      snapshot = undefined
      throw err
    }))
}

export async function startup() {
  if (endpoint)
    void fetch(new URL('./refresh', endpoint), {
      method: 'POST',
      credentials: 'omit',
      signal: AbortSignal.timeout(4000),
    }).catch(() => {})
  try {
    return (
      'Directory · ' +
      new Date((await directory()).updatedAt).toLocaleDateString(undefined, { dateStyle: 'medium' })
    )
  } catch {
    return 'Directory unavailable'
  }
}

let apollo: Promise<ApolloClient> | undefined
async function connect() {
  const [
    { ApolloClient, HttpLink, InMemoryCache, ApolloLink },
    { GraphQLWsLink },
    { createClient },
  ] = await Promise.all([
    import('@apollo/client/core'),
    import('@apollo/client/link/subscriptions'),
    import('graphql-ws'),
  ])
  const socket = new GraphQLWsLink(
    createClient({ url: endpoint!.replace(/^http/, 'ws'), retryAttempts: 2 }),
  )
  return new ApolloClient({
    cache: new InMemoryCache(),
    queryDeduplication: false,
    link: ApolloLink.split(
      (op) => op.operationType === 'subscription',
      socket,
      new HttpLink({ uri: endpoint, fetchOptions: { cache: 'no-store' } }),
    ),
  })
}

const reportUrl =
  'https://raw.githubusercontent.com/SZun/callsign-to-local-sdr/receiver-health/health.json'
let lastCheck: Health | undefined
async function websites(catalog: Directory, signal: AbortSignal) {
  async function read(url: string) {
    try {
      const response = await fetch(url, {
        cache: 'no-store',
        credentials: 'omit',
        referrerPolicy: 'no-referrer',
        signal: AbortSignal.any([signal, AbortSignal.timeout(1100)]),
      })
      if (!response.ok) return
      const data: Health = await response.json()
      if (
        data.directory !== catalog.updatedAt ||
        !Array.isArray(data.reachable) ||
        !data.reachable.every((id) => typeof id === 'string') ||
        !Number.isFinite(Date.parse(data.checkedAt))
      )
        return
      if (
        !lastCheck ||
        lastCheck.directory !== data.directory ||
        Date.parse(data.checkedAt) > Date.parse(lastCheck.checkedAt)
      )
        lastCheck = data
    } catch {
      signal.throwIfAborted()
    }
  }
  await Promise.all([read(reportUrl), read('./health.json')])
  return lastCheck?.directory === catalog.updatedAt ? lastCheck : undefined
}

export async function search(
  input: SearchInput,
  caller: AbortSignal,
  onStage?: (text: string) => void,
): Promise<SearchResult> {
  caller.throwIfAborted()
  const signal = AbortSignal.any([caller, AbortSignal.timeout(4900)])
  const stage = (text: string) => {
    signal.throwIfAborted()
    onStage?.(text)
  }
  const run = async (): Promise<SearchResult> => {
    if (endpoint) {
      try {
        const [client, { FindReceiversDocument }] = await Promise.all([
          (apollo ??= connect()),
          import('./generated'),
        ])
        stage('Checking station location and live availability…')
        const result = await client.query({
          query: FindReceiversDocument,
          variables: { input },
          fetchPolicy: 'no-cache',
          context: {
            fetchOptions: { signal: AbortSignal.any([signal, AbortSignal.timeout(3100)]) },
          },
        })
        if (result.data) return result.data.findReceivers
      } catch {
        signal.throwIfAborted()
      }
    }
    stage('Reading receiver directory…')
    const catalog = await directory()
    if (!catalog.receivers.length) return offline(input, signal, catalog, stage)
    stage('Checking receiver websites…')
    const health = await websites(catalog, signal)
    if (!health) throw Error('Website checks unavailable')
    return offline(input, signal, catalog, stage, health)
  }
  return new Promise((resolve, reject) => {
    const abort = () => reject(signal.reason)
    signal.addEventListener('abort', abort, { once: true })
    run()
      .then(resolve, reject)
      .finally(() => signal.removeEventListener('abort', abort))
  })
}

export function subscribe(ids: string[], onStatus: (value: Status) => void): () => void {
  if (!endpoint || !ids.length) return () => {}
  let closed = false
  let stop = () => {}
  void Promise.all([(apollo ??= connect()), import('apollo-runes'), import('./generated')])
    .then(([client, { Subscription }, { AvailabilityDocument }]) => {
      if (closed) return
      const stream = new Subscription(AvailabilityDocument, {
        client,
        variables: { ids },
        fetchPolicy: 'no-cache',
        onData: (data) => {
          if (!closed) onStatus(data.availability)
        },
      })
      stop = () => stream.stop()
    })
    .catch(() => {})
  return () => {
    closed = true
    stop()
  }
}
