"use strict";

const { execFile } = require("child_process");
const { BaseAdapter, ADAPTER_STATUSES } = require("./base-adapter");

function normalizePanType(type) {
  const map = {
    quark: "quark",
    baidu: "baidu",
    aliyun: "aliyun",
    ali: "aliyun",
    uc: "uc",
    xunlei: "xunlei",
    tianyi: "tianyi",
    mobile: "mobile",
    "115": "115",
    "123": "123",
    pikpak: "pikpak",
    guangya: "guangya",
    magnet: "magnet",
    ed2k: "ed2k"
  };
  return map[type] || type;
}

function buildResultItem(item, panType, query) {
  const normalizedPanType = normalizePanType(panType);
  const password = item.password || "";
  return {
    title: item.note || query,
    category: "movie_tv",
    kind: "pan",
    linkType: "pan",
    url: item.url,
    panType: normalizedPanType,
    pan: normalizedPanType,
    password,
    extractCode: password,
    quality: "unknown",
    source: `PanSou:${item.source || "unknown"}`,
    sourceTier: "registry",
    confidence: 0.85,
    pageUrl: item.url,
    remark: item.source || "",
    note: item.note || "",
    datetime: item.datetime || null,
    images: Array.isArray(item.images) ? item.images : []
  };
}

function normalizeResults(data, query) {
  const merged = data?.data?.merged_by_type || {};
  const results = [];
  for (const [panType, items] of Object.entries(merged)) {
    if (!Array.isArray(items)) continue;
    for (const item of items) {
      if (!item || !item.url) continue;
      results.push(buildResultItem(item, panType, query));
    }
  }
  return results;
}

function buildCurlArgs(url, timeoutMs, body = null) {
  const maxTimeSeconds = Math.max(1, Math.ceil(timeoutMs / 1000));
  const connectTimeoutSeconds = Math.min(10, maxTimeSeconds);
  const args = [
    "-sS",
    "--connect-timeout",
    String(connectTimeoutSeconds),
    "--max-time",
    String(maxTimeSeconds),
    "-H",
    "Accept: application/json, text/plain, */*",
    "-H",
    "User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
  ];

  if (body) {
    args.push("-X", "POST", "-H", "Content-Type: application/json", "-d", JSON.stringify(body));
  }

  args.push(url);
  return args;
}

function requestJsonWithCurl(url, { timeout = 30000, body = null } = {}) {
  return new Promise((resolve, reject) => {
    const args = buildCurlArgs(url, timeout, body);
    execFile("curl", args, { timeout }, (error, stdout, stderr) => {
      if (error) {
        const detail = stderr || error.message;
        reject(new Error(`curl failed: ${detail}`));
        return;
      }

      try {
        resolve(JSON.parse(stdout));
      } catch (parseError) {
        reject(new Error(`JSON parse error: ${parseError.message}. Body: ${stdout.slice(0, 200)}`));
      }
    });
  });
}

function buildSearchUrl(query, sourceType, filter) {
  const params = new URLSearchParams();
  params.set("kw", query);
  params.set("res", "merge");
  params.set("src", sourceType);
  if (filter) {
    params.set("filter", JSON.stringify(filter));
  }
  return `https://so.252035.xyz/api/search?${params.toString()}`;
}

async function runQuery(query, sourceType, filter, timeout) {
  const url = buildSearchUrl(query, sourceType, filter);
  const getData = await requestJsonWithCurl(url, { timeout });
  return { data: getData, method: "GET", sourceType, url };
}

async function runQueryWithRetries(query, sourceType, filter, timeout, maxRetries) {
  let lastError = null;

  for (let attempt = 1; attempt <= maxRetries; attempt += 1) {
    try {
      const result = await runQuery(query, sourceType, filter, timeout);
      return {
        ...result,
        attempt,
        attemptsUsed: attempt,
        exhausted: false
      };
    } catch (error) {
      lastError = error;
      if (attempt === maxRetries) break;
    }
  }

  return {
    data: null,
    method: "GET",
    sourceType,
    url: buildSearchUrl(query, sourceType, filter),
    attempt: maxRetries,
    attemptsUsed: maxRetries,
    exhausted: true,
    error: lastError ? lastError.message : "Unknown retry failure"
  };
}

class PansouDirectAdapter extends BaseAdapter {
  async search({ query, options = {} }) {
    const sourceId = this.source?.id || "pansou-movie-tv";
    const targetPan = options.targetPan ? normalizePanType(options.targetPan) : null;
    const filter = options.filter || null;
    const timeout = options.timeout || 20000;
    const maxRetries = options.maxRetries || 3;
    const attempts = ["tg", "all"];
    const diagnostics = [];

    try {
      let chosen = null;
      for (const sourceType of attempts) {
        const result = await runQueryWithRetries(query, sourceType, filter, timeout, maxRetries);
        const total = result.data?.data?.total || 0;
        diagnostics.push({
          sourceType,
          method: result.method,
          total,
          attemptsUsed: result.attemptsUsed,
          exhausted: result.exhausted,
          ...(result.error ? { error: result.error } : {})
        });
        if (result.data?.code === 0 && total > 0) {
          chosen = result;
          break;
        }
      }

      if (!chosen) {
        throw new Error(`PanSou returned no usable results after ${attempts.length} source scopes x ${maxRetries} retries`);
      }

      if (chosen.data?.code !== 0) {
        throw new Error(`API error: ${chosen.data?.message || "unknown"}`);
      }

      let results = normalizeResults(chosen.data, query);
      if (targetPan) {
        results = results.filter((item) => item.panType === targetPan);
      }

      return {
        sourceId,
        status: results.length > 0 ? ADAPTER_STATUSES.success : ADAPTER_STATUSES.partial,
        toolPlan: this.buildToolPlan(query, options, {
          tool: "web_fetch",
          requiresAuth: false,
          reason: "curl-first PanSou API using kw-based search. First query omits cloud_types; target pan filtering is applied client-side.",
          metadata: {
            adapterId: "pansou-direct",
            sourceTypeTried: diagnostics.map((item) => item.sourceType).join(","),
            transport: "curl",
            timeoutMs: timeout,
            maxRetries
          }
        }),
        results,
        warnings: results.length === 0 ? ["No PanSou results after normalization/filtering"] : [],
        errors: [],
        diagnostics: {
          phase: "direct-api",
          query,
          targetPan,
          attempts: diagnostics,
          transport: "curl",
          timeoutMs: timeout,
          maxRetries,
          totalCount: chosen.data?.data?.total || 0,
          mergedKeys: Object.keys(chosen.data?.data?.merged_by_type || {})
        }
      };
    } catch (error) {
      return {
        sourceId,
        status: ADAPTER_STATUSES.failed,
        toolPlan: this.buildToolPlan(query, options, {
          tool: "web_fetch",
          requiresAuth: false,
          reason: "curl-first PanSou API failed",
          metadata: { adapterId: "pansou-direct", transport: "curl", timeoutMs: timeout, maxRetries }
        }),
        results: [],
        warnings: [],
        errors: [error.message],
        diagnostics: {
          phase: "direct-api",
          query,
          targetPan,
          attempts: diagnostics,
          transport: "curl",
          timeoutMs: timeout,
          maxRetries,
          error: error.message
        }
      };
    }
  }
}

module.exports = {
  PansouDirectAdapter,
  buildCurlArgs,
  normalizePanType,
  normalizeResults,
  buildResultItem
};
