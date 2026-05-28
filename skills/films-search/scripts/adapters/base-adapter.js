"use strict";

const { chromium } = require('playwright');

// Inline protocol constants (removed dependency on deleted protocol.js)
const ADAPTER_STATUSES = {
  success: "success",
  partial: "partial",
  failed: "failed",
  notImplemented: "not_implemented",
  timeout: "timeout",
  rateLimited: "rate_limited",
  blocked: "blocked",
};

function createAdapterResponse({ sourceId, status = ADAPTER_STATUSES.success, results = [], toolPlan = null, diagnostics = null, error = null }) {
  return { sourceId, status, results, toolPlan, diagnostics, error };
}

function createToolPlan({ tool, query, url, requiresAuth = false, reason = null, metadata = {} }) {
  return { tool, query, url, requiresAuth, reason, metadata };
}

class BaseAdapter {
  constructor(source) {
    this.source = source;
  }

  describe() {
    return {
      id: this.source?.id || "unknown-source",
      label: this.source?.label || "Unknown Source",
      tier: this.source?.tier ?? 1,
      mode: this.source?.mode || "public",
      preferredTool: this.source?.retrieval?.preferredTool || "web_fetch",
      adapterKind: this.source?.adapter?.kind || "fixed-source",
      adapterId: this.source?.adapter?.id || null,
    };
  }

  buildSearchRequest(query, options = {}) {
    const template = this.source?.retrieval?.searchUrlTemplate || null;
    const resolvedUrl = template ? template.replace("{query}", encodeURIComponent(query)) : null;
    return {
      sourceId: this.source?.id || "unknown-source",
      preferredTool: this.source?.retrieval?.preferredTool || "web_fetch",
      query,
      url: resolvedUrl,
      options,
    };
  }

  buildToolPlan(query, options = {}, overrides = {}) {
    const request = this.buildSearchRequest(query, options);
    const health = this.source?.health || {};
    return createToolPlan({
      tool: overrides.tool || request.preferredTool,
      query: request.query,
      url: request.url,
      requiresAuth: overrides.requiresAuth ?? Boolean(this.source?.auth?.required),
      reason: overrides.reason || null,
      metadata: {
        sourceId: this.source?.id || "unknown-source",
        adapterId: this.source?.adapter?.id || null,
        sourceTier: this.source?.tier ?? 1,
        mode: this.source?.mode || "public",
        retries: health.maxRetries ?? 3,
        baseDelay: 2000,
        ...overrides.metadata,
      },
    });
  }

  createResponse(payload = {}) {
    return createAdapterResponse({
      sourceId: this.source?.id || "unknown-source",
      ...payload,
    });
  }

  async search(_context) {
    return this.createResponse({
      status: ADAPTER_STATUSES.notImplemented,
      toolPlan: null,
      results: [],
    });
  }

  async health() {
    return this.createResponse({
      status: ADAPTER_STATUSES.notImplemented,
      diagnostics: {
        checkType: this.source?.health?.checkType || "fetch",
        checkUrl: this.source?.health?.checkUrl || null,
      },
    });
  }

  /**
   * Shared browser launch with direct-first-then-proxy fallback.
   * Returns { page, browser } — caller must close browser after use.
   *
   * @param {string} url - Target URL
   * @param {Object} options
   * @param {boolean} options.tryDirectFirst - try direct first then proxy (default true)
   * @param {boolean} options.noProxy - force direct only
   * @param {number} options.timeout - goto timeout ms (default 30000)
   * @param {number} options.waitMs - extra wait after load (default 3000)
   * @param {string|Function} options.initScript - anti-detection script to inject before navigation
   * @param {string} options.proxyUrl - proxy URL (default http://127.0.0.1:7890)
   * @param {string} options.userAgent - UA string
   * @returns {Promise<{page: Page, browser: Browser}>}
   */
  static async launchPage(url, options = {}) {
    const {
      tryDirectFirst = true,
      noProxy = false,
      timeout = 10000,
      waitMs = 3000,
      initScript = null,
      proxyUrl = process.env.HTTPS_PROXY || process.env.https_proxy || 'http://127.0.0.1:7890',
      userAgent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    } = options;

    const attempts = [];
    if (noProxy) {
      attempts.push({ useProxy: false, label: 'direct' });
    } else if (tryDirectFirst) {
      attempts.push({ useProxy: false, label: 'direct' });
      attempts.push({ useProxy: true, label: 'proxy' });
    } else {
      attempts.push({ useProxy: true, label: 'proxy' });
    }

    let lastError = null;

    for (const attempt of attempts) {
      const launchArgs = [
        '--no-sandbox',
        '--disable-setuid-sandbox',
        '--disable-blink-features=AutomationControlled',
        '--disable-dev-shm-usage',
        '--disable-web-security',
        '--disable-features=IsolateOrigins,site-per-process',
      ];
      if (attempt.useProxy) {
        launchArgs.push(`--proxy-server=${proxyUrl}`);
      }

      let browser;
      try {
        // Clear proxy env vars for direct attempt
        if (!attempt.useProxy) {
          delete process.env.http_proxy;
          delete process.env.https_proxy;
          delete process.env.HTTP_PROXY;
          delete process.env.HTTPS_PROXY;
        }

        console.log(`[BaseAdapter] launchPage (${attempt.label}) → ${url}`);
        browser = await chromium.launch({
          headless: true,
          args: launchArgs,
        });

        const context = await browser.newContext({ userAgent });

        if (initScript) {
          await context.addInitScript(initScript);
        }

        const page = await context.newPage();
        await page.goto(url, { waitUntil: 'domcontentloaded', timeout });

        if (waitMs > 0) {
          await page.waitForTimeout(waitMs);
        }

        return { page, browser };

      } catch (error) {
        if (browser) {
          await browser.close().catch(() => {});
        }
        lastError = error;
        console.error(`[BaseAdapter] ${attempt.label} failed: ${error.message}`);
        if (attempt === attempts[attempts.length - 1]) {
          throw error;
        }
      }
    }

    throw lastError || new Error('All network strategies exhausted');
  }
}

module.exports = {
  BaseAdapter,
  ADAPTER_STATUSES,
  createAdapterResponse,
  createToolPlan,
};
