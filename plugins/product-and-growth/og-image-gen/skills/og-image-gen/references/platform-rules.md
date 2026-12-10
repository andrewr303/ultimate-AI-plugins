# Share preview platform rules

Reviewed 2026-12-10. Platforms change these without notice: recheck the linked page before quoting a limit as current, and say when you could not.

## What each platform reads

| Platform | Reads | Image guidance | File limit | Shows beside the image | Source |
| --- | --- | --- | --- | --- | --- |
| Open Graph protocol | `og:image`, `og:image:secure_url`, `og:image:type`, `og:image:width`, `og:image:height`, `og:image:alt` | None | None | Defined by each consumer | [ogp.me](https://ogp.me/) |
| Apple Messages (iOS, macOS) | `og:image`, `og:title`, `og:site_name`, icons (`apple-touch-icon`, favicon, `<link rel="icon">`), `og:video` | At least 900 px wide; under 150 px wide may be ignored or shown as an icon. Icons square, at least 108 px | HTML page 1 MB; image, icons and video together 10 MB | Title and domain | [TN3156 Create rich previews for Messages](https://developer.apple.com/documentation/technotes/tn3156-create-rich-previews-for-messages) (2024-04-30) |
| Facebook (also Messenger) | `og:*` | 1200 × 630 recommended; 600 × 315 or larger for the large layout; below that and above 200 × 200 it renders as a small square | 8 MB | Domain, title, description | [Images in Link Shares](https://developers.facebook.com/docs/sharing/webmasters/images), [Link Sharing FAQ](https://developers.facebook.com/docs/sharing/webmasters/faq) |
| LinkedIn | `og:*` | 1200 × 627 minimum, 1.91:1 | 5 MB | Title, domain | [Make your website shareable on LinkedIn](https://www.linkedin.com/help/linkedin/answer/46687) |
| X | `twitter:*`, falling back to `og:*` for title, description and image | `summary_large_image`: 2:1, at least 300 × 157, at most 4096 × 4096 | 5 MB per third-party guides; X's own page was not readable at review time | Domain overlaid on the image (observed); title varies by client | [Cards markup](https://developer.x.com/en/docs/x-for-websites/cards/overview/markup) |
| WhatsApp | `og:*` | At least 300 px wide, aspect 4:1 or narrower | Under 600 KB documented; many site owners report previews disappearing above about 300 KB | Title, description, domain | [WhatsApp link previews](https://developers.facebook.com/documentation/business-messaging/whatsapp/link-previews/) |
| Slack | `og:*`, `twitter:*` | None published | None published | Site name, title, description | Observed behavior |
| Discord | `og:*`, `twitter:card`, `theme-color` | `summary_large_image` shows the large image | None published | Site name, title, description; `theme-color` colors the embed's side bar | Observed behavior |

Notes that change decisions:

- **No JavaScript.** Apple states that link previews do not run JavaScript or follow `<meta http-equiv="refresh">` redirects; server redirects are followed. Other crawlers behave the same in practice. Tags must be in the HTML the server returns.
- **Same tags for every user agent.** Apple asks for identical metadata on mobile and desktop responses.
- **Text in the image.** Apple advises against text in preview images, because the image may be shown small enough to make it unreadable, and recommends putting text in metadata. Treat any text in the card as a large, short bonus; the card must still work when it cannot be read.
- **Site name in titles.** Apple advises keeping the site name out of `og:title` and putting it in `og:site_name`, so the preview does not repeat it.
- **Alt text.** `twitter:image:alt` takes at most 420 characters ([Cards markup](https://developer.x.com/en/docs/x-for-websites/cards/overview/markup)). `og:image:alt` has no published limit; keep both to one or two sentences.
- **Caching.** Facebook, LinkedIn, X, Slack and Messages cache what they fetched. Facebook's Sharing Debugger and LinkedIn's Post Inspector refresh their own caches; the others refresh on their own schedule, so a new image URL is the reliable way to publish a change.
- **X Card Validator.** The validator page stopped rendering previews in 2022 (observed). Check a card by pasting the link into the post composer.

## Adopted defaults

These are this skill's choices, made to satisfy every row above at once. They are defaults, not platform rules; a user or repository rule can override them.

| Item | Default | Reason |
| --- | --- | --- |
| Frame | 1200 × 630 CSS px | Meets Facebook's recommendation, LinkedIn's minimum and Apple's 900 px width; 1.905:1 |
| Output | 1200 × 630 PNG, sRGB, opaque, not animated | Smallest file that meets every row; transparency renders unpredictably on light and dark previews |
| High-density output | 2400 × 1260 (`--scale 2`) only when the file stays within budget | Sharper on dense screens, but roughly two to three times the bytes |
| Byte budget | Target 300 KB, hard ceiling 600 KB | WhatsApp's documented limit and the lower limit site owners report |
| Safe margins | 60 px from every edge for essential content | Rounded corners and slight crops on several clients |
| X overlay zone | Keep the bottom-left 360 × 80 px free of essential content | X draws the domain there |
| 2:1 crop | Nothing essential in the top and bottom 15 px | X shows 2:1, trimming a 1.905:1 image |
| Square crop | Brand mark inside the centered 630 × 630 square | Some chat clients and small layouts show a square thumbnail |
| Title size | 56 px or larger, one or two short lines | Reads at about 19 px when the card displays 400 px wide |
| Other text | 28 px or larger; nothing under 24 px | Smaller text is noise at thumbnail size |
| Contrast | Title and logo at least 4.5:1 against the pixels behind them | Thumbnails lose detail; measure on the rendered pixels |
| Alt text | One or two sentences describing what the image shows | Within X's 420-character limit |
