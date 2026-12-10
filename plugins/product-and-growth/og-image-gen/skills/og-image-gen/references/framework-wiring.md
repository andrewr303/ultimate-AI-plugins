# Framework wiring

Where to put the render surface, and where the tags must be printed so crawlers, which run no JavaScript, receive them. Check the installed framework version before following an example; APIs move between majors.

| Stack | Render surface | Tags printed by |
| --- | --- | --- |
| Next.js App Router | `app/og/[name]/page.tsx` with `export const metadata = { robots: { index: false } }`, or a Storybook story | `metadata` / `generateMetadata` in `app/layout.tsx` and pages. Set `metadataBase` so relative image paths become absolute. A file named `app/opengraph-image.png` is also picked up automatically |
| Next.js Pages Router | `pages/og/[name].tsx` with a `noindex` meta | `next/head` in `_app.tsx`, `_document.tsx` or per page (server-rendered) |
| Vite + React, Vue or Svelte SPA | An extra HTML entry served by the dev server (for example `og.html` plus a small `main` file, or a dedicated `vite.*.config.ts`), so nothing ships in the app bundle | `index.html` in the project root. Client head managers (`react-helmet`, `@unhead`) are invisible to crawlers unless a prerender or SSR step writes their output into HTML |
| Vite SPA with SSR or prerender | Same as above | The SSR template, prerender script or edge function that writes `<head>`; keep `index.html` seeds consistent with it |
| Astro | `src/pages/og/[name].astro` with `<meta name="robots" content="noindex">` | The layout's `<head>`; `Astro.site` builds absolute URLs |
| Remix / React Router framework mode | A route module with a `meta` export containing `noindex` | Route `meta` exports, merged with parents |
| SvelteKit | `src/routes/og/[name]/+page.svelte` | `<svelte:head>` in the layout and pages |
| Nuxt | `pages/og/[name].vue` | `useSeoMeta` / `useHead`, or `app.head` in `nuxt.config` |
| TanStack Start | `routes/og.$name.tsx` | The route's `head` option |
| Gatsby | `src/pages/og/{name}.js` | The `Head` export |
| Static HTML, Hugo, Jekyll, Eleventy | A standalone HTML page next to the site's CSS and fonts, opened through a local server | The head partial or layout (`jekyll-seo-tag`, Hugo `partials/head`) |
| WordPress, Shopify, other CMS | A static HTML page that loads the theme's CSS and fonts | The SEO plugin or theme head snippet; the image is usually set in the admin, so hand the file and values to the owner |

## Development overlays to hide in captures

`scripts/capture.mjs` hides these by default: `#__next-build-indicator`, `nextjs-portal`, `[data-nextjs-dialog-overlay]`, `[data-nextjs-dialog]`, `[data-nextjs-toast]`, `vite-error-overlay`, `astro-dev-toolbar`, `.tsqd-parent-container`, `.TanStackRouterDevtools`, `[class*="ReactQueryDevtools"]`, `[data-sonner-toaster]`, `.Toastify`, `#webpack-dev-server-client-overlay`. Add others with `--hide "<selector>"`; keep selectors narrow.

## Checking what crawlers receive

- Build, then read the built HTML for the page (`dist/index.html`, `.next/server/app/...`, `build/`), or start the production preview server and `curl` it.
- A dev server may serve unsubstituted placeholders (`%VITE_SITE_URL%`) or client-only tags that production handles differently; verify built output before claiming the tags are right.
- `python3 -I scripts/check_og.py --html <file> --image <public image> --site <https://origin>` checks the tags against the file.
