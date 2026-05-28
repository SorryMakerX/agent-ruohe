"use strict";

const { BaseAdapter } = require("./base-adapter");
const { tpbPlaywrightAdapter } = require("./tpb-playwright");
const { translateToEnglish, hasCJK } = require("../title-translator");
const { ADAPTER_STATUSES } = require("./base-adapter");

/**
 * TpbPlaywrightAdapter
 * Wrapper for The Pirate Bay Playwright adapter
 * Includes automatic Chinese→English title translation
 */
class TpbPlaywrightAdapter extends BaseAdapter {
  constructor(source) {
    super(source);
  }

  async search({ query, options = {} }) {
    const sourceId = this.source?.id || "tpb-movie-tv";

    try {
      console.log(`[TpbPlaywrightAdapter] Starting search for: ${query}`);

      // Translate Chinese to English if needed
      const searchQuery = await translateToEnglish(query);

      let results = [];
      let hadError = false;

      try {
        results = await tpbPlaywrightAdapter(searchQuery, {
          maxResults: options.maxResults || 5,
          timeout: options.timeout || 60000
        });
      } catch (innerError) {
        console.error(`[TpbPlaywrightAdapter] Error:`, innerError.message);
        hadError = true;
      }

      console.log(`[TpbPlaywrightAdapter] Got ${results.length} results`);

      return {
        sourceId,
        status: results.length > 0
          ? ADAPTER_STATUSES.success
          : (hadError ? ADAPTER_STATUSES.failed : ADAPTER_STATUSES.success),
        toolPlan: {
          tool: "playwright",
          query: searchQuery,
          url: `https://thepiratebay.org/search.php?q=${encodeURIComponent(searchQuery)}&cat=0`,
          requiresAuth: false,
          reason: "Tier 1 Playwright-based TPB magnet search",
          metadata: {
            sourceId,
            adapterId: "tpb-playwright",
            sourceTier: 1,
            mode: "public",
            originalQuery: query !== searchQuery ? query : undefined
          }
        },
        results,
        warnings: [],
        errors: hadError ? ["Partial failure during TPB search"] : [],
        diagnostics: {
          phase: "playwright-runtime",
          resultCount: results.length,
          executedBy: "tpb-playwright-adapter"
        }
      };

    } catch (error) {
      console.error(`[TpbPlaywrightAdapter] Fatal error:`, error);

      return {
        sourceId,
        status: ADAPTER_STATUSES.failed,
        toolPlan: {
          tool: "playwright",
          query: query,
          url: `https://thepiratebay.org/search.php?q=${encodeURIComponent(query)}&cat=0`,
          requiresAuth: false,
          reason: "Tier 1 Playwright-based TPB magnet search (failed)",
          metadata: {
            sourceId,
            adapterId: "tpb-playwright",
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
          executedBy: "tpb-playwright-adapter"
        }
      };
    }
  }
}

module.exports = { TpbPlaywrightAdapter };
