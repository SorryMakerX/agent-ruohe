"use strict";

const { BaseAdapter } = require("./base-adapter");
const { mikananiPlaywrightAdapter } = require("./mikanani-playwright");
const { ADAPTER_STATUSES } = require("./base-adapter");

/**
 * MikananiPlaywrightAdapter
 * Wrapper for 蜜柑计划 (Mikanani) anime magnet search
 */
class MikananiPlaywrightAdapter extends BaseAdapter {
  constructor(source) {
    super(source);
  }

  async search({ query, options = {} }) {
    const sourceId = this.source?.id || "mikanani-anime";

    try {
      console.log(`[蜜柑适配器] 搜索: ${query}`);

      let results = [];
      let hadError = false;

      try {
        results = await mikananiPlaywrightAdapter(query, {
          maxResults: options.maxResults || 5,
          timeout: options.timeout || 60000
        });
      } catch (innerError) {
        console.error(`[蜜柑适配器] 错误:`, innerError.message);
        hadError = true;
      }

      console.log(`[蜜柑适配器] 找到 ${results.length} 条结果`);

      return {
        sourceId,
        status: results.length > 0
          ? ADAPTER_STATUSES.success
          : (hadError ? ADAPTER_STATUSES.failed : ADAPTER_STATUSES.success),
        toolPlan: {
          tool: "playwright",
          query,
          url: `https://mikanani.me/Home/Search?searchStr=${encodeURIComponent(query)}`,
          requiresAuth: false,
          reason: "Tier 1 Playwright-based 蜜柑计划 anime magnet search",
          metadata: {
            sourceId,
            adapterId: "mikanani-playwright",
            sourceTier: 1,
            mode: "public",
            requiresProxy: true
          }
        },
        results,
        warnings: [],
        errors: hadError ? ["蜜柑计划搜索部分失败"] : [],
        diagnostics: {
          phase: "playwright-runtime",
          resultCount: results.length,
          executedBy: "mikanani-playwright-adapter"
        }
      };

    } catch (error) {
      console.error(`[蜜柑适配器] 致命错误:`, error);

      return {
        sourceId,
        status: ADAPTER_STATUSES.failed,
        toolPlan: {
          tool: "playwright",
          query,
          url: `https://mikanani.me/Home/Search?searchStr=${encodeURIComponent(query)}`,
          requiresAuth: false,
          reason: "Tier 1 Playwright-based 蜜柑计划 anime magnet search (failed)",
          metadata: {
            sourceId,
            adapterId: "mikanani-playwright",
            sourceTier: 1,
            mode: "public",
            requiresProxy: true
          }
        },
        results: [],
        warnings: [],
        errors: [error.message],
        diagnostics: {
          phase: "playwright-runtime",
          error: error.message,
          executedBy: "mikanani-playwright-adapter"
        }
      };
    }
  }
}

module.exports = { MikananiPlaywrightAdapter };
