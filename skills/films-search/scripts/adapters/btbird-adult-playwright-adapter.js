"use strict";

const { BaseAdapter } = require("./base-adapter");
const { btbirdAdultAdapter } = require("./btbird-adult-playwright");
const { ADAPTER_STATUSES } = require("./base-adapter");

/**
 * BtbirdAdultPlaywrightAdapter
 * Wrapper for BTbird Adult Playwright adapter
 * Supports three forms: download (magnet), pan (keepshare/PikPak), stream (instant.io/webtor)
 */
class BtbirdAdultPlaywrightAdapter extends BaseAdapter {
  constructor(source) {
    super(source);
  }

  async search({ query, options = {} }) {
    const sourceId = this.source?.id || "btbird-adult";
    const requiredCapability = options.requiredCapability || this.source?.capabilities?.[0];

    try {
      console.log(`[BtbirdAdultAdapter] Starting search for: ${query}`);
      console.log(`[BtbirdAdultAdapter] Required capability: ${requiredCapability || 'all'}`);

      let results = [];
      let hadError = false;

      try {
        results = await btbirdAdultAdapter(query, {
          maxResults: options.maxResults || 5,
          timeout: options.timeout || 60000,
          requiredCapability,
          category: options.category || 'adult'
        });
      } catch (innerError) {
        console.error(`[BtbirdAdultAdapter] Error:`, innerError.message);
        hadError = true;
      }

      console.log(`[BtbirdAdultAdapter] Got ${results.length} results`);

      return {
        sourceId,
        status: results.length > 0
          ? ADAPTER_STATUSES.success
          : (hadError ? ADAPTER_STATUSES.failed : ADAPTER_STATUSES.success),
        toolPlan: {
          tool: "playwright",
          query: query,
          url: `https://btbird221101.link/search?q=${encodeURIComponent(query)}`,
          requiresAuth: false,
          reason: "Tier 1 Playwright-based BTbird adult search (direct connection, no proxy)",
          metadata: {
            sourceId,
            adapterId: "btbird-adult-playwright",
            sourceTier: 1,
            mode: "public",
            noProxy: true
          }
        },
        results,
        warnings: [],
        errors: hadError ? ["Partial failure during BTbird adult search"] : [],
        diagnostics: {
          phase: "playwright-runtime",
          resultCount: results.length,
          executedBy: "btbird-adult-playwright-adapter"
        }
      };

    } catch (error) {
      console.error(`[BtbirdAdultAdapter] Fatal error:`, error);

      return {
        sourceId,
        status: ADAPTER_STATUSES.failed,
        toolPlan: {
          tool: "playwright",
          query: query,
          url: `https://btbird221101.link/search?q=${encodeURIComponent(query)}`,
          requiresAuth: false,
          reason: "Tier 1 Playwright-based BTbird adult search (failed)",
          metadata: {
            sourceId,
            adapterId: "btbird-adult-playwright",
            sourceTier: 1,
            mode: "public"
          }
        },
        results: [],
        warnings: [],
        errors: [error.message],
        diagnostics: {
          phase: "playwright-runtime",
          error: error.message,
          executedBy: "btbird-adult-playwright-adapter"
        }
      };
    }
  }
}

module.exports = { BtbirdAdultPlaywrightAdapter };
