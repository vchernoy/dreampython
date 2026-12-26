/**
 * Runs only in the disposable Course Platform checkout prepared by the pilot workflow.
 * Uses the real source-proof gate, compiler, preview serializer, worker and reader host.
 * Does not start Next/Clerk or deploy anything. Browser traffic remains loopback.
 */
import assert from "node:assert/strict";
import { createServer } from "node:http";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { fromHtml } from "hast-util-from-html";
import { build } from "esbuild";
import postcss from "postcss";
import tailwind from "@tailwindcss/postcss";
import { chromium } from "@playwright/test";
import { compileSitePageMdx } from "./lib/mdx-site-compile";
import { serializeSiteMdxPreviewHtml } from "./lib/mdx-site-preview-serialize";
import { approvedPythonSite } from "./lib/site-python-trust";
import { buildSiteMounts } from "./lib/build-site-mounts";
import { loadSite, loadSitePageSource, sitePageSlugsOnDisk } from "./lib/sites";
import { siteSearchLinks } from "./lib/site-canonical";
import { indexablePaths } from "./lib/sitemap";
import { sitePageView, SIGNED_OUT_SITE_VIEWER } from "./lib/site-access";
import { buildPythonHighlight } from "./scripts/build-python-highlight.mts";
import { PYTHON_ASSET_PATH } from "./lib/site-python-assets";
import { PythonHighlightApp } from "./tests/browser/python-highlight-app";

const book = path.resolve(process.env.DREAM_BOOK!);
const reports = path.resolve(process.env.DREAM_REPORT!);
assert.ok(process.env.DREAM_BOOK && process.env.DREAM_REPORT, "Use the disposable pilot workflow");
fs.mkdirSync(reports, { recursive: true });
const LANGS = [
  ["dream-python", "docs_en", "en"],
  ["dream-python-ru", "docs", "ru"],
] as const;
const controls = new Map([["operations-plus-product-on-numbers-strings-lists-tuples", 4], ["decorators", 8]]);
const codeSelector = "pre > code.language-py, pre > code.language-python";
const marker = 'pre > code[data-active-highlight="python"]';
const token = 'span[class^="active-code-"]';
const fences = (source: string): string[] =>
  [...source.matchAll(/^\x60\x60\x60(?:py|python)[ \t]*\n([\s\S]*?)^\x60\x60\x60[ \t]*$/gm)].map(m => m[1]!);
type Tree = { tagName?: string; type?: string; value?: string; properties?: Record<string, unknown>; children?: Tree[] };
function walk(node: Tree): Tree[] {
  return [node, ...(node.children ?? []).flatMap(walk)];
}
function text(node: Tree): string {
  return node.type === "text" ? node.value ?? "" : (node.children ?? []).map(text).join("");
}
function inspect(html: string, expected: string[]) {
  const nodes = walk(fromHtml(html, { fragment: true }) as Tree);
  const code = nodes.filter(n => n.tagName === "code" &&
    Array.isArray(n.properties?.className) &&
    (n.properties.className.includes("language-py") || n.properties.className.includes("language-python")));
  assert.deepEqual(code.map(text), expected, "Rendered Python text must match canonical fences");
  return code.map(n => n.properties?.dataActiveHighlight === "python");
}

type Fixture = { lang: "en" | "ru"; title: string; expected: string[]; marked: number; preview: string; plain: string };
const fixtures = new Map<string, Fixture>();
const totals: Record<string, { chapters: number; fences: number; marked: number }> = {};
const mountProblems: string[] = [];
const mounts = buildSiteMounts(Date.now(), (site, problem) => mountProblems.push(site + ": " + problem));
assert.deepEqual(mountProblems, []);
assert.equal(Object.keys(mounts.routes).length, 17);
assert.equal(Object.keys(mounts.languages).length, 32);

