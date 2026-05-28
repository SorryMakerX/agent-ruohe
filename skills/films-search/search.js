#!/usr/bin/env node
/**
 * films-search — thin priority fallthrough orchestrator
 * Reads sources.json, filters by category + capability,
 * and runs matching adapters sequentially until one returns matching results.
 * 
 * Usage: node search.js "<query>" [category=anime|movie_tv|adult] [--cap=download|pan|stream] [--format=human|json]
 */

'use strict';

const { createAdapter } = require('./scripts/adapter-loader');
const sources = require('./registry/sources.json').sources;

// CLI parsing
const args = process.argv.slice(2);
const query = args[0];
let category = 'movie_tv';  // default
let cap = 'download';       // default
let format = 'json';        // default
let pantype = null;

for (let i = 1; i < args.length; i++) {
  // Handle --cap=stream format
  const capMatch = args[i].match(/^--cap=(.+)/);
  if (capMatch) { cap = capMatch[1]; continue; }
  if (args[i] === '--cap' && args[i + 1]) { cap = args[i + 1]; i++; continue; }
  // Handle --format=json format
  const fmtMatch = args[i].match(/^--format=(.+)/);
  if (fmtMatch) { format = fmtMatch[1]; continue; }
  if (args[i] === '--format' && args[i + 1]) { format = args[i + 1]; i++; continue; }
  // Handle --pantype=quark|baidu
  const ptMatch = args[i].match(/^--pantype=(.+)/);
  if (ptMatch) { pantype = ptMatch[1]; continue; }
  if (args[i] === '--pantype' && args[i + 1]) { pantype = args[i + 1]; i++; continue; }
  if (['movie_tv', 'anime', 'adult'].includes(args[i])) { category = args[i]; }
}

if (!query) {
  console.error('Usage: node search.js "<query>" [category] [--cap=download|pan|stream] [--format=human|json]');
  process.exit(1);
}

// Map --cap to capabilities array (comma-separated)
const capabilities = cap.split(',').map(c => c.trim());

// Filter sources: enabled, supports category, supports at least one capability
const matchedSources = sources.filter(s => {
  if (!s.enabled) return false;
  if (!s.supportedCategories || !s.supportedCategories.includes(category)) return false;
  if (!s.capabilities) return false;
  return s.capabilities.some(c => capabilities.includes(c));
});

// Sort by priority (lower = better)
// Respect per-capability priority override if present
function getPriority(source, cap) {
  if (source.capabilityPriorities && source.capabilityPriorities[cap] !== undefined) {
    return source.capabilityPriorities[cap];
  }
  return source.priority;
}
matchedSources.sort((a, b) => getPriority(a, cap) - getPriority(b, cap));

// Log what we're running
const sourceLabels = matchedSources.map(s => s.label).join(', ');
console.error(`[search] "${query}" | ${category} | cap=${cap} | sources: ${sourceLabels || 'none'}`);

// Run adapters in priority order — stop at first source with results
async function run() {
  if (matchedSources.length === 0) {
    output({ query, category, cap, results: [], sources: [] });
    return;
  }

  const ADAPTER_TIMEOUT = cap === 'pan' ? 90000 : 60000;

  const t0 = Date.now();
  let finalResults = [];
  const triedLabels = [];

  const MAX_RETRIES = 3;

  for (const source of matchedSources) {
    const st = Date.now();
    const adapter = createAdapter(source);

    let result = null;
    for (let attempt = 1; attempt <= MAX_RETRIES; attempt++) {
      result = await new Promise((resolve) => {
        const timer = setTimeout(() => {
          console.error(`[search]   ${source.label} ⏱ timeout (${(ADAPTER_TIMEOUT/1000).toFixed(0)}s)`);
          resolve({ status: 'timeout', results: [] });
        }, ADAPTER_TIMEOUT);
        adapter.search({ query, options: { category, capability: cap, maxResults: cap === 'pan' ? 2 : 5, targetPan: pantype } })
          .then(r => { clearTimeout(timer); resolve(r); })
          .catch(err => { clearTimeout(timer); resolve({ status: 'error', error: err.message, results: [] }); });
      });

      const count = result?.results?.length || 0;

      if (count > 0) break; // success, stop retrying

      if (attempt < MAX_RETRIES) {
        const retryLog = result?.status === 'timeout' ? 'timeout, retry' : `${count} results, retry`;
        console.error(`[search]   ${source.label} attempt ${attempt}/${MAX_RETRIES}: ${retryLog}`);
        await new Promise(resolve => setTimeout(resolve, 2000)); // 2s back-off
      }
    }

    const elapsed = ((Date.now() - st) / 1000).toFixed(1);
    const count = result?.results?.length || 0;
    const status = result?.status === 'timeout' ? '⏱' : result?.status === 'error' ? '✗' : '✓';
    console.error(`[search]   ${source.label} ${status} ${count} results (${elapsed}s)`);

    triedLabels.push(source.label);

    if (count > 0) {
      finalResults = result.results.filter(item =>
        item.kind && capabilities.includes(item.kind)
      );

      if (finalResults.length > 0) {
        break; // got matching results, stop trying lower-priority sources
      }
      // else: source returned results but none match the requested capability → fall through
    }
  }

  const total = ((Date.now() - t0) / 1000).toFixed(1);
  console.error(`[search] total: ${finalResults.length} results from ${triedLabels.join('→')} (${total}s)`);

  output({
    query,
    category,
    cap,
    count: finalResults.length,
    results: finalResults,
    sources: triedLabels
  });
}

function output(data) {
  if (format === 'json') {
    console.log(JSON.stringify(data));
  } else {
    // Human-readable
    console.log(`\n🔍 "${data.query}" [${data.category}] ${data.cap}`);
    console.log(`📊 ${data.count} results from ${data.sources.length} sources\n`);
    for (const r of data.results) {
      const kindEmoji = r.kind === 'stream' ? '▶️' : r.kind === 'download' ? '🧲' : r.kind === 'pan' ? '📦' : '📎';
      const qual = r.quality ? ` [${r.quality}]` : '';
      const size = r.size ? ` ${r.size}` : '';
      const seed = r.seeders ? ` 🌱${r.seeders}` : '';
      console.log(`${kindEmoji} ${r.title}${qual}${size}${seed}`);
      console.log(`   ${r.url}`);
      if (r.extractCode) console.log(`   🔑 提取码: ${r.extractCode}`);
      if (r.note) console.log(`   💡 ${r.note}`);
      console.log(`   ── ${r.source}`);
      console.log('');
    }
  }
}

run().catch(err => {
  console.error(`[search] fatal: ${err.message}`);
  process.exit(1);
});
