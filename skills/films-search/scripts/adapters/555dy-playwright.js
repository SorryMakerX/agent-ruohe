/**
 * 555电影 (555dy1.com) Playwright Adapter
 * Verified accessible on 2026-05-08
 */

const { BaseAdapter } = require('./base-adapter');

/**
 * Fetch page with Playwright (direct-first, proxy fallback)
 */
async function fetchWithPlaywright(url, waitMs = 3000) {
  console.log(`[555dy-PW] Visiting: ${url}`);
  const { page, browser } = await BaseAdapter.launchPage(url, { waitMs });
  // Save browser ref so caller can close it — page.context().browser() also works
  page._browser = browser;
  return page;
}

/**
 * Extract search results from page
 */
async function extractSearchResults(page, baseQuery) {
  const results = [];
  
  try {
    const items = await page.$$eval('.module-item', items => {
      return items.slice(0, 5).map(item => {
        const link = item.querySelector('a.module-card-item-poster');
        const noteElem = item.querySelector('.module-item-note');
        const imgElem = item.querySelector('img');
        
        return {
          url: link ? link.href : '',
          title: imgElem ? imgElem.getAttribute('alt') : '',
          remark: noteElem ? noteElem.textContent.trim() : ''
        };
      });
    });
    
    console.log(`[555dy-PW] Extracted ${items.length} items`);
    
    for (const item of items) {
      if (!item.url) continue;
      
      // Clean title (remove <em> tags)
      const cleanTitle = item.title.replace(/<\/?em>/g, '');
      
      results.push({
        title: cleanTitle || baseQuery,
        category: 'movie_tv',
        kind: 'stream',
        linkType: 'stream',
        url: item.url,
        quality: 'HD',
        source: '555电影',
        sourceTier: 'registry',
        confidence: 0.9,
        pageUrl: item.url,
        remark: item.remark,
        note: `点击进入观看页面，选择播放线路`
      });
    }
    
  } catch (err) {
    console.error(`[555dy-PW] Extraction error: ${err.message}`);
  }
  
  return results;
}

/**
 * Main adapter function
 */
async function dy555PlaywrightAdapter(query, category = 'movie_tv', options = {}) {
  console.log(`[555dyPlaywrightAdapter] Searching for: ${query}`);
  
  // MacCMS标准搜索URL格式
  const searchUrl = `https://www.555dy1.com/vodsearch/${encodeURIComponent(query)}----------1---.html`;
  
  let browser = null;
  
  try {
    const page = await fetchWithPlaywright(searchUrl, 3000);
    browser = page.context().browser();
    
    const results = await extractSearchResults(page, query);
    
    await browser.close();
    
    console.log(`[555dy-PW] Returning ${results.length} results`);
    return results;
    
  } catch (err) {
    if (browser) await browser.close();
    console.error(`[555dy-PW] Error: ${err.message}`);
    return [];
  }
}

module.exports = { dy555PlaywrightAdapter };
