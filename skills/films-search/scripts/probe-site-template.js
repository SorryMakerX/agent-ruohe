/**
 * Site Structure Probe Template
 *
 * Use this script to discover URL structures of new streaming sites.
 * NEVER guess URLs — always probe with Playwright.
 *
 * Usage:
 *   1. Copy this file to /tmp/probe_<site>.js
 *   2. Modify TARGET_URL and proxy settings
 *   3. Run: node /tmp/probe_<site>.js
 *   4. Analyze output to discover actual URL patterns
 */

const { chromium } = require('playwright');

// ==================== CONFIG ====================
const TARGET_URL = 'https://example.com';  // Change this
const USE_PROXY = true;                     // Set based on connectivity test
const PROXY_SERVER = 'http://127.0.0.1:7890';
const WAIT_MS = 15000;                      // Wait for CF verification + render
// =================================================

const ANTI_DETECT_SCRIPT = `
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
Object.defineProperty(navigator, 'plugins', { get: () => [1,2,3,4,5] });
Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN','zh','en'] });
window.chrome = { runtime: {} };
const orig = navigator.permissions.query;
navigator.permissions.query = (p) =>
  p.name === 'notifications'
    ? Promise.resolve({ state: Notification.permission })
    : orig(p);
`;

async function probeSite() {
  const launchOptions = {
    headless: true,
    args: [
      '--disable-blink-features=AutomationControlled',
      '--disable-dev-shm-usage',
      '--no-sandbox',
      '--disable-web-security',
      '--disable-features=IsolateOrigins,site-per-process'
    ]
  };

  if (USE_PROXY) {
    launchOptions.proxy = { server: PROXY_SERVER };
  }

  const browser = await chromium.launch(launchOptions);

  const context = await browser.newContext({
    userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    viewport: { width: 1920, height: 1080 },
    locale: 'zh-CN',
    timezoneId: 'Asia/Shanghai'
  });

  await context.addInitScript(ANTI_DETECT_SCRIPT);
  const page = await context.newPage();

  console.log(`[PROBE] Visiting ${TARGET_URL}`);
  await page.goto(TARGET_URL, {
    waitUntil: 'domcontentloaded',
    timeout: 30000
  });

  console.log(`[PROBE] Waiting ${WAIT_MS}ms for verification + render...`);
  await page.waitForTimeout(WAIT_MS);

  const title = await page.title();
  console.log(`[PROBE] Page title: ${title}`);

  if (title.includes('Just a moment') || title.includes('Checking')) {
    console.log('[PROBE] ⚠️ Still blocked by Cloudflare — increase WAIT_MS or check proxy');
    await browser.close();
    return;
  }

  // Extract all navigation links
  const navLinks = await page.evaluate(() => {
    return Array.from(document.querySelectorAll('a[href]'))
      .map(a => ({
        href: a.getAttribute('href'),
        text: a.textContent?.trim()?.substring(0, 60),
        parentTag: a.parentElement?.tagName,
        parentClass: a.parentElement?.className?.substring(0, 50)
      }))
      .filter(l => l.href && (l.href.startsWith('/') || l.href.includes(window.location.host)))
      .filter(l => l.text && l.text.length > 0);
  });

  console.log('\n=== NAVIGATION LINKS ===');
  // Deduplicate by href
  const uniqueLinks = [...new Map(navLinks.map(l => [l.href, l])).values()];
  uniqueLinks.slice(0, 30).forEach((l, i) => {
    console.log(`${i+1}. ${l.text}`);
    console.log(`   href: ${l.href}`);
    console.log(`   parent: <${l.parentTag} class="${l.parentClass}">`);
    console.log('');
  });

  // Extract menu structure
  const menuItems = await page.evaluate(() => {
    const selectors = ['nav a', 'header a', '.menu a', '[class*="nav"] a', '[class*="menu"] a'];
    const items = [];
    selectors.forEach(sel => {
      document.querySelectorAll(sel).forEach(a => {
        items.push({
          href: a.getAttribute('href'),
          text: a.textContent?.trim()?.substring(0, 40),
          selector: sel
        });
      });
    });
    return items;
  });

  console.log('\n=== MENU ITEMS ===');
  menuItems.slice(0, 20).forEach((m, i) => {
    console.log(`${i+1}. [${m.selector}] ${m.text} → ${m.href}`);
  });

  // Extract video/content links (customize pattern per site)
  const contentLinks = await page.evaluate(() => {
    return Array.from(document.querySelectorAll('a[href]'))
      .map(a => ({
        href: a.getAttribute('href'),
        text: a.textContent?.trim()?.substring(0, 80),
        hasImg: !!a.querySelector('img')
      }))
      .filter(l => l.href && l.href.match(/\/(video|watch|movie|detail|ja|en|cn)\//));
  });

  console.log('\n=== CONTENT LINKS (sample) ===');
  contentLinks.slice(0, 10).forEach((l, i) => {
    console.log(`${i+1}. ${l.text || '(no text)'}`);
    console.log(`   href: ${l.href}`);
    console.log(`   hasImg: ${l.hasImg}`);
    console.log('');
  });

  // Page text snippet for analysis
  const pageText = await page.evaluate(() => {
    return document.body.innerText.substring(0, 1000);
  });

  console.log('\n=== PAGE TEXT SNIPPET ===');
  console.log(pageText.substring(0, 500));

  await browser.close();
  console.log('\n[PROBE] Done!');
}

probeSite().catch(e => {
  console.error('ERROR:', e.message);
  process.exit(1);
});
