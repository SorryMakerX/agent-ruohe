const { BaseAdapter } = require('./base-adapter');

/**
 * Playwright-based fetch — thin wrapper around BaseAdapter.launchPage
 * Returns HTML content instead of page object. Used by SeedHub adapter.
 *
 * @param {string} url - Target URL
 * @param {object} options
 * @param {number} options.timeout - goto timeout (default 60000)
 * @param {number} options.waitAfterLoad - extra wait after load (default 10000)
 * @param {boolean} options.noProxy - force direct only
 * @param {boolean} options.tryDirectFirst - try direct then proxy (default true)
 * @param {string} options.userAgent
 * @returns {Promise<{success: boolean, content: string, title: string, url: string}>}
 */
async function playwrightFetch(url, options = {}) {
  const {
    timeout = 60000,
    waitAfterLoad = 10000,
    noProxy = false,
    tryDirectFirst = true,
    userAgent = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
  } = options;

  // Delegate to BaseAdapter.launchPage, then extract page content and close browser
  const { page, browser } = await BaseAdapter.launchPage(url, {
    timeout,
    waitMs: waitAfterLoad,
    noProxy,
    tryDirectFirst,
    userAgent,
  });

  try {
    const title = await page.title();
    if (title.includes('Just a moment') || title.includes('Checking')) {
      console.log('[Playwright] 仍在验证中，额外等待 10 秒...');
      await page.waitForTimeout(10000);
    }

    const finalTitle = await page.title();
    const content = await page.content();
    const finalUrl = page.url();

    console.log(`[Playwright] 最终标题: ${finalTitle}`);
    console.log(`[Playwright] 内容长度: ${content.length} 字节`);

    await browser.close();

    return {
      success: !finalTitle.includes('Just a moment'),
      content,
      title: finalTitle,
      url: finalUrl
    };
  } catch (error) {
    await browser.close().catch(() => {});
    throw error;
  }
}

module.exports = { playwrightFetch };
