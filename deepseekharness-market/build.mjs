// deepseekharness.market: build the new site from this repository.
//
//   node deepseekharness-market/build.mjs <repository root> <output directory> [<caddy header snippet>]
//
// Machine files (docs/**, the DOCUMENTS whitelist, books, llms, .well-known, install.md) are produced by the very handler
// that serves dsh.ilang.guide (server/worker.mjs), with its upstream reads pointed at this checkout, so every byte equals
// what the old site returns for the same commit. The four human pages (home, install, market, agents) are rendered from
// deepseekharness-market/templates with data read from the same commit: docs/market/registry.json, server/content.mjs
// DOCUMENTS and TOOLS, and the install sentence on the old home page. Nothing is fetched from the network.
// The optional third argument receives a Caddy snippet that gives every machine file the Content-Type, Cache-Control,
// X-Robots-Tag and Vary the old handler sends for it; deploy/Caddyfile imports it and adds the headers common to all.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const ROOT = path.resolve(process.argv[2] || '.');
const OUT = path.resolve(process.argv[3] || path.join(ROOT, 'deepseekharness-market', 'out'));
const SNIPPET = process.argv[4] ? path.resolve(process.argv[4]) : null;
const HERE = path.join(ROOT, 'deepseekharness-market');
const SITE = 'https://deepseekharness.market';
const OLD = 'https://dsh.ilang.guide';
const DL_WIN = 'https://download.deepseek.com/desktop/dsh-latest-windows-x64.exe';
const DL_MAC = 'https://download.deepseek.com/desktop/dsh-latest-macos-arm64.dmg';
const HUMAN = new Set(['/index.html', '/install/index.html', '/market/index.html', '/agents/index.html', '/sitemap.xml', '/robots.txt', '/CNAME']);
// IndexNow: /<key>.txt on the host proves the host; the key is public by design, the file is the proof.
const INDEXNOW_KEY = 'c9390061719f45641fd3025db173d6aa';
// Google Search Console: the URL-prefix property https://deepseekharness.market/ is verified by this file; keep it.
const GSC_FILE = 'google1f18e2b026e70ecc.html';
// 百度搜索资源平台: the site https://deepseekharness.market is verified by this file; its body is the platform's public proof string, not a credential. Keep it.
const BAIDU_FILE = 'baidu_verify_codeva-pHeeSKBtIp.html';
const BAIDU_FILE_BODY = '279452457352d96591204c924fa21063';

const content = await import(pathToFileURL(path.join(ROOT, 'server', 'content.mjs')).href);
const worker = await import(pathToFileURL(path.join(ROOT, 'server', 'worker.mjs')).href);
const { DOCUMENTS, TOOLS, RAW_ROOT, documentUrl } = content;

