# Website

This website is built using [Docusaurus](https://docusaurus.io/), a modern static website generator.
The pages live in [`docs/`](./docs/index.md), and [`sidebars.ts`](./sidebars.ts) sets the navigation.

### Installation

```
$ npm ci
```

### Local Development

```
$ npm start
```

This command starts a local development server and opens up a browser window. Most changes are reflected live without having to restart the server.

### Build

```
$ npm run build
```

This command generates static content into the `build` directory and can be served using any static contents hosting service.

The API reference under `docs/api/generated` is generated from the package docstrings.
To regenerate it and build the site in one step, run `scripts/build_docs.sh` from the repository root.

### Deployment

The [`deploy-doc.yml`](../.github/workflows/deploy-doc.yml) workflow rebuilds the site and pushes it to the `gh-pages` branch when CI passes on `main`.
