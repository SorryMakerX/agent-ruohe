"use strict";

const path = require("path");

const { BaseAdapter } = require("./adapters/base-adapter");
const { SeedhubPlaywrightAdapter } = require("./adapters/seedhub-playwright-adapter");
const { Dy555PlaywrightAdapter } = require("./adapters/555dy-playwright-adapter");
const { LibvioPlaywrightAdapter } = require("./adapters/libvio-playwright-adapter");
const { TpbPlaywrightAdapter } = require("./adapters/tpb-playwright-adapter");
const { MikananiPlaywrightAdapter } = require("./adapters/mikanani-playwright-adapter");
const { PansouDirectAdapter } = require("./adapters/pansou-direct-adapter");

// Lazy load adapters to avoid circular dependency issues
function lazyLoad(adapterPath, exportName) {
  let cached = null;
  return function () {
    if (!cached) {
      const mod = require(adapterPath);
      cached = mod[exportName];
    }
    return cached;
  };
}

const getBtbirdAdapter = lazyLoad("./adapters/btbird-adult-playwright-adapter", "BtbirdAdultPlaywrightAdapter");
const getMissavAdapter = lazyLoad("./adapters/missav-adult-playwright-adapter", "MissavAdultPlaywrightAdapter");

const ADAPTERS = {
  "seedhub-playwright": SeedhubPlaywrightAdapter,
  "555dy-playwright": Dy555PlaywrightAdapter,
  "libvio-playwright": LibvioPlaywrightAdapter,
  "tpb-playwright": TpbPlaywrightAdapter,
  "mikanani-playwright": MikananiPlaywrightAdapter,
  "pansou-direct": PansouDirectAdapter,
  get "btbird-adult-playwright"() {
    return getBtbirdAdapter();
  },
  get "missav-adult-playwright"() {
    return getMissavAdapter();
  }
};

function resolveAdapterClass(source) {
  const adapterId = source?.adapter?.id || null;
  if (adapterId === "btbird-adult-playwright") {
    return getBtbirdAdapter() || BaseAdapter;
  }
  if (adapterId === "missav-adult-playwright") {
    return getMissavAdapter() || BaseAdapter;
  }
  return ADAPTERS[adapterId] || BaseAdapter;
}

function createAdapter(source) {
  const AdapterClass = resolveAdapterClass(source);
  return new AdapterClass(source);
}

function describeAdapter(source) {
  const adapter = createAdapter(source);
  return {
    ...adapter.describe(),
    modulePath: source?.adapter?.id ? path.join("scripts", "adapters", `${source.adapter.id}.js`) : null,
  };
}

module.exports = {
  ADAPTERS,
  resolveAdapterClass,
  createAdapter,
  describeAdapter,
};
