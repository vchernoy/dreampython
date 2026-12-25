# Dream on Python: generated ActivePress pilot

The two Markdown books under `docs_en/` and `docs/` remain the canonical authoring source. GitHub Pages/Jekyll, the original README chapter links and the existing custom domain are unchanged. The Jekyll config only excludes the newly added projection and pilot tooling, so no duplicate legacy pages are emitted. The public ActivePress projection under `content/sites/dream-python/` and `content/sites/dream-python-ru/` is generated, not a second editable book. Do not hand-edit it or use ActivePress draft publication to change generated pages.

## Reproduce

After changing canonical chapter source or its table of contents:

```sh
python3 tools/sync_activepress.py --write
python3 tools/sync_activepress.py --check
python3 -B -m unittest discover -s tests -v
```

The check verifies the exact generated files and every canonical Python fence (including fence labels and bytes); unexpected files are rejected instead of silently deleted. Only the three known prose conversions from the [reviewed migration study](research/activepress-migration.md) are applied outside fenced blocks. Generated metadata uses the established site mounts and stable chapter slugs. No Python execution markers or runtime are added.

CI runs the official Course Platform content checker at a pinned platform revision and an isolated highlighting pilot. The latter clones the generated public content from a synthetic local Git repository on a disposable CI checkout, runs the actual source sync and fresh-source proof, and temporarily approves only those two fixture sites and exact synthetic ref. It checks the actual site MDX compiler/preview serializer, all canonical fences and language routes, then uses the platform's own reader/preview browser fixture with the real CSS/worker on the four representative EN/RU pages. The browser test verifies source, markers, colored vs plain fallback, selection/clipboard, light/chalkboard palettes and mobile code width; timings, counts and screenshots are saved as a CI artifact. It is not a Next/Clerk live site or production domain check.

## Rollout remains separate

- The source-count upper bound before byte, line, aggregate, token and deadline limits is 100 marked out of 383 Python fences per language; no highlighting limits are changed. The four-fence operators chapter and 11-fence decorators chapter test the positive and overflow controls.
- The generated sites use public visibility solely so the mounted language route can be evaluated in the isolated fixture. This repository is not registered in Course Platform by this PR; no production trust entry, source token, access policy, customer, domain, deploy or indexing setting is changed.
- Before registration, the maintainer must review the pilot outcome and approve a separate rollout. Verify the proposed slugs and mount against the real registry (the isolated fixture cannot establish global uniqueness), confirm canonical/SEO/indexing and redirect choices with the legacy domain, and keep rollback as removing the new source/trust entry while leaving the legacy site intact. Do not deploy duplicate indexable material by accident. External references and the public TStr source link remain ordinary links.
- Keep generated pages read-only to platform publishing. No execution until a separately designed, security-reviewed sandbox and deliberate snippet-by-snippet pedagogical review are approved.

See [issue #7](https://github.com/vchernoy/dreampython/issues/7) for the pilot and rollout boundaries.