// Canonical preferences must not break public routing/mounts. Use the real
// platform's metadata and sitemap policy, not a parallel implementation.
const legacy = "https://dreampython.vchernoy.xyz";
const seoSources = LANGS.map(([site, folder, lang]) => {
  const meta = loadSite(site), pages = sitePageSlugsOnDisk(site);
  assert.equal(meta.visibility, "public");
  const expected = new Map([["index", legacy + "/README_" + lang.toUpperCase() + ".html"]]);
  for (const filename of fs.readdirSync(path.join(book, folder)).filter(f => f.endsWith(".md"))) {
    const chapter = filename.slice(0, -3);
    expected.set(chapter.replaceAll("_", "-"), legacy + "/" + folder + "/" + chapter + ".html");
  }
  assert.equal(pages.length, 17);
  assert.deepEqual([...expected.keys()].sort(), [...pages].sort());
  for (const page of pages) {
    assert.equal(meta.pages?.[page]?.canonical, expected.get(page));
    assert.equal(sitePageView(meta, page, SIGNED_OUT_SITE_VIEWER, Date.now())?.indexable, true);
    // External canonical leaves no hreflang pair, but the actual language routes remain.
    assert.deepEqual(siteSearchLinks(site, page, meta), { canonical: expected.get(page) });
  }
  return { slug: site, meta, pages };
});
assert.deepEqual(indexablePaths({ offerings: [], sites: seoSources }, Date.now()), ["/"]);
console.log("ACTUAL SEO: 34 public pages, matching legacy canonical, no duplicate sitemap entries or hreflang; mounted routes preserved");

for (const [site, folder, lang] of LANGS) {
  assert.equal(approvedPythonSite(site), true, "Actual fresh-source approval must pass");
  assert.equal(approvedPythonSite(site, []), false, "Default deny remains when not approved");
  const stats = totals[lang] = { chapters: 0, fences: 0, marked: 0 };
  for (const file of fs.readdirSync(path.join(book, folder)).sort().filter(f => f.endsWith(".md"))) {
    const chapter = file.slice(0, -3), slug = chapter.replaceAll("_", "-");
    const expected = fences(fs.readFileSync(path.join(book, folder, file), "utf8"));
    const source = loadSitePageSource(site, slug);
    assert.equal(source, fs.readFileSync(path.join(book, "content/sites", site, "pages", slug + ".mdx"), "utf8"));
    assert.deepEqual(fences(source), expected);
    const params = { siteSlug: site, pageSlug: slug, source, language: lang, signedOut: true };
    // Actual authenticated-preview serialization, with explicit approved local fixture source.
    const preview = await serializeSiteMdxPreviewHtml({ ...params, highlightPython: true });
    assert.equal(preview.ok, true, site + "/" + slug);
    if (!preview.ok) throw Error(preview.error);
    assert.equal(preview.highlightPython, true);
    const marks = inspect(preview.html, expected);
    const marked = marks.filter(Boolean).length;
    assert.ok(marked <= Math.min(expected.length, 8));
    stats.chapters++;
    stats.fences += expected.length;
    stats.marked += marked;
    const control = controls.get(slug);
    if (control === undefined) continue;
    assert.equal(marked, control, site + "/" + slug);
    assert.deepEqual(marks, expected.map((_, i) => i < control));
    // Confirm the actual signed-out reader compiler produces the same markers, and that
    // the plain compiler path adds none. Hydrate the platform's real reader host below.
    const reader = renderToStaticMarkup(await compileSitePageMdx({ ...params, highlightPython: true }));
    assert.deepEqual(inspect(reader, expected), marks);
    const plain = await serializeSiteMdxPreviewHtml({ ...params, highlightPython: false });
    assert.equal(plain.ok, true);
    if (!plain.ok) throw Error(plain.error);
    assert.equal(plain.highlightPython, undefined);
    assert.deepEqual(inspect(plain.html, expected), expected.map(() => false));
    fixtures.set(lang + "/" + slug, { lang, title: slug, expected, marked, preview: preview.html, plain: plain.html });
  }
  assert.equal(stats.chapters, 16);
  assert.equal(stats.fences, 383);
  assert.ok(stats.marked <= 100, "Do not widen the source-derived page cap");
}
console.log("ACTUAL SERVER:", JSON.stringify(totals), "routes=17 language entries=32");

