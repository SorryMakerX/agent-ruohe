"use strict";

const fs = require("fs");
const path = require("path");

let titleMappings = null;

function loadMappings() {
  if (titleMappings) return titleMappings;
  try {
    const data = fs.readFileSync(path.join(__dirname, "..", "data", "title-mappings.json"), "utf8");
    const parsed = JSON.parse(data);
    titleMappings = parsed.mappings || {};
  } catch (e) {
    titleMappings = {};
  }
  return titleMappings;
}

function hasCJK(text) {
  return /[\u4e00-\u9fff\u3400-\u4dbf\u{20000}-\u{2a6df}]/u.test(text);
}

function translateToEnglish(query) {
  const mappings = loadMappings();
  const trimmed = query.trim();
  if (mappings[trimmed]) {
    return mappings[trimmed];
  }
  // Try partial match
  for (const [cn, en] of Object.entries(mappings)) {
    if (trimmed.includes(cn)) {
      return trimmed.replace(cn, en);
    }
  }
  return query;
}

module.exports = { translateToEnglish, hasCJK, loadMappings };
