# Provenance

The skill merges three OG image skill drafts supplied by the repository owner on 2026-12-10:

- A Next.js-oriented draft covering codebase analysis, a dedicated `/og-image` route, Playwright capture at 1200 × 630, metadata configuration and social debugger links.
- A brand-kit draft covering composition from existing brand material, an unaltered logo master, no fake buttons, untrusted inputs, alt text rules, a tag fragment and a verification checklist.
- A product-shot draft covering a short title over the real product interface, built from real components and data that reads as real, a 2x capture script with dev-overlay hiding, and capture pitfalls.

Changes from the drafts:

- Platform facts were rechecked on 2026-12-10 against first-party pages where they were readable (Apple TN3156, Facebook's Images in Link Shares and FAQ, LinkedIn Help, WhatsApp link preview docs, X Cards markup through search results) and are kept in one dated reference with sources, instead of inline numbers.
- Apple's advice to keep text out of preview images and the site name out of `og:title` is reflected in the rules, so cards must work when their text is unreadable.
- The default output is 1200 × 630 at 1x, with 2x as an option, to keep files under WhatsApp's limit.
- The retired X Card Validator is replaced by checking the card in the post composer.
- The scripts were written for this package: `capture.mjs` (capture, variations, frame, image and font checks), `sheet.mjs` (preview and comparison sheets) and `check_og.py` (image and tag checks, standard library only).

No third-party code or assets are bundled.
