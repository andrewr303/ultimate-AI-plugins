# OG Image Gen

Make the picture a link shows when someone shares it in iMessage, X, LinkedIn, Facebook, Slack, Discord or WhatsApp, and the meta tags that publish it.

Version 1.0.0. Platform limits are dated 2026-12-10.

## Try it

After installing from the [host guide](../../../docs/hosts.md), open your target project and select [`og-image-gen`](skills/og-image-gen/SKILL.md). Try this prompt.

> Our shared links show an old homepage screenshot. Give me five share image options built from our real logo, fonts and product, then wire the one I pick into the Open Graph and X card tags.

## What it does

The workflow builds the card as a real 1200 × 630 page in the project's own stack, so the shipped logo, fonts, colors and components render exactly as they do on the site. It never redraws the logo, invents metrics or features, or adds stock art.

1. **Discover.** Framework, where head tags are printed (and whether crawlers, which run no JavaScript, see them), tokens, fonts, logo master, homepage pitch, real product screens, and every existing reference to the current share image, including tests and cache headers.
2. **Build.** A dev-only render surface (a story, harness page or extra HTML entry) or a `noindex` route, with one of five composition recipes: brand-led, headline-led, product-led, proof-led or pattern-led.
3. **Capture.** `scripts/capture.mjs` screenshots the frame with Playwright, fails on a wrong frame size, broken image or missing font, and captures several variations in one run.
4. **Look.** `scripts/sheet.mjs` shows the image at 400 and 300 px, with safe-area guides, an X-style 2:1 crop with the domain label, a Messages-style caption and a square crop, or several options side by side for a decision.
5. **Publish.** Saves the image under a new URL so caches refetch it, and updates every tag emitter, JSON-LD field, registry and test in sync.
6. **Verify.** `scripts/check_og.py` checks the file (size, format, opacity, byte budget) and the served tags (absolute `https` URL, unresolved placeholders, width, height and type against the file, alt text, card type), then the project's own checks run. The report lists the debugger links for each platform.

## Requirements

- Node.js 18 or newer and Playwright with a Chromium browser, from the target project or already on the machine. The scripts install nothing; pass `--executable-path` or set `OG_CHROMIUM_PATH` to use an existing browser.
- Python 3.9 or newer for `check_og.py` (standard library only).
- The target project's dev server, so the card renders with its real fonts and components.

## Contents

| Path | Purpose |
| --- | --- |
| `skills/og-image-gen/SKILL.md` | The workflow and rules |
| `skills/og-image-gen/references/platform-rules.md` | What each platform reads, its documented limits with sources, and this skill's adopted defaults |
| `skills/og-image-gen/references/composition-recipes.md` | Five layouts and how to build a variation set |
| `skills/og-image-gen/references/framework-wiring.md` | Where the render surface and tags go in each common stack |
| `skills/og-image-gen/scripts/capture.mjs` | Playwright capture of `[data-og-frame]`, with variations |
| `skills/og-image-gen/scripts/sheet.mjs` | Preview and comparison sheets |
| `skills/og-image-gen/scripts/check_og.py` | Image and tag checks |
| `tests/` | Unit tests for `check_og.py` and a synthetic render surface for smoke-testing the Node scripts |

## Checks

From this directory:

```sh
python3 -I -m unittest discover -s tests
```

Smoke-test the browser scripts against the synthetic fixture (writes to `/tmp/og-smoke`):

```sh
node skills/og-image-gen/scripts/capture.mjs --url "file://$PWD/tests/fixtures/og-frame.html?v={v}" --out "/tmp/og-smoke/og-{v}.png" --variants a,b
```

```sh
node skills/og-image-gen/scripts/sheet.mjs compare --image /tmp/og-smoke/og-a.png --label "A" --image /tmp/og-smoke/og-b.png --label "B" --out /tmp/og-smoke/compare.png
```

## Limits

- The preview sheet approximates common link previews to judge crops and legibility. It is not a render from any platform; check the real result with each platform's debugger after deployment.
- Platform limits change without notice. `references/platform-rules.md` names its sources and review date; recheck them before quoting a limit as current.
- The skill writes the image and tags in the project. Deploying, and refreshing platform caches, are the user's steps.

See `CHANGELOG.md` for releases and `PROVENANCE.md` for sources.
