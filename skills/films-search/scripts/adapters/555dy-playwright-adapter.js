"use strict";

const { BaseAdapter } = require("./base-adapter");
const { dy555PlaywrightAdapter } = require("./555dy-playwright");

class Dy555PlaywrightAdapter extends BaseAdapter {
  constructor(source) {
    super(source);
  }

  async search({ query, options = {} }) {
    try {
      const category = options.category || 'movie_tv';
      const results = await dy555PlaywrightAdapter(query, category, options);
      
      return {
        status: results.length > 0 ? 'success' : 'no_results',
        results: results,
        source: this.source.label,
        adapter: this.source.adapter.id
      };
    } catch (err) {
      console.error(`[Dy555PlaywrightAdapter] Error: ${err.message}`);
      return {
        status: 'error',
        error: err.message,
        results: []
      };
    }
  }

  describe() {
    return {
      ...super.describe(),
      adapterType: '555dy-playwright',
      capabilities: ['stream', 'online-watch'],
      notes: 'Playwright-based adapter for 555电影 with verified accessibility'
    };
  }
}

module.exports = { Dy555PlaywrightAdapter };
