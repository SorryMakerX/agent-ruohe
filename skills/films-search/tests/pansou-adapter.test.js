const test = require("node:test");
const assert = require("node:assert/strict");

const { resolveAdapterClass } = require("../scripts/adapter-loader");
const { buildCurlArgs, normalizeResults, normalizePanType } = require("../scripts/adapters/pansou-direct-adapter");
const sources = require("../registry/sources.json").sources;

test("PanSou loader resolves direct adapter", () => {
  const source = { adapter: { id: "pansou-direct" } };
  const AdapterClass = resolveAdapterClass(source);
  assert.equal(AdapterClass.name, "PansouDirectAdapter");
});

test("PanSou registry entry uses direct adapter", () => {
  const pansou = sources.find((source) => source.id === "pansou-movie-tv");
  assert.ok(pansou);
  assert.equal(pansou.adapter.id, "pansou-direct");
  assert.equal(pansou.resourceType, "pan");
  assert.equal(pansou.retrieval.preferredTool, "web_fetch");
  assert.equal(pansou.retrieval.noProxy, true);
  assert.equal(pansou.priority, 5);
  assert.deepEqual(pansou.capabilities, ["pan"]);
});

test("normalizePanType preserves supported aliases", () => {
  assert.equal(normalizePanType("ali"), "aliyun");
  assert.equal(normalizePanType("quark"), "quark");
  assert.equal(normalizePanType("115"), "115");
});

test("buildCurlArgs uses curl-first GET defaults", () => {
  const args = buildCurlArgs("https://so.252035.xyz/api/search?kw=test&res=merge&src=tg", 15000);
  assert.ok(args.includes("-sS"));
  assert.ok(args.includes("--connect-timeout"));
  assert.ok(args.includes("--max-time"));
  assert.equal(args.at(-1), "https://so.252035.xyz/api/search?kw=test&res=merge&src=tg");
  assert.ok(!args.includes("-X"));
});

test("normalizeResults maps merged_by_type into pan result items", () => {
  const data = {
    code: 0,
    data: {
      total: 2,
      merged_by_type: {
        quark: [{ url: "https://pan.quark.cn/s/abc", password: "", note: "Test Title", source: "tg:test" }],
        baidu: [{ url: "https://pan.baidu.com/s/def", password: "1234", note: "Baidu Title", source: "plugin:test" }]
      }
    }
  };

  const results = normalizeResults(data, "query");
  assert.equal(results.length, 2);
  assert.deepEqual(results.map((item) => item.panType).sort(), ["baidu", "quark"]);
  assert.equal(results[0].kind, "pan");
  assert.ok(results.every((item) => typeof item.pan === "string"));
  assert.ok(results.every((item) => Object.hasOwn(item, "extractCode")));
});