// ---------------------------------------------------------------- the old site's handler, reading this checkout
function localFetch(url) {
  if (!url.startsWith(RAW_ROOT)) return Promise.resolve(new Response('not local', { status: 404 }));
  const rel = url.slice(RAW_ROOT.length).split('/').map(decodeURIComponent).join('/');
  const file = path.join(ROOT, ...rel.split('/'));
  if (!file.startsWith(ROOT + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) return Promise.resolve(new Response('missing', { status: 404 }));
  return Promise.resolve(new Response(fs.readFileSync(file), { status: 200 }));
}
const handler = worker.createHandler(localFetch);

function tracked(prefix) {
  try {
    return execFileSync('git', ['-C', ROOT, 'ls-files', '-z', '--', prefix], { encoding: 'utf8' }).split('\0').filter(Boolean);
  } catch {
    const out = [];
    (function walk(d) { for (const n of fs.readdirSync(path.join(ROOT, d))) { const r = d + '/' + n; fs.statSync(path.join(ROOT, r)).isDirectory() ? walk(r) : out.push(r); } })(prefix.replace(/\/$/, ''));
    return out;
  }
}

function write(rel, data) {
  const file = path.join(OUT, ...rel.replace(/^\//, '').split('/'));
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, data);
}

const KEPT = ['Content-Type', 'Cache-Control', 'X-Robots-Tag', 'Vary'];
async function serve(p) {
  const res = await handler(new Request(OLD + p.split('/').map(encodeURIComponent).join('/')), {});
  if (res.status !== 200) throw new Error(`${p}: the old site's handler returned ${res.status}`);
  const head = {};
  for (const name of KEPT) if (res.headers.has(name)) head[name] = res.headers.get(name);
  return { body: Buffer.from(await res.arrayBuffer()), type: res.headers.get('Content-Type'), head };
}

// ---------------------------------------------------------------- data for the human pages
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const zh = v => (v && typeof v === 'object') ? (v.zh ?? v.en ?? '') : (v ?? '');
const registry = JSON.parse(fs.readFileSync(path.join(ROOT, 'docs', 'market', 'registry.json'), 'utf8'));
const oldHome = fs.readFileSync(path.join(ROOT, 'docs', 'index.html'), 'utf8');
const sentence = (oldHome.match(/<textarea[^>]*id="install-command"[^>]*>([^<]+)<\/textarea>/) || [])[1]?.trim()
  || '帮我装 iLang DSH 工具包，照 https://ilang.cn/guide/dsh/install.md 做。';
const mcpUrl = (() => { try { return JSON.parse(fs.readFileSync(path.join(ROOT, 'docs', '.well-known', 'mcp', 'server-card.json'), 'utf8')).url || `${OLD}/mcp`; } catch { return `${OLD}/mcp`; } })();
let commit = 'unknown';
try { commit = execFileSync('git', ['-C', ROOT, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim(); } catch { /* a tarball */ }
const version = ((fs.readFileSync(path.join(ROOT, 'CITATION.cff'), 'utf8').match(/^version:\s*"?([^"\r\n]+)"?/m) || [])[1] || '').trim();
// The last commit that touched a page's inputs: the sitemap's lastmod and the page's dateModified. Null in a tarball.
function lastmod(...rels) {
  try { return execFileSync('git', ['-C', ROOT, 'log', '-1', '--format=%cI', '--', ...rels], { encoding: 'utf8' }).trim() || null; } catch { return null; }
}
const SHARED = ['deepseekharness-market/build.mjs', 'deepseekharness-market/assets', 'deepseekharness-market/templates/sprite.svg'];
const MODIFIED = {
  home: lastmod('deepseekharness-market/templates/index.html', 'docs/market/registry.json', 'docs/index.html', ...SHARED),
  install: lastmod('deepseekharness-market/templates/install.html', 'docs/index.html', 'CITATION.cff', ...SHARED),
  market: lastmod('deepseekharness-market/templates/market.html', 'docs/market/registry.json', ...SHARED),
  agents: lastmod('deepseekharness-market/templates/agents.html', 'server/content.mjs', 'docs/.well-known/mcp/server-card.json', ...SHARED),
};

const KIND = { skill: '内置技能', book: '工程书', plugin: '官方插件' };
const DOT = { skill: '', book: ' b2', plugin: ' b3' };
// Cut at a clause, never mid-word: a full stop ends cleanly, a comma gets "…", an enumeration comma gets "等".
function clause(text, max) {
  const t = String(text || '').trim();
  if (t.length <= max) return t;
  const head = t.slice(0, max + 1);
  const full = Math.max(head.lastIndexOf('。'), head.lastIndexOf('；'));
  if (full > max * 0.45) return t.slice(0, full) + '。';
  const comma = head.lastIndexOf('，'), dun = head.lastIndexOf('、'), c = Math.max(comma, dun);
  if (c > max * 0.4) return t.slice(0, c) + (c === dun ? '等' : '…');
  return t.slice(0, max) + '…';
}
function shortDesc(text, say) {
  let t = zh(text).trim().replace(/^说一句「[^」]*」(?:或「[^」]*」)*(?:加你的一句话)?(?:并给网址)?[，,]?\s*/, '');
  const stop = t.search(/[。；]/);
  if (stop > 0) t = t.slice(0, stop);
  return clause(t, 60);
}
// code-like runs in the admission rules: markers, paths with flags, registry fields
const codeRuns = s => s.replace(/(::[\w.:{]+|[\w-]+(?:\/[^\s，。；/]+)+\.(?:py|md)(?:\s--[\w-]+)*|registry\.npmjs\.org|dist\.integrity|sha256|linted)/g, '<code>$1</code>');
function repoName(url) { return String(url || '').replace(/^https?:\/\/github\.com\//, '').replace(/\.git$/, ''); }
function tile(e) {
  const rows = [];
  const add = (k, v) => { if (v) rows.push(`<dt>${k}</dt><dd>${v}</dd>`); };
  add('作者', esc(e.author)); add('许可', esc(e.license));
  if (e.get === 'kit') add('工具包文件', `<a href="https://github.com/adsorgcn/DeepSeekHarness/blob/main/${esc(e.manifest)}" target="_blank" rel="noopener"><code>${esc(e.manifest)}</code></a>`);
  const up = e.upstream || {};
  if (up.repo) add('上游仓库', `<a href="${esc(up.repo)}" target="_blank" rel="noopener">${esc(repoName(up.repo))}</a>`);
  if (up.doi) add('DOI', `<a href="https://doi.org/${esc(up.doi)}" target="_blank" rel="noopener">${esc(up.doi)}</a>`);
  if (up.tag) add('版本标签', `<code>${esc(up.tag)}</code>`);
  if (up.commit) add('来源提交', `<code>${esc(up.commit)}</code>`);
  if (e.npm) { add('npm 包', `<a href="https://www.npmjs.com/package/${esc(e.npm.name)}" target="_blank" rel="noopener">${esc(e.npm.name)}</a>`); add('npm integrity', `<code>${esc(e.npm.integrity)}</code>`); }
  if (e.sha256_lf) add('SHA-256 · LF', `<code>${esc(e.sha256_lf)}</code>`);
  const acts = [];
  if (e.say) acts.push(`<button class="btn btn-secondary btn-sm copy" type="button" data-copy-text="${esc(e.say.split(' / ')[0])}" aria-label="复制口令「${esc(e.say)}」"><svg aria-hidden="true"><use href="#i-copy"/></svg><span>说一句「${esc(e.say.split(' / ')[0])}」</span></button>`);
  if (e.kind === 'plugin') acts.push(`<button class="btn btn-secondary btn-sm copy" type="button" data-copy-text="${esc(e.name)}"><span>复制包名</span></button>`);
  return `<article class="tile rv" id="${esc(e.name)}">
  <div class="k${DOT[e.kind] || ''}">${KIND[e.kind] || esc(e.kind)}</div>
  <h3>${esc(zh(e.title))}</h3>
  <div class="meta"><code>${esc(e.name)}</code><span class="ver">v${esc(e.version)}</span></div>
  <p class="clamp">${esc(clause(zh(e.description), 92))}</p>
  <div class="acts">${acts.join('')}</div>
  <details><summary>版本与来源</summary><dl>${rows.join('')}</dl></details>
</article>`;
}
const entries = registry.entries || [];
const byKind = k => entries.filter(e => e.kind === k);
const seenSay = new Set();
const commands = entries.filter(e => e.say && (e.kind === 'book' || e.kind === 'plugin')).filter(e => {
  const key = e.say.split(' / ')[0].trim(); if (seenSay.has(key)) return false; seenSay.add(key); return true;
}).map(e => `<a class="tile rv" href="/market/#${esc(e.name)}">
  <p class="say-big"><span class="ps">「</span>${esc(e.say)}」</p>
  <p>${esc(shortDesc(e.description, e.say))}</p>
  <span class="go">${KIND[e.kind]} · ${esc(zh(e.title).replace(/（[^）]*）$/, ''))}<svg aria-hidden="true"><use href="#i-next"/></svg></span>
</a>`).join('\n');
const tools = TOOLS.map(t => `<article class="tile rv"><div class="k">只读工具</div><h3>${esc(t.title)}</h3><div class="meta"><code>${esc(t.name)}</code></div><p>${esc(t.description)}</p></article>`).join('\n');
const docs = DOCUMENTS.map(d => `<div class="item"><h3>${esc(d.title)}</h3><code title="${esc(d.path)}">${esc(d.path)}</code>
  <div class="acts"><a class="btn btn-secondary btn-sm" href="/${d.path.split('/').map(encodeURIComponent).join('/')}" target="_blank" rel="noopener">打开</a><a class="btn btn-secondary btn-sm" href="${esc(documentUrl(d.path))}" target="_blank" rel="noopener">GitHub 原文</a></div></div>`).join('\n');
const gate = registry.gate || {};
const gateRows = [['清单', gate.manifest], ['校验', gate.validator], ['钉死', gate.pin], ['许可', gate.license], ['插件', gate.plugin]]
  .filter(([, v]) => v).map(([k, v]) => `<div><b>${k}</b><span>${codeRuns(esc(String(v).replace(/^[^：]{1,6}：/, '')))}</span></div>`).join('\n');

// ---------------------------------------------------------------- partials
const PAGES = { home: '/', install: '/install/', market: '/market/', agents: '/agents/' };
const NAV = { home: '首页', install: '安装教程', market: '插件市场', agents: 'Agent 接入' };
const head = (title, desc, canon) => `<meta charset="utf-8">
<script>document.documentElement.classList.add('js')</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${SITE}${canon}">
<link rel="icon" href="/ag/img/icon.svg" type="image/svg+xml">
<link rel="icon" href="/ag/img/icon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/ag/img/icon-180.png">
<meta name="theme-color" content="#ffffff">
<meta name="baidu-site-verification" content="codeva-pHeeSKBtIp">
<meta property="og:type" content="website">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(desc)}">
<meta property="og:url" content="${SITE}${canon}">
<meta property="og:image" content="${SITE}/ag/img/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="/ag/fonts/google-sans-flex-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/ag/ag.css?v=${commit.slice(0, 7)}">
<!--JSONLD-->`;
const header = active => `<header class="top">
  <div class="wrap">
    <a class="brand" href="/"><img src="/ag/img/icon.svg" alt="" width="26" height="26"><span>DeepSeek Harness<span class="suffix">&nbsp;一键满配</span></span></a>
    <nav class="nav" id="site-nav" aria-label="页面">
      <a href="/"${active === 'home' ? ' aria-current="page"' : ''}>首页</a>
      <a href="/install/"${active === 'install' ? ' aria-current="page"' : ''}>安装教程</a>
      <a href="/market/"${active === 'market' ? ' aria-current="page"' : ''}>插件市场</a>
      <a href="/agents/"${active === 'agents' ? ' aria-current="page"' : ''}>Agent 接入</a>
      <a href="/#faq">常见问题</a>
    </nav>
    <div class="acts">
      <a class="btn btn-secondary btn-sm" href="${OLD}/" target="_blank" rel="noopener">工具包说明<svg aria-hidden="true"><use href="#i-arrow"/></svg></a>
      <a class="btn btn-primary btn-sm" href="/#download">下载</a>
      <button class="menu" type="button" aria-label="菜单" aria-expanded="false" aria-controls="site-nav"><i></i><i></i></button>
    </div>
  </div>
</header>`;
const footer = `<footer>
  <div class="wrap">
    <div class="foot-grid">
      <p class="big">下载，贴一句<span class="pe">，</span><br>就装好了。</p>
      <div class="foot-links">
      <div><h3>本站</h3><ul>
        <li><a href="/">首页</a></li>
        <li><a href="/install/">安装教程</a></li>
        <li><a href="/market/">插件市场</a></li>
        <li><a href="/agents/">Agent 接入</a></li>
      </ul></div>
      <div><h3>工具包</h3><ul>
        <li><a href="${OLD}/" target="_blank" rel="noopener">说明文档</a></li>
        <li><a href="https://github.com/adsorgcn/DeepSeekHarness" target="_blank" rel="noopener">GitHub</a></li>
        <li><a href="https://gitee.com/monetize/DeepSeekHarness" target="_blank" rel="noopener">国内镜像</a></li>
      </ul></div>
      <div><h3>更多</h3><ul>
        <li><a href="https://www.deepseek.com/harness/" target="_blank" rel="noopener">DeepSeek 官方页</a></li>
        <li><a href="https://ilang.ai/" target="_blank" rel="noopener">iLang</a></li>
        <li><a href="https://doi.org/10.5281/zenodo.23998664" target="_blank" rel="noopener" title="DOI 10.5281/zenodo.23998664">引用 DOI</a></li>
      </ul></div>
      </div>
    </div>
    <div class="legal">
      <p>DeepSeek Harness 由 DeepSeek 官方发布，下载按钮指向其官方地址。<span class="nb">iLang DSH 工具包</span>是开源的第三方工具包（MIT），由 <span class="nb">iLang Inc.</span> 维护；同一份内容也在 <a href="${OLD}/" target="_blank" rel="noopener">dsh.ilang.guide</a>。</p>
      <span>© 2026 iLang Inc. · 构建 <code>${commit.slice(0, 7)}</code></span>
    </div>
  </div>
</footer>
<script src="/ag/ag.js?v=${commit.slice(0, 7)}" defer></script>`;
const sprite = fs.readFileSync(path.join(HERE, 'templates', 'sprite.svg'), 'utf8');

// {{IMG:name}} -> a responsive <img> from assets/img/<name>-<width>.webp; every width present is offered
const IMGDIR = path.join(HERE, 'assets', 'img');
function img(name) {
  const ws = fs.readdirSync(IMGDIR).filter(f => f.startsWith(name + '-') && f.endsWith('.webp'))
    .map(f => Number(f.slice(name.length + 1, -5))).filter(Number.isInteger).sort((a, b) => a - b);
  if (!ws.length) throw new Error(`no image ${name} in assets/img`);
  const wide = name.startsWith('hero-'), big = ws[ws.length - 1];
  const sizes = wide ? '(max-width: 1180px) 94vw, 1080px' : '(max-width: 880px) 92vw, 560px';
  const load = wide ? 'loading="eager" fetchpriority="high"' : 'loading="lazy" decoding="async"';
  return `<img src="/ag/img/${name}-${big}.webp" srcset="${ws.map(w => `/ag/img/${name}-${w}.webp ${w}w`).join(', ')}" sizes="${sizes}" width="${wide ? 1536 : 1024}" height="1024" alt="" ${load}>`;
}

// ---------------------------------------------------------------- structured data: one JSON-LD graph per page
const ORG = { '@type': 'Organization', '@id': 'https://ilang.ai/#org', name: 'iLang Inc.', url: 'https://ilang.ai/', logo: `${SITE}/ag/img/icon-180.png`, sameAs: ['https://github.com/ilang-ai', 'https://x.com/ilanginc'] };
const WEBSITE = { '@type': 'WebSite', '@id': `${SITE}/#website`, url: `${SITE}/`, name: 'DeepSeek Harness 一键满配', inLanguage: 'zh-CN', publisher: { '@id': 'https://ilang.ai/#org' } };
const plain = h => String(h).replace(/<[^>]+>/g, '').replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
// the FAQ section of a rendered page, question by question
function faqOf(html) {
  const sec = (html.match(/<section class="sec faq"[\s\S]*?<\/section>/) || [])[0] || '';
  return [...sec.matchAll(/<details>\s*<summary>([\s\S]*?)<\/summary>\s*<p>([\s\S]*?)<\/p>\s*<\/details>/g)]
    .map(m => ({ '@type': 'Question', name: plain(m[1]), acceptedAnswer: { '@type': 'Answer', text: plain(m[2]) } }));
}
function jsonld(active, meta, html) {
  const url = `${SITE}${PAGES[active]}`;
  const page = { '@type': active === 'market' ? 'CollectionPage' : 'WebPage', '@id': `${url}#webpage`, url, name: meta.title, description: meta.description, inLanguage: 'zh-CN', isPartOf: { '@id': `${SITE}/#website` } };
  if (MODIFIED[active]) page.dateModified = MODIFIED[active];
  const graph = [ORG, WEBSITE, page];
  if (active !== 'home') graph.push({ '@type': 'BreadcrumbList', itemListElement: [
    { '@type': 'ListItem', position: 1, name: NAV.home, item: `${SITE}/` }, { '@type': 'ListItem', position: 2, name: NAV[active], item: url }] });
  if (active === 'home') graph.push({ '@type': 'SoftwareApplication', '@id': `${SITE}/#toolkit`, name: 'iLang DSH 工具包', alternateName: 'DeepSeekHarness',
    description: '面向 DeepSeek Harness 用户的开源工具包：本地记忆、新手教程、一键安装、技能库。', url: `${SITE}/`, installUrl: `${SITE}/install/`,
    applicationCategory: 'DeveloperApplication', operatingSystem: 'Windows, macOS, Linux', softwareVersion: version || undefined,
    license: 'https://opensource.org/license/mit', isAccessibleForFree: true, offers: { '@type': 'Offer', price: '0', priceCurrency: 'CNY' },
    author: { '@id': 'https://ilang.ai/#org' }, sameAs: ['https://github.com/adsorgcn/DeepSeekHarness', `${OLD}/`] });
  if (active === 'install') graph.push({ '@type': 'HowTo', '@id': `${url}#howto`, name: '安装 DeepSeek Harness 与 iLang DSH 工具包', description: meta.description, inLanguage: 'zh-CN',
    image: `${SITE}/ag/img/og.jpg`, supply: [{ '@type': 'HowToSupply', name: 'DeepSeek 账号' }],
    tool: [{ '@type': 'HowToTool', name: 'Windows 10 及以上（64 位）或 macOS 13 及以上（Apple 芯片）的电脑' }],
    step: [
      { '@type': 'HowToStep', position: 1, name: '下载并打开 DeepSeek Harness', text: '从 DeepSeek 官方地址下载桌面软件，装好打开，按提示登录 DeepSeek 账号。', url: `${url}#s1` },
      { '@type': 'HowToStep', position: 2, name: '新建任务，选创造模式，贴这一句', text: `选创造模式后粘贴：${sentence} 它检测环境，缺什么逐项问你，点头才装，软件只从官方源下载。`, url: `${url}#s2` },
      { '@type': 'HowToStep', position: 3, name: '关掉窗口，重开，贴一句', text: '新开任务，把 dsh-memory 文件夹选成工作区，贴「进我的记忆体目录，看看上次到哪了。」它第一句汇报上次做到哪，就是装好了。', url: `${url}#s3` }] });
  if (active === 'market') graph.push({ '@type': 'ItemList', '@id': `${url}#list`, name: '插件市场', numberOfItems: entries.length, itemListElement: entries.map((e, i) => ({
    '@type': 'ListItem', position: i + 1, item: { '@type': e.kind === 'plugin' ? 'SoftwareApplication' : 'CreativeWork', name: zh(e.title), url: `${url}#${e.name}`, version: String(e.version || ''), description: clause(zh(e.description), 160) } })) });
  if (active === 'agents') graph.push({ '@type': 'WebAPI', '@id': `${url}#mcp`, name: 'iLang DSH 公开只读 MCP', url: mcpUrl, documentation: `${SITE}/openapi.json`, provider: { '@id': 'https://ilang.ai/#org' },
    description: `${TOOLS.length} 个只读工具查阅 ${DOCUMENTS.length} 项公开资源：安装说明、工程书、技能、市场索引。Streamable HTTP，无需账号或密钥。` });
  const faq = faqOf(html);
  if (faq.length) graph.push({ '@type': 'FAQPage', '@id': `${url}#faq`, mainEntity: faq });
  return `<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@graph': graph }).replace(/</g, '\\u003c')}</script>`;
}

function render(name, active) {
  let t = fs.readFileSync(path.join(HERE, 'templates', name), 'utf8');
  const meta = JSON.parse((t.match(/<!--meta(\{.*?\})-->/s) || [])[1] || '{}');
  t = t.replace(/<!--meta\{.*?\}-->\n?/s, '');
  t = t.replace(/\{\{IMG:([a-z0-9-]+)\}\}/g, (m, n) => img(n));
  const vals = {
    HEAD: head(meta.title, meta.description, PAGES[active]), SPRITE: sprite, HEADER: header(active), FOOTER: footer,
    INSTALL_SENTENCE: esc(sentence), MCP_URL: esc(mcpUrl), DL_WIN, DL_MAC, OLD, COMMANDS: commands, TOOLS: tools, DOCS: docs, GATE: gateRows,
    SKILLS: byKind('skill').map(tile).join('\n'), BOOKS: byKind('book').map(tile).join('\n'), PLUGINS: byKind('plugin').map(tile).join('\n'),
    N_SKILLS: byKind('skill').length, N_BOOKS: byKind('book').length, N_PLUGINS: byKind('plugin').length, N_DOCS: DOCUMENTS.length, N_TOOLS: TOOLS.length,
    INDEX_URL: `${OLD}/market/index.json`, VERSION: esc(version),
  };
  t = t.replace(/\{\{([A-Z_]+)\}\}/g, (m, k) => {
    if (!(k in vals)) throw new Error(`${name}: unknown placeholder ${m}`);
    return String(vals[k]);
  });
  t = t.replace('<!--JSONLD-->', () => jsonld(active, meta, t));
  return trimPairs(t);
}

// A closing bracket followed by Chinese punctuation leaves a full em of air ("」，"); trim it by hand in text only
// (never inside tags, <title>, <script>, <style>, <pre>, <code>, <svg>), the same on every system.
function trimPairs(html) {
  const SKIP = /^<(title|script|style|pre|code|svg|textarea)\b/i, parts = html.split(/(<[^>]*>)/);
  let skip = null;
  for (let i = 0; i < parts.length; i++) {
    const p = parts[i];
    if (p.startsWith('<')) {
      if (skip) { if (new RegExp(`^</${skip}\\s*>`, 'i').test(p)) skip = null; }
      else { const m = p.match(SKIP); if (m && !p.endsWith('/>')) skip = m[1]; }
      continue;
    }
    if (!skip) parts[i] = p.replace(/」(?=[，。、；：！？])/g, '<span class="cl">」</span>');
  }
  return parts.join('');
}

// ---------------------------------------------------------------- build
fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });
const types = {};
const heads = {};
const paths = new Set();
for (const f of tracked('docs/')) paths.add('/' + f.slice('docs/'.length));
for (const d of DOCUMENTS) paths.add('/' + d.path);
for (const p of [...paths].sort()) {
  if (HUMAN.has(p)) continue;
  const { body, type, head } = await serve(p);
  write(p, body);
  types[p] = type;
  heads[p] = head;
}
write('/index.html', render('index.html', 'home'));
write('/install/index.html', render('install.html', 'install'));
write('/market/index.html', render('market.html', 'market'));
write('/agents/index.html', render('agents.html', 'agents'));
for (const f of ['ag.css', 'ag.js']) write('/ag/' + f, fs.readFileSync(path.join(HERE, 'assets', f)));
for (const d of ['img', 'fonts']) for (const f of fs.readdirSync(path.join(HERE, 'assets', d))) write(`/ag/${d}/${f}`, fs.readFileSync(path.join(HERE, 'assets', d, f)));
write('/favicon.ico', fs.readFileSync(path.join(HERE, 'assets', 'img', 'favicon.ico')));  // the site's own icon; /favicon.svg stays the toolkit's, byte for byte
write('/robots.txt', `User-agent: *\nAllow: /\nSitemap: ${SITE}/sitemap.xml\n`);
write('/sitemap.xml', `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${Object.entries(PAGES).map(([k, p]) => `  <url><loc>${SITE}${p}</loc>${MODIFIED[k] ? `<lastmod>${MODIFIED[k]}</lastmod>` : ''}</url>`).join('\n')}\n</urlset>\n`);
write(`/${INDEXNOW_KEY}.txt`, INDEXNOW_KEY);
write(`/${GSC_FILE}`, `google-site-verification: ${GSC_FILE}`);
write(`/${BAIDU_FILE}`, BAIDU_FILE_BODY);
const record = { site: SITE, source: 'https://github.com/adsorgcn/DeepSeekHarness', commit, files: paths.size + 10, pages: Object.values(PAGES), indexnow_key: INDEXNOW_KEY, modified: MODIFIED, machine_files_from: 'server/worker.mjs createHandler over this checkout', install_sentence: sentence, types };
write('/_build.json', JSON.stringify(record, null, 1) + '\n');
if (SNIPPET) {
  // One named matcher per distinct header set; deferred so these win over what file_server guesses from the extension.
  const q = v => '"' + String(v).replace(/\\/g, '\\\\').replace(/"/g, '\\"') + '"';
  const groups = new Map();
  for (const [p, h] of Object.entries(heads)) { const k = JSON.stringify(KEPT.map(n => h[n] ?? null)); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(p); }
  const lines = [`# generated by deepseekharness-market/build.mjs from ${commit}; do not edit`];
  let i = 0;
  for (const [k, ps] of groups) {
    const vals = JSON.parse(k);
    lines.push(`@m${i} path ${ps.map(q).join(' ')}`, `header @m${i} {`);
    KEPT.forEach((n, j) => { if (vals[j] != null) lines.push(`\t${n} ${q(vals[j])}`); });
    lines.push('\tdefer', '}');
    i++;
  }
  const out = lines.join('\n') + '\n';
  fs.mkdirSync(path.dirname(SNIPPET), { recursive: true });
  fs.writeFileSync(SNIPPET, out);
}
const digest = createHash('sha256').update(fs.readFileSync(path.join(OUT, 'index.html'))).digest('hex').slice(0, 12);
console.log(`built ${commit.slice(0, 7)} -> ${OUT}: ${Object.keys(types).length} machine files, ${Object.keys(PAGES).length} pages, home ${digest}`);
