"use strict";

const { BaseAdapter } = require("./base-adapter");
const { libvioPlaywrightAdapter } = require("./libvio-playwright");

class LibvioPlaywrightAdapter extends BaseAdapter {
  constructor(source) {
    super(source);
  }

  async search({ query, options = {} }) {
    try {
      const category = options.category || 'movie_tv';
      const results = await libvioPlaywrightAdapter(query, category, options);
      
      return {
        status: results.length > 0 ? 'success' : 'no_results',
        results: results,
        source: this.source.label,
        adapter: this.source.adapter.id
      };
    } catch (err) {
      console.error(`[LibvioPlaywrightAdapter] Error: ${err.message}`);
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
      adapterType: 'libvio-playwright',
      capabilities: ['stream', 'pan'],
      notes: 'Playwright-based adapter for LIBVIO ad-free streaming site'
    };
  }
}

module.exports = { LibvioPlaywrightAdapter };