// Reuse the platform's own browser fixture entry/client; the source HTML above
// came from the actual approved compiler/preview serializer, not a hand tokenizer.
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "dream-pilot-"));
const browser = await chromium.launch({ headless: true });
let server: ReturnType<typeof createServer> | undefined;
try {
  await buildPythonHighlight(tmp);
  const css = (await postcss([tailwind()]).process(fs.readFileSync("app/globals.css", "utf8"), { from: "app/globals.css" })).css
    + "\n" + fs.readFileSync("node_modules/@vchernoy/active-runtime/style.css", "utf8")
    + "\n" + fs.readFileSync("app/styles.css", "utf8");
  const bundle = await build({ entryPoints: ["tests/browser/python-highlight-entry.tsx"], bundle: true,
    write: false, format: "esm", splitting: true, outdir: path.join(tmp, "js"), jsx: "automatic",
    define: { "process.env.NODE_ENV": '"production"' } });
  const modules = new Map(bundle.outputFiles.map(f => ["/fixture-js/" + path.basename(f.path), f.text]));
  server = createServer((req, res) => {
    const url = new URL(req.url ?? "/", "http://localhost");
    if (modules.has(url.pathname)) {
      res.setHeader("Content-Type", "text/javascript"); res.end(modules.get(url.pathname)); return;
    }
    for (const [name, mime] of [["worker.js", "text/javascript"], ["highlight.css", "text/css"], ["notices.txt", "text/plain"]]) {
      if (url.pathname === PYTHON_ASSET_PATH + "/" + name) {
        res.setHeader("Content-Type", mime); res.end(fs.readFileSync(path.join(tmp, PYTHON_ASSET_PATH, name))); return;
      }
    }
    if (url.pathname === "/favicon.ico") { res.writeHead(204).end(); return; }
    const fixture = fixtures.get(url.pathname.replace(/^\/pilot\//, ""));
    if (!fixture) { res.writeHead(404).end(); return; }
    const mode = url.searchParams.get("mode") === "plain" ? "plain" : url.searchParams.get("mode") === "preview" ? "preview" : "reader";
    const props = { mode, html: mode === "plain" ? fixture.plain : fixture.preview, nextHtml: fixture.preview };
    const payload = JSON.stringify(props).replace(/</g, "\\u003c");
    res.setHeader("Content-Type", "text/html; charset=utf-8");
    res.setHeader("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; worker-src 'self'");
    res.end('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>' + css
      + '</style><div id="root">' + renderToStaticMarkup(createElement(PythonHighlightApp, props)) + '</div>'
      + '<script type="application/json" id="python-payload">' + payload + '</script><script type="module" src="/fixture-js/python-highlight-entry.js"></script>');
  });
  await new Promise<void>(resolve => server!.listen(0, "127.0.0.1", resolve));
  const address = server.address();
  assert.ok(address && typeof address !== "string");
  const origin = "http://127.0.0.1:" + address.port;
  const results: unknown[] = [];
  for (const [key, fixture] of fixtures) {
    for (const mode of ["reader", "preview"] as const) {
      const context = await browser.newContext({ viewport: { width: 390, height: 844 }, permissions: ["clipboard-read", "clipboard-write"] });
      try {
        // Never follow public article links or load external media in this test.
        await context.route("**/*", route => route.request().url().startsWith(origin + "/") ? route.continue() : route.abort());
        const page = await context.newPage();
        await page.addInitScript(() => {
          const Original = Worker;
          const trace = { count: 0, start: 0, end: 0 };
          Object.assign(window, { pilotTrace: trace });
          window.Worker = class extends Original {
            constructor(url: string | URL, options?: WorkerOptions) {
              super(url, options); trace.count++; trace.start = performance.now();
            }
            override terminate() { trace.end = performance.now(); super.terminate(); }
          };
        });
        const url = origin + "/pilot/" + key;
        const select = async (index: number) => {
          const selection = await page.locator(codeSelector).nth(index).evaluate(el => {
            const selected = window.getSelection()!;
            const range = document.createRange();
            range.selectNodeContents(el);
            selected.removeAllRanges(); selected.addRange(range);
            return selected.toString();
          });
          await page.keyboard.press("ControlOrMeta+C");
          const clipboard = await page.evaluate(() => navigator.clipboard.readText());
          await page.evaluate(() => window.getSelection()?.removeAllRanges());
          return { selection, clipboard };
        };
        const readCode = () => page.locator(codeSelector).evaluateAll(nodes => nodes.map(n => n.textContent));
        await page.goto(url + "?mode=plain");
        assert.deepEqual(await readCode(), fixture.expected);
        assert.equal(await page.locator(marker).count(), 0);
        const indices = [...new Set([0, fixture.expected.length - 1])];
        const baseline = [];
        for (const index of indices) {
          const copied = await select(index);
          assert.ok([fixture.expected[index], fixture.expected[index].slice(0, -1)].includes(copied.selection));
          assert.ok([fixture.expected[index], fixture.expected[index].slice(0, -1)].includes(copied.clipboard));
          baseline.push(copied);
        }
        await page.goto(url + "?mode=" + mode);
        await page.waitForFunction(() => (window as unknown as { pilotTrace: { end: number } }).pilotTrace.end > 0);
        assert.deepEqual(await readCode(), fixture.expected);
        assert.equal(await page.locator(marker).count(), fixture.marked);
        const colored = await page.locator(codeSelector).evaluateAll((nodes, tok) =>
          nodes.map(n => Boolean(n.querySelector(tok))), token);
        assert.deepEqual(colored, fixture.expected.map((_, i) => i < fixture.marked));
        for (let i = 0; i < indices.length; i++) assert.deepEqual(await select(indices[i]), baseline[i]);
        await page.waitForFunction(() => Array.from(document.styleSheets).some(s => s.href?.includes("/active-md-highlight/")));
        const firstToken = page.locator(marker + " " + token).first();
        await firstToken.scrollIntoViewIfNeeded();
        const light = await firstToken.evaluate(el => getComputedStyle(el).color);
        const codeFit = await page.locator(codeSelector).evaluateAll(nodes =>
          nodes.every(n => n.parentElement!.getBoundingClientRect().width <= window.innerWidth + 1));
        assert.ok(codeFit, "Code blocks must fit the mobile viewport (contents may scroll)");
        await page.screenshot({ path: path.join(reports, key.replace("/", "-") + "-" + mode + "-light.png") });
        await page.evaluate(() => document.documentElement.setAttribute("data-active-style", "chalkboard"));
        const dark = await firstToken.evaluate(el => getComputedStyle(el).color);
        assert.notEqual(light, dark);
        assert.deepEqual(await readCode(), fixture.expected);
        await page.screenshot({ path: path.join(reports, key.replace("/", "-") + "-" + mode + "-dark.png") });
        const trace = await page.evaluate(() => (window as unknown as { pilotTrace: { count: number; start: number; end: number } }).pilotTrace);
        assert.equal(trace.count, 1, "One worker per document");
        results.push({ key, mode, fences: fixture.expected.length, marked: fixture.marked,
          colored: colored.filter(Boolean).length, plain: colored.filter(x => !x).length,
          workerMs: Math.round(trace.end - trace.start), light, dark, width: 390, copyExact: true });
      } finally { await context.close(); }
    }
  }
  console.log("ACTUAL BROWSER:", JSON.stringify(results));
  fs.writeFileSync(path.join(reports, "results.json"), JSON.stringify({ totals, results }, null, 2) + "\n");
} finally {
  await browser.close();
  if (server) await new Promise<void>(resolve => server!.close(() => resolve()));
  fs.rmSync(tmp, { recursive: true, force: true });
}
