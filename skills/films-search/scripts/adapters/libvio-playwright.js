/**
 * LIBVIO (libvio.run) Playwright Adapter
 * Ad-free streaming site with pan links
 * Verified accessible on 2026-05-13
 */

const { BaseAdapter } = require('./base-adapter');

/**
 * Fetch page with Playwright (direct-first, proxy fallback)
 */
async function fetchWithPlaywright(url, waitMs = 3000) {
  console.log(`[LIBVIO-PW] Visiting: ${url}`);
  const { page, browser } = await BaseAdapter.launchPage(url, { waitMs });
  page._browser = browser;
  return page;
}

/**
 * Extract search results from page
 */
async function extractSearchResults(page, baseQuery) {
  const results = [];
  
  try {
    // LIBVIO search results - filter li items that contain /detail/ links
    const items = await page.$$eval('li', items => {
      return items
        .filter(item => item.innerHTML.includes('/detail/'))
        .slice(0, 5)
        .map(item => {
          const headingLink = item.querySelector('h4 a, h3 a, h2 a, h1 a');
          const allLinks = item.querySelectorAll('a');
          const statusLink = allLinks[0];
          
          return {
            url: headingLink ? headingLink.href : '',
            title: headingLink ? headingLink.textContent.trim() : '',
            status: statusLink ? statusLink.textContent.trim() : ''
          };
        })
        .filter(item => item.url && item.title);
    });
    
    console.log(`[LIBVIO-PW] Extracted ${items.length} items`);
    
    for (const item of items) {
      if (!item.url) continue;
      
      results.push({
        title: item.title || baseQuery,
        category: 'movie_tv',
        kind: 'stream',
        linkType: 'stream',
        url: item.url,
        quality: 'HD',
        source: 'LIBVIO',
        sourceTier: 'registry',
        confidence: 0.9,
        pageUrl: item.url,
        remark: item.status,
        note: `点击进入观看页面`
      });
    }
    
  } catch (err) {
    console.error(`[LIBVIO-PW] Extraction error: ${err.message}`);
  }
  
  return results;
}

/**
 * Main adapter function
 */
async function libvioPlaywrightAdapter(query, category = 'movie_tv', options = {}) {
  console.log(`[LibvioPlaywrightAdapter] Searching for: ${query}`);
  
  // LIBVIO search URL format
  const searchUrl = `https://www.libvio.run/search/-------------.html?wd=${encodeURIComponent(query)}&submit=`;
  
  let browser = null;
  
  try {
    const page = await fetchWithPlaywright(searchUrl, 3000);
    browser = page.context().browser();
    
    const results = await extractSearchResults(page, query);
    
    await browser.close();
    
    console.log(`[LIBVIO-PW] Returning ${results.length} results`);
    return results;
    
  } catch (err) {
    if (browser) await browser.close();
    console.error(`[LIBVIO-PW] Error: ${err.message}`);
    return [];
  }
}

module.exports = { libvioPlaywrightAdapter };
