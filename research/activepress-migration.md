# DreamPython on ActivePress: local migration study (review required)

## Recommendation

Keep **one public DreamPython content repository**. Course Platform already loads any number of repositories for one customer and supports public sites with a mounted language section. No new repository, fork of the educational material, Python execution service, user database, or custom calculator framework is needed. Keep the authoring Markdown, standalone Python scripts, tests, and legacy Jekyll site together so the existing Git history, links and bilingual content are not lost.

Adopt a generated site projection only after review:

- Authoritative `docs_en/*.md` and `docs/*.md` stay canonical source for both existing GitHub Pages and ActivePress. Generate (rather than independently hand-edit) `content/sites/dream-python/pages/*.mdx` and `content/sites/dream-python-ru/pages/*.mdx` plus each `site.yaml` deterministically. Commit generated files only if the current Course Platform sync mechanism requires them at build time (it reads the existing content tree from Git, not an arbitrary script). A CI regeneration diff check prevents skew. Avoid editing generated copies through admin unless a canonical-source roundtrip is designed; initially disable publish tokens for this source.
- Register the same public GitHub repo once under the existing customer in Course Platform. The public source requires no GitHub token. User records and credentials stay in their existing private repositories, not here.
- Use English `/s/dream-python/<chapter-slug>` and Russian `/s/dream-python/ru/<chapter-slug>`. The Russian site remains an independent language content tree mounted under the parent; each of the 16 chapter pairs can declare a translation. Use the existing mount machinery rather than new routing logic. Keep original table-of-contents order and preserve stable slugs.
- Initially the old GitHub Pages site and custom CNAME `dreampython.vchernoy.xyz` remain untouched. Before a public launch, make a deliberate canonical/SEO and redirect decision for old chapter URLs, README entry points, `#heading` anchors, assets and external links. Course Platform's redirect manifest handles its own site paths, not arbitrary external Jekyll addresses. A different host/domain also needs ownership/configuration approval. Do not duplicate indexed content without choosing a canonical location.
- If the author later retires Jekyll, an alternative is a one-time migration to MDX as the single canonical form with GitHub README links to the new site. That avoids generated-file duplication but is less reversible and changes current GitHub reading/editing conventions. There is no reason for a separate repository unless future distribution, permission or licensing policies truly differ. Public chapters should not be moved into a private investing source.

## Reproduced evidence

The checked content is DreamPython main `8f9fbf0981a402a0a6dbcfb8da8396b37e5bec29` after the first three audit fixes. It has 16 bilingual chapter pairs (32 Markdown files), an existing Jekyll CNAME, one executable TStr module, and standard-library chapter smoke/regression tests. The chapter inventory has 383 Python-labeled fences per language (766 total). All 766 dedented Python fences parse to AST; this includes intentional incremental fragments and exercises, not 766 independently executable complete programs. Of 270 function definitions per language across those parsed snippets, 34 lack at least one parameter/return annotation (excluding self/cls); teaching examples with deliberate partial code still need a contextual audit rather than mechanically adding Any. The new tests cover the exercised snippets, not every possible behavior of all chapters.

We used the real Course Platform content check and server rendering, from `vchernoy/course-platform` commit `652262942bdc81555c9fd3f76928b2823db7a72c` (relevant content/MDX/mount implementations), pinned ActiveMD packages 0.38.0, with Node 22.16.0. This is a pinned local measurement; normal full platform/check/deploy CI is still required for publication.

1. Copy raw Markdown into two site trees and create two index pages: **2 sites / 34 pages**. Actual checker: **2 errors and 37 warnings**. Both sliding-window chapters contain unescaped prose `k << n`; MDX interprets the literal less-than character as JSX. The mortgage and bootcamp currency amounts (e.g. dollar signs immediately followed by numbers) are parsed as math delimiters, producing invalid/Unicode KaTeX warnings. A generic search/replace over the entire source would corrupt Python code or actual mathematical expressions.
2. Only normalize the known prose cases outside fenced blocks. Escape the less-than pair, escape dollar signs only for the known two currency chapters, and rewrite the specific relative TStr source-code link to its public GitHub file URL; leave other Markdown alone. Use a local generated index preserving original README order and an explicit language mount. Actual checker: **34 pages, 0 errors, 0 warnings**. No private sources, remote calls, account data, or production config used.
3. Independently call the actual site-page MDX compiler and render its returned React elements to static HTML for all pages, with local preview and signed-out context. Inspect every `pre > code.language-py`: **766 exact matches** compared with both the original code-fence bytes and generated MDX; **956 total pre blocks**. Currency text, comparison text and representative KaTeX markup checked in both languages. This confirms static code preservation, not that every program is runnable or highlighted.
4. Actual `buildSiteMounts()` local output: **17 Russian route entries** and **32 reciprocal translation metadata entries** (16 chapter pairs). The English/Russian indexes have explicit navigation links. No DNS changes, actual deployment, browser UI/SEO verification, or production link redirects were attempted. A public slug conflict check against all configured real sources remains a rollout task.

