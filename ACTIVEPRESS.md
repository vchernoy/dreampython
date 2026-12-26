# Dream on Python: generated ActivePress pilot

The two Markdown books under `docs_en/` and `docs/` remain the canonical authoring source. GitHub Pages/Jekyll, the original README chapter links and the existing custom domain are unchanged. The Jekyll config only excludes the newly added projection and pilot tooling, so no duplicate legacy pages are emitted. The public ActivePress projection under `content/sites/dream-python/` and `content/sites/dream-python-ru/` is generated, not a second editable book. Do not hand-edit it or use ActivePress draft publication to change generated pages.

## Reproduce

After changing canonical chapter source or its table of contents:

```sh
python3 tools/sync_activepress.py --write
python3 tools/sync_activepress.py --check
python3 -B -m unittest discover -s tests -v
```

The check verifies the exact generated files and every canonical Python fence (including fence labels and bytes); unexpected files are rejected instead of silently deleted. Only the three known prose conversions from the [reviewed migration study](research/activepress-migration.md) are applied outside fenced blocks. Generated metadata uses the established site mounts and stable chapter slugs. During the approved public rollout, every generated page uses an external HTTPS `canonical` pointing to its corresponding existing legacy page: English chapters under `/docs_en/<original_filename>.html`, Russian chapters under `/docs/<original_filename>.html`, and the indexes at `/README_EN.html` / `/README_RU.html`. The original underscore spelling is preserved. This is a search-engine preference for the old copy, not a guarantee of de-indexing or access control; ActivePress leaves these pages out of its sitemap and hreflang pairs while the public bilingual mount continues working. No Python execution markers or runtime are added.

CI runs the official Course Platform content checker at a pinned platform revision and an isolated highlighting pilot. The latter clones the generated public content from a synthetic local Git repository on a disposable CI checkout, runs the actual source sync and fresh-source proof, and temporarily approves only those two fixture sites and exact synthetic ref. It checks the actual site MDX compiler/preview serializer, all canonical fences and language routes, then uses the platform's own reader/preview browser fixture with the real CSS/worker on the four representative EN/RU pages. The browser test verifies source, markers, colored vs plain fallback, selection/clipboard, light/chalkboard palettes and mobile code width; timings, counts and screenshots are saved as a CI artifact. It is not a Next/Clerk live site or production domain check.

## Rollout and SEO

- The original pinned 0.40.0 CI pilot tests the four-fence operators and 11-fence decorators controls. The independently verified 0.41.0 viewport-demand pilot marked all 383 fences per language; both controls color in full when scrolled. See [recorded evidence in #7](https://github.com/vchernoy/dreampython/issues/7#issuecomment-8080859018). No highlighting limits are changed.
- The maintainer approved a public bilingual launch while preserving the old site as the preferred search copy. The generated sites remain public to support the language mount. The projection and its canonical metadata do not themselves register the repository, change platform trust or deploy.
- Before separate platform registration, verify the proposed slugs and mount against the real registry (the isolated fixture cannot establish global uniqueness), confirm the old canonical targets resolve, and verify the live metadata and sitemap after deployment. Keep the legacy domain, site and redirects unchanged; rollback is removing the new source/trust entry while leaving the legacy site intact. A future move of the primary search copy to ActivePress needs a separate decision, with self-canonical metadata, reciprocal hreflang, sitemap and old-host redirect verification. External references and the public TStr source link remain ordinary links.
- Keep generated pages read-only to platform publishing. No execution until a separately designed, security-reviewed sandbox and deliberate snippet-by-snippet pedagogical review are approved.

See [issue #7](https://github.com/vchernoy/dreampython/issues/7) for the pilot and rollout boundaries.
