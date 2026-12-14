export default {
  schema: '../services/gateway/schema.graphql',
  documents: 'src/lib/search.graphql',
  generates: {
    'src/lib/generated.ts': {
      plugins: ['typescript-operations', 'typed-document-node'],
      config: { avoidOptionals: { field: true }, useTypeImports: true },
    },
  },
}