## Highlighting and interactions

This local conversion does not depend on executing Python. Current reader output preserves the `language-py` code class and plain code content. Verify attractive readable static highlighting on both light/dark/mobile panels separately; coordinate with ActiveMD #105 and its highlighting study rather than duplicate tokenizer code. Code highlighting should not alter any code bytes or add a full programming runtime simply to color a snippet. The optional runtime study (#686) found meaningful compatibility and tracing differences and unresolved sandbox/JS bridge/resource limits; do not expose arbitrary Python Run until there is a security-reviewed bounded execution model. Static text is the trustworthy default. The teaching source contains partial code snippets, expected outputs, intentional mistakes and external library examples; do not display a Run button indiscriminately.

Once the book is published and stable, add a small number of actual interactive ActiveMD examples (e.g. sliding-window state, recursive calls/memoization, mortgage formula comparison) only if they teach something the static code cannot. Calc may simulate bounded algorithms, but should not pretend to execute Python. Preserve the native Python version and tests. Larger safe algorithm visualizations are optional. No visual editing of all 32 chapters is required.

## Reproduce (local only)

The generator is research-only. It refuses to overwrite existing output or write inside the DreamPython checkout. It doesn't commit site metadata, change the platform source list, register domains, or publish anything. Use two adjacent public checkouts named `dreampython` and `course-platform` and an adjacent disposable `preview` directory. Install the platform dependencies per its normal instructions and use Node 22. Code generation itself uses only the Python standard library.

```sh
cd dreampython
python -B -m unittest discover -s tests -v
python -B tools/preview_activepress.py --output ../raw-preview --raw
python -B tools/preview_activepress.py --output ../preview
cp research/activepress-render-check.ts ../preview/render-check.ts
cd ../preview
export TSX_TSCONFIG_PATH="$(cd ../course-platform && pwd)/tsconfig.json"
export TSX_DISABLE_CACHE=1
node --import ../course-platform/node_modules/tsx/dist/loader.mjs \
  --conditions=import ../course-platform/scripts/check-content.ts
node --import ../course-platform/node_modules/tsx/dist/loader.mjs \
  --conditions=import render-check.ts
```

Repeat the content checker from `raw-preview` to see the deliberately unnormalized baseline. The render check is specifically for this measured corpus; if the source evolves, update the representative assertions alongside it. It writes local HTML excerpts and the generated mount manifest, not a live server. The repository's ordinary Python CI tests the deterministic projection and refuses unsafe overwrite; a later production content projection should use Course Platform's official reusable content-check workflow, normal CI and preview deployment when approved.

## Proposed rollout (requires maintainer approval)

1. Review repository layout and generated-file policy; agree site names, language URLs, and relationship to the old domain. Complete high-confidence editorial audit items and static code syntax coloring.
2. Add committed content projection in the same repo, local tests and course-platform reusable content-check CI. Recheck canonical/coverage rules, chapter/anchor links, code copyability, responsive layout and translations on a disposable preview deployment.
3. Only after review, add the public repo to the existing customer's source list, initially in a suitable access/visibility mode. A mounted language section requires public parent/content, so exercise it in an isolated local/preview environment rather than exposing a supposed private production draft.
4. Make explicit canonical and old-link redirect choices, then publish with maintainer approval; verify both languages, sitemap, indexing, public vs admin boundaries, and rollback plan. No user data or payment flow needed.

**Decision requested:** use the existing DreamPython repository and reversible generated projection, or prefer a one-time canonical move to MDX? The evidence favors the first option while the old site is still useful. This PR contains no production content, dependency or deployment change and must stay unmerged until the maintainer has reviewed the proposed design.
