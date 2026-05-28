"use strict";

const { BaseAdapter } = require("./base-adapter");
const { seedhubPlaywrightAdapter } = require("./seedhub-playwright");
const { ADAPTER_STATUSES } = require("./base-adapter");

/**
 * SeedhubPlaywrightAdapter
 * Wrapper for the seedhub-playwright functional adapter
 */
class SeedhubPlaywrightAdapter extends BaseAdapter {
  constructor(source) {
    super(source);
  }

  async search({ query, options = {} }) {
    const sourceId = this.source?.id || "seedhub-playwright";
    
    try {
      console.log(`[SeedhubPlaywrightAdapter] Starting search for: ${query}`);
      
      let results = [];
      let hadError = false;
      
      try {
        // Call the functional adapter
        results = await seedhubPlaywrightAdapter(query, {
          maxResults: options.maxResults || 5,
          timeout: options.timeout || 60000,
          targetPan: options.targetPan || null
        });
      } catch (innerError) {
        console.error(`[SeedhubPlaywrightAdapter] Partial failure:`, innerError.message);
        hadError = true;
        // Continue with whatever results we got
      }
      
      console.log(`[SeedhubPlaywrightAdapter] Got ${results.length} results`);
      
      return {
        sourceId,
        status: results.length > 0 ? ADAPTER_STATUSES.success : (hadError ? ADAPTER_STATUSES.failed : ADAPTER_STATUSES.success),
        toolPlan: {
          tool: "playwright",
          query,
          url: `https://www.seedhub.pro/s/${encodeURIComponent(query)}`,
          requiresAuth: false,
          reason: "Tier 1 Playwright-based Cloudflare bypass",
          metadata: {
            sourceId,
            adapterId: "seedhub-playwright",
            sourceTier: 1,
            mode: "public"
          }
        },
        results,
        warnings: [],
        errors: [],
        diagnostics: {
          phase: "playwright-runtime",
          resultCount: results.length,
          executedBy: "seedhub-playwright-adapter"
        }
      };
      
    } catch (error) {
      console.error(`[SeedhubPlaywrightAdapter] Error:`, error);
      
      return {
        sourceId,
        status: ADAPTER_STATUSES.failed,
        toolPlan: {
          tool: "playwright",
          query,
          url: `https://www.seedhub.pro/s/${encodeURIComponent(query)}`,
          requiresAuth: false,
          reason: "Tier 1 Playwright-based Cloudflare bypass",
          metadata: {
            sourceId,
            adapterId: "seedhub-playwright",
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
          executedBy: "seedhub-playwright-adapter"
        }
      };
    }
  }
}

module.exports = { SeedhubPlaywrightAdapter };
