"use strict";

const { BaseAdapter } = require("./base-adapter");
const { missavAdultAdapter } = require("./missav-adult-playwright");
const { ADAPTER_STATUSES } = require("./base-adapter");

/**
 * MissavAdultPlaywrightAdapter
 * Wrapper for MissAV Adult Playwright adapter
 * 
 * 方案 A: 构造直达链接
 * - 不爬取 MissAV 播放视频页（Cloudflare 拦截视频页）
 * - 直接构造播放链接，用户点击后在真实浏览器中通过 CF 验证并观看
 */
class MissavAdultPlaywrightAdapter extends BaseAdapter {
  constructor(source) {
    super(source);
  }

  async search({ query, options = {} }) {
    const sourceId = this.source?.id || "missav-adult";
    const requiredCapability = options.requiredCapability || this.source?.capabilities?.[0];

    try {
      console.log(`[MissAVAdapter] Starting search for: ${query}`);
      console.log(`[MissAVAdapter] Required capability: ${requiredCapability || 'all'}`);

      let results = [];
      let hadError = false;

      try {
        results = await missavAdultAdapter(query, {
          maxResults: options.maxResults || 5,
          timeout: options.timeout || 60000,
          requiredCapability,
          category: options.category || 'adult'
        });
      } catch (innerError) {
        console.error(`[MissAVAdapter] Error:`, innerError.message);
        hadError = true;
      }

      console.log(`[MissAVAdapter] Got ${results.length} results`);

      return {
        sourceId,
        status: results.length > 0
          ? ADAPTER_STATUSES.success
          : (hadError ? ADAPTER_STATUSES.failed : ADAPTER_STATUSES.success),
        toolPlan: {
          tool: "playwright",
          query: query,
          url: `https://missav.com/ja/search?q=${encodeURIComponent(query)}`,
          requiresAuth: false,
          reason: "Tier 1 MissAV direct-link adapter: constructs playable URLs for users to open in their browser",
          metadata: {
            sourceId,
            adapterId: "missav-adult-playwright",
            sourceTier: 1,
            mode: "public",
            noProxy: false,
            approach: "direct-link"
          }
        },
        results,
        warnings: [],
        errors: hadError ? ["Partial failure during MissAV link construction"] : [],
        diagnostics: {
          phase: "direct-link-construction",
          resultCount: results.length,
          executedBy: "missav-adult-playwright-adapter"
        }
      };

    } catch (error) {
      console.error(`[MissAVAdapter] Fatal error:`, error);

      return {
        sourceId,
        status: ADAPTER_STATUSES.failed,
        toolPlan: {
          tool: "playwright",
          query: query,
          url: `https://missav.com/ja/search?q=${encodeURIComponent(query)}`,
          requiresAuth: false,
          reason: "Tier 1 MissAV direct-link adapter (failed)",
          metadata: {
            sourceId,
            adapterId: "missav-adult-playwright",
            sourceTier: 1,
            mode: "public"
          }
        },
        results: [],
        warnings: [],
        errors: [error.message],
        diagnostics: {
          phase: "direct-link-construction",
          error: error.message,
          executedBy: "missav-adult-playwright-adapter"
        }
      };
    }
  }
}

module.exports = { MissavAdultPlaywrightAdapter };
