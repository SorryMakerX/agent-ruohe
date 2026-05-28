/**
 * BTbird Adult Playwright Adapter
 * 
 * Supports three forms:
 * 1. 🧲 Magnet links (download)
 * 2. 📦 Keepshare/PikPak pan links (pan storage)
 * 3. ▶️ Auto-generated instant.io/webtor stream links (stream)
 * 
 * Try direct-first (avoids Cloudflare flagging), fall back to proxy if needed.
 * BTbird is Nuxt.js SPA requiring browser execution for real results.
 */

const { BaseAdapter } = require('./base-adapter');

// Anti-detection script injection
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

async function btbirdAdultAdapter(query, options = {}) {
  const { maxResults = 5, timeout = 60000, requiredCapability, category = 'adult' } = options;

  console.log(`[BTbird] 搜索: ${query} (类别: ${category})`);

  let browser;
  try {
    const searchUrl = `https://btbird221101.link/search?words=${encodeURIComponent(query)}`;

    const { page, browser: br } = await BaseAdapter.launchPage(searchUrl, {
      waitMs: 0,
      timeout: 30000,
      initScript: ANTI_DETECT_SCRIPT,
      userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
    });
    browser = br;

    // Wait for Nuxt.js to render
    await page.waitForTimeout(15000);
    
    const title = await page.title();
    console.log(`[BTbird-Adult] 页面标题: ${title}`);

    // If still loading, wait more
    if (title.includes('Just a moment') || title.includes('Checking')) {
      console.log('[BTbird-Adult] CF验证中，额外等待10s...');
      await page.waitForTimeout(10000);
    }

    // Wait for results to appear (Nuxt.js dynamic rendering)
    try {
      await page.waitForSelector('.search-result-item, .result-item, [class*="result"]', {
        timeout: 15000,
        state: 'visible'
      });
      console.log('[BTbird-Adult] 结果元素已加载');
    } catch (e) {
      console.log('[BTbird-Adult] 等待结果元素超时，继续提取页面内容...');
    }

    // Extract all links from the page
    const pageData = await page.evaluate(() => {
      const data = {
        magnets: [],
        keepshareLinks: [],
        titles: []
      };

      // Find all links with href
      document.querySelectorAll('a[href]').forEach(a => {
        const href = a.href || '';
        const text = a.textContent?.trim() || '';
        
        // Keepshare/PikPak links
        if (href.includes('keepshare.org') || href.includes('mypikpak.com')) {
          data.keepshareLinks.push({ url: href, text });
        }
        
        // Magnet links
        if (href.startsWith('magnet:')) {
          data.magnets.push(href);
        }
      });

      // Also search in page text for magnet links (fallback)
      if (data.magnets.length === 0) {
        const bodyText = document.body.innerText || '';
        const magnetMatches = bodyText.match(/magnet:\?xt=urn:btih:[a-fA-F0-9]+/g) || [];
        data.magnets = [...new Set(magnetMatches)];
      }

      // Find result titles
      document.querySelectorAll('.search-result-item .result-title a, .result-title a, [class*="title"] a').forEach(el => {
        const title = el.textContent?.trim();
        if (title && title.length > 0) {
          data.titles.push(title);
        }
      });

      return data;
    });

    console.log(`[BTbird-Adult] 找到 ${pageData.magnets.length} 个磁力链接, ${pageData.keepshareLinks.length} 个网盘链接`);
    if (pageData.titles.length > 0) {
      console.log(`[BTbird-Adult] 页面标题: ${pageData.titles.slice(0, 3).join(', ')}`);
    }

    // Try to click first result only if results exist
    if (pageData.magnets.length > 0 || (pageData.pikpakLinks && pageData.pikpakLinks.length > 0)) {
      try {
        // Find and click the first title link
        const clicked = await page.evaluate(() => {
          const firstLink = document.querySelector('.search-result-item a[href*="detail"], .result-title a, .search-result a');
          if (firstLink) {
            firstLink.click();
            return true;
          }
          return false;
        });
        
        if (clicked) {
          console.log('[BTbird-Adult] 已点击第一个结果');
          await page.waitForTimeout(8000);
        } else {
          console.log('[BTbird-Adult] 未找到可点击的结果链接');
        }
        
        // Extract detail page data
        const detailData = await page.evaluate(() => {
          const magnets = [];
          const pikpakLinks = [];
          
          document.querySelectorAll('a').forEach(a => {
            const href = a.href || '';
            const text = a.textContent?.trim() || '';
            if (href.startsWith('magnet:')) {
              magnets.push(href);
            }
            // PikPak Quick Play links
            if (href.includes('mypikpak.com') || href.includes('keepshare.org')) {
              pikpakLinks.push({ url: href, text: text || 'PikPak Quick Play' });
            }
          });
          
          return { magnets, pikpakLinks };
        });
        
        pageData.magnets.push(...detailData.magnets);
        pageData.pikpakLinks = pageData.pikpakLinks || [];
        pageData.pikpakLinks.push(...detailData.pikpakLinks);
        
        console.log(`[BTbird-Adult] 详情页找到 ${detailData.magnets.length} 个磁力, ${detailData.pikpakLinks.length} 个PikPak链接`);
      } catch (clickErr) {
        console.log(`[BTbird-Adult] 详情页处理失败: ${clickErr.message}`);
      }
    } else {
      console.log('[BTbird-Adult] 首页无结果');
    }

    await browser.close();

    // Deduplicate
    const uniqueMagnets = [...new Set(pageData.magnets)];
    const uniquePikpak = [...new Map((pageData.pikpakLinks || []).map(k => [k.url, k])).values()];

    // Build results based on required capability
    const results = [];

    // 1. Magnet links (download)
    if (!requiredCapability || requiredCapability === 'download') {
      for (const magnet of uniqueMagnets.slice(0, maxResults)) {
        const hashMatch = magnet.match(/btih:([a-fA-F0-9]{40})/i);
        results.push({
          title: `${query} - 磁力资源`,
          category: 'adult',
          kind: 'download',
          linkType: 'magnet',
          url: magnet,
          infoHash: hashMatch ? hashMatch[1] : null,
          quality: 'Unknown',
          size: '',
          source: 'BTbird成人',
          sourceTier: 'registry',
          confidence: 0.8,
          pan: 'magnet'
        });
      }
    }

    // 2. PikPak pan links (direct from BTbird detail page)
    if (!requiredCapability || requiredCapability === 'pan') {
      for (const pikpak of uniquePikpak.slice(0, maxResults)) {
        results.push({
          title: `${query} - PikPak网盘`,
          category: 'adult',
          kind: 'pan',
          linkType: 'pan',
          url: pikpak.url,
          quality: 'Unknown',
          source: 'BTbird成人',
          sourceTier: 'registry',
          confidence: 0.75,
          pan: 'pikpak',
          note: 'PikPak网盘，支持云端存储和在线播放'
        });
      }
    }

    // 3. Stream links - use PikPak direct play
    if (!requiredCapability || requiredCapability === 'stream') {
      for (const pikpak of uniquePikpak.slice(0, maxResults)) {
        results.push({
          title: `${query} - PikPak在线播放`,
          category: 'adult',
          kind: 'stream',
          linkType: 'stream',
          url: pikpak.url,
          quality: 'Unknown',
          source: 'BTbird成人',
          sourceTier: 'registry',
          confidence: 0.75,
          note: 'PikPak网盘支持在线播放，需登录账号'
        });
      }
    }

    console.log(`[BTbird-Adult] 返回 ${results.length} 条结果`);
    return results;

  } catch (error) {
    if (browser) await browser.close().catch(() => {});
    console.error('[BTbird-Adult] 错误:', error.message);
    throw error;
  }
}

module.exports = { btbirdAdultAdapter };
