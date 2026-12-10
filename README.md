# Oceanic Rocks — Virtual Showroom 3D

## Handoff for developers and AI agents

**Purpose:** a premium coastal jewelry boutique for mobile and desktop, with a virtual walk from the garden to the reception and curated showcases. Visitors inspect rotating 3D jewelry, open genuine product photos and full descriptions, then purchase on the official store.

- Live: https://ignacioduce.github.io/oceanic-rocks-showroom/?v=46
- Repository: https://github.com/ignacioduce/oceanic-rocks-showroom
- Source of truth for product data: https://oceanicrocks.cl/ (Jumpseller)
- Branch: main; GitHub Pages static hosting, root directory. No backend required for visitors.

## Current architecture (V46)

| File | Responsibility |
| --- | --- |
| index.html | Small bootstrap, fetches and validates 17 base fragments, applies V44/V45/V46 runtime patches and writes the assembled HTML. |
| v42-data/part-00.txt … part-16.txt | Immutable V42 HTML/CSS/JS and embedded imagery (8,301,428 JS characters; FNV-style checksum 1334954351). |
| scripts/sync_catalog.py | Fetches the actual public product pages; extracts the description, preserving paragraph/list line breaks; produces catalog-official.json. |
| catalog-official.json | Generated full-description cache keyed by exact product slug; First sync succeeded; 40 product descriptions reported, no errors. |
| .github/workflows/sync-catalog.yml | Catalog synchronization on workflow changes, manual invocation and weekly schedule. |

The implementation is vanilla JS + HTML/CSS, WebGL panoramic background with software fallback, and canvas-rendered 3D meshes/selected rendered atlases for jewelry. It is a panoramic virtual showroom, not a fully navigable geometric building. Do not promise physically accurate jewelry models: miniatures are referential. Real photography is authoritative.

Base fragments are NOT individual HTML documents and must be concatenated exactly in numerical order with no added separators. Much of their size is embedded image data. Avoid editing these blobs directly unless deliberately rebuilding the base and updating its length/checksum. Preserve the existing visual assets and official photos; do not replace them with AI-generated jewelry photos.

## Key implementation points

- Part 00: style/layout and initial markup.
- Part 13: products array (40 entries), collections, scenes, panorama rendering, go(), enterReception(), drawWorld(), pointer navigation.
- Part 14: jewelry meshes, renderRingMesh(), renderRing(), original frame loop and photo/detail functions.
- Part 16: latest photo gallery, lightbox, display-case layout and miniature renderer, spinLoop(), openShelf(), travelCase().
- V44 loader patch: fixes specific Galaxy and Moksha image galleries and updates navigation. Some V44 descriptions were summaries, NOT source text.
- V45 loader patch: rotation defaults on, pause/resume maintains position; rotating miniatures use 48 frames per six-second cycle, caching and capped miniature resolution. All collection navigation shares travelCase(), with pull-back, turn, approach, and display reveal. Reduced-motion preference shortens the camera movement.
- V46 loader patch: reads catalog-official.json and overlays p.desc for each matching slug; missing official text is flagged instead of presenting a summary as the full text.

## Product catalog rules

Seven curated collections: Atlantis, Dusty, Saturn, Alderaan Moon, Trinity, Galaxy, Moksha Eyes. Current showroom selection has 40 product entries; that does not mean the entire store has only 40 products. Do not add unrelated collections without owner approval.

Match by exact product slug, not display name. Use the complete visible product description verbatim; never substitute short SEO snippets, invented claims, translated text, or AI summaries. Preserve all paragraphs, bullets, sizes and materials. Exclude navigation, related products and site footer. Validate against the official product page; HTML theme selectors can change. The official product price, variants, stock, and checkout remain the source of truth. Current checkout links to the official store rather than a confirmed native cart integration.

Photos: retain all official photos and their order, deduplicate by actual Jumpseller image ID, maintain full-resolution zoom, and verify each image loads. Product detail keeps photo left and description right on desktop; adapt to narrow mobile screens. Never confuse an embedded texture or cropped render with an additional official product photo.

## Run and maintain

1. Clone the repository and run `python -m http.server 8000` from root. Open http://localhost:8000/?v=46. Opening index.html as file:// will not work reliably because of fetch.
2. Install scraper dependencies: `python -m pip install requests beautifulsoup4`.
3. Run `python scripts/sync_catalog.py` with internet access. Inspect catalog-official.json: expected count 40; verify errors is empty and verified_this_run equals expected. Check the descriptions against the visible product pages, especially Galaxy Bella and Moksha Caribe.
4. Commit generated JSON and publish via Pages. A commit from GITHUB_TOKEN may not trigger a branch-based Pages rebuild; verify the public JSON separately and trigger a Pages build or push from an authorized user if needed. Never expose store credentials. The scraper uses public pages, not authenticated API access.
5. When releasing a new version, update visible title/loading version and cache-busting query; test the assembled HTML, preserve data integrity and verify Pages deploy before claiming completion.

## Acceptance checklist / current open work

- [x] First catalog sync succeeds; generated JSON reports 40 descriptions, zero extraction errors.
- [ ] Manually compare all extracted descriptions with the visible source and confirm full fidelity.
- [ ] Audit all official images per product, not just gallery counts; include Galaxy and Moksha.
- [ ] Mobile Safari and desktop Chrome: automatic rotation immediately on every vitrina; pause/resume; no frozen or blank canvas, including Saturn.
- [ ] From reception select Atlantis and any other collection; smooth camera retreat/turn/approach, no abrupt jump; previous/next and return to reception use same transition.
- [ ] Open product: full gallery, price, description, full-size image and official purchase link; scroll long descriptions without clipping; close returns to the same collection/page.
- [ ] Check touch dragging, portrait/landscape, keyboard, reduced motion and software fallback.
- [ ] Verify GitHub Actions and live GitHub Pages deployment; code committed does not equal deployment confirmed.

As of V46 code handoff, initial catalog scrape succeeded (40 reported, no errors). Production browser/device testing and live Pages deployment are not confirmed. Do not label this final or production-verified until checklist evidence exists.

## Instructions for the next AI

Read this file and index.html first; inspect only targeted base fragments. Reproduce issues before changing code. Prefer narrow, testable changes; retain V42 assets. Check exact anchors before modifying loader patches, and fail explicitly if they change. For a larger refactor, extract normal source files and keep generated assets separate, but do not silently replace the present architecture. Add tests, make small commits, publish, verify live URLs and report remaining blockers honestly. Never invent product text, photos, stock, or successful deployment.
