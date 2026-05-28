"use strict";

/**
 * Mikanani (蜜柑计划) Playwright scraper
 * Extracts anime magnet/torrent links from mikanani.me
 * 
 * Row structure (6 cells per row):
 *   td[0] = checkbox
 *   td[1] = title (with fansub group prefix)  
 *   td[2] = file size
 *   td[3] = publish date
 *   td[4-5] = actions (magnet copy button, etc.)
 * 
 * Magnet links are stored in:
 *   - a.magnet-link[data-clipboard-text] 
 *   - input.js-episode-select[data-magnet]
 */

const { BaseAdapter } = require("./base-adapter");

const SEARCH_URL = "https://mikanani.me/Home/Search?searchStr=";

/**
 * Search Mikanani for anime resources
 * @param {string} query - Search query (Chinese supported natively)
 * @param {object} options - { maxResults, timeout }
 * @returns {Promise<Array>} Normalized results
 */
async function mikananiPlaywrightAdapter(query, options = {}) {
  const maxResults = options.maxResults || 5;
  const gotoTimeout = options.timeout || 20000;
  
  console.log(`[蜜柑] 搜索: ${query}`);
  const searchUrl = SEARCH_URL + encodeURIComponent(query);
  console.log(`[蜜柑] 访问: ${searchUrl}`);

  let browser;
  try {
    const { page, browser: br } = await BaseAdapter.launchPage(searchUrl, {
      waitMs: 0,
      timeout: gotoTimeout,
      tryDirectFirst: false,
      userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    });
    browser = br;

    const title = await page.title();
    console.log(`[蜜柑] 页面标题: ${title}`);

    // Extract results from table rows
    const results = await page.$$eval("tbody tr", (rows, limit) => {
      return rows.slice(0, limit).map(r => {
        const cells = [...r.querySelectorAll("td")];

        // Magnet link: from data-clipboard-text attribute
        const magnetEl = r.querySelector("a.magnet-link, a[data-clipboard-text]");
        const inputEl = r.querySelector("input.js-episode-select");
        const magnetRaw = magnetEl?.getAttribute("data-clipboard-text") || 
                          inputEl?.getAttribute("data-magnet") || 
                          "";
        
        // Torrent link
        const torrentEl = r.querySelector("a[href*=\".torrent\"]");

        // Title from cell[1], strip button/meta text
        const titleText = (cells[1]?.textContent || "").trim()
          .replace(/\s*\[复制磁连\]\s*/g, "")
          .replace(/\s\s+/g, " ");

        // Size from cell[2]
        const sizeText = (cells[2]?.textContent || "").trim();

        // Date from cell[3]
        const dateText = (cells[3]?.textContent || "").trim();

        // Extract info hash from magnet
        const infoHashMatch = magnetRaw.match(/btih:([a-fA-F0-9]+)/i);
        const infoHash = infoHashMatch ? infoHashMatch[1].toUpperCase() : null;

        return {
          title: titleText,
          magnet: magnetRaw,
          infoHash: infoHash,
          torrent: torrentEl?.href || "",
          size: sizeText,
          date: dateText
        };
      }).filter(r => r.title && (r.magnet || r.torrent));
    }, maxResults * 3);

    console.log(`[蜜柑] 提取到 ${results.length} 条结果`);

    // Normalize results
    return results
      .filter(r => r.magnet && r.infoHash && !r.infoHash.match(/^0+$/))
      .slice(0, maxResults)
      .map(r => {
        // Parse quality from title
        let quality = "Unknown";
        if (r.title.includes("1080") || r.title.includes("1080p") || r.title.includes("1080P")) {
          quality = "1080P";
        } else if (r.title.includes("2160") || r.title.includes("4K") || r.title.includes("4k")) {
          quality = "4K";
        } else if (r.title.includes("720") || r.title.includes("720p") || r.title.includes("720P")) {
          quality = "720P";
        } else if (r.title.includes("480") || r.title.includes("480p")) {
          quality = "480P";
        }

        return {
          title: r.title,
          category: "anime",
          kind: "download",
          linkType: "magnet",
          url: r.magnet,
          infoHash: r.infoHash,
          quality: quality,
          size: r.size,
          date: r.date,
          source: "蜜柑计划",
          sourceTier: "registry",
          confidence: 0.9,
          detailUrl: r.torrent || null
        };
      });

  } finally {
    if (browser) await browser.close().catch(() => {});
  }
}

module.exports = { mikananiPlaywrightAdapter };
