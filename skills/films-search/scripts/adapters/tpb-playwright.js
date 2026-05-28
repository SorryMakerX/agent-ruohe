/**
 * TPB (The Pirate Bay) Playwright Adapter
 * 
 * Structure: <li class="list-entry">
 *   <span class="list-item item-name item-title"><a>Title</a></span>
 *   <span class="list-item item-size">Size</span>
 *   <span class="list-item item-seed">Seeders</span>
 *   <a href="magnet:?xt=urn:btih:...">Magnet</a>
 */

const { BaseAdapter } = require('./base-adapter');

async function tpbPlaywrightAdapter(query, options = {}) {
  const { maxResults = 5, timeout = 60000 } = options;

  console.log(`[TPB-PW] 搜索: ${query}`);

  let browser;
  try {
    const searchUrl = `https://thepiratebay.org/search.php?q=${encodeURIComponent(query)}&cat=0`;
    
    const { page, browser: br } = await BaseAdapter.launchPage(searchUrl, {
      waitMs: 3000,
      timeout: 25000,
      userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    });
    browser = br;

    const title = await page.title();
    console.log(`[TPB-PW] 页面标题: ${title}`);

    // Extract structured results
    const results = await page.$$eval('li.list-entry', (rows, max) => 
      rows.slice(0, max).map(row => {
        const titleEl = row.querySelector('.item-title a');
        const magnetEl = row.querySelector('a[href^="magnet:"]');
        const sizeEl = row.querySelector('.item-size');
        const seedersEl = row.querySelector('.item-seed');
        const leechersEl = row.querySelector('.item-leech');
        const categoryEl = row.querySelector('.item-type');

        const magnetHref = magnetEl?.href || '';
        // Extract info hash
        const hashMatch = magnetHref.match(/btih:([a-fA-F0-9]{40})/);
        
        return {
          title: titleEl?.textContent?.trim() || '',
          magnet: magnetHref,
          infoHash: hashMatch ? hashMatch[1] : null,
          size: sizeEl?.textContent?.trim() || '',
          seeders: parseInt(seedersEl?.textContent?.trim()) || 0,
          leechers: parseInt(leechersEl?.textContent?.trim()) || 0,
          category: categoryEl?.textContent?.trim() || '',
          detailUrl: titleEl?.href || ''
        };
      })
    , maxResults);

    console.log(`[TPB-PW] 提取到 ${results.length} 条结果`);

    await browser.close();

    // Normalize results — skip dummy/placeholder entries
    return results
      .filter(r => r.magnet && r.infoHash && !r.infoHash.match(/^0+$/))
      .map(r => ({
        title: r.title,
        category: 'movie_tv',
        kind: 'download',
        linkType: 'magnet',
        url: r.magnet,
        infoHash: r.infoHash,
        quality: detectQuality(r.title),
        size: r.size,
        seeders: r.seeders,
        leechers: r.leechers,
        source: 'The Pirate Bay',
        sourceTier: 'registry',
        confidence: 0.85,
        detailUrl: r.detailUrl || null
      }));

  } catch (error) {
    if (browser) await browser.close().catch(() => {});
    console.error('[TPB-PW] 错误:', error.message);
    throw error;
  }
}

function detectQuality(title) {
  const t = title.toLowerCase();
  if (t.includes('4k') || t.includes('2160p')) return '4K';
  if (t.includes('1080p') || t.includes('1080')) return '1080P';
  if (t.includes('720p') || t.includes('720')) return '720P';
  if (t.includes('480p')) return '480P';
  return 'Unknown';
}

module.exports = { tpbPlaywrightAdapter };
