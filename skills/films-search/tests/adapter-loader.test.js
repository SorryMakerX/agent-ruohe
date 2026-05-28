const test = require("node:test");
const assert = require("node:assert/strict");

const { resolveAdapterClass } = require("../scripts/adapter-loader");
const { BaseAdapter } = require("../scripts/adapters/base-adapter");
const sources = require("../registry/sources.json").sources;

test("every enabled source resolves to a concrete adapter", () => {
  const enabledSources = sources.filter((source) => source.enabled);
  assert.ok(enabledSources.length > 0);

  for (const source of enabledSources) {
    const AdapterClass = resolveAdapterClass(source);
    assert.notEqual(
      AdapterClass,
      BaseAdapter,
      `${source.id} resolved to BaseAdapter instead of a concrete adapter`
    );
  }
});

test("enabled sources only use declared capabilities", () => {
  const allowed = new Set(["stream", "pan", "download"]);

  for (const source of sources.filter((item) => item.enabled)) {
    assert.ok(Array.isArray(source.capabilities) && source.capabilities.length > 0);
    for (const capability of source.capabilities) {
      assert.ok(allowed.has(capability), `${source.id} has unsupported capability ${capability}`);
    }
  }
});
