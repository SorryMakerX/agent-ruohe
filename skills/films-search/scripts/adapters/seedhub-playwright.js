const { playwrightFetch } = require('./playwright-fetch');

/**
 * SeedHub adapter using Playwright - Simplified version
 */
async function seedhubPlaywrightAdapter(query, options = {}) {
  const { maxResults = 5, timeout = 60000, targetPan = null } = options;

  console.log(`[SeedHub-PW] 搜索: ${query}${targetPan ? ' (target: ' + targetPan + ')' : ''}`);

  try {
    // 1. 搜索页
    const searchUrl = `https://www.seedhub.pro/s/${encodeURIComponent(query)}`;
    const searchHtml = await fetchPage(searchUrl, 5000, timeout);
    
    // 2. 提取电影列表
    const movies = parseMovieList(searchHtml);
    console.log(`[SeedHub-PW] 找到 ${movies.length} 部影视`);
    
    if (movies.length === 0) return [];

    // 3. 获取前N部的详情
    const allResources = [];
    for (let i = 0; i < Math.min(movies.length, maxResults); i++) {
      const movie = movies[i];
      console.log(`[SeedHub-PW] [${i+1}/${Math.min(movies.length, maxResults)}] ${movie.title}`);
      
      try {
        const detailHtml = await fetchPage(movie.url, 5000, 30000);
        const resources = await parseDetailPage(detailHtml, movie, { targetPan });
        allResources.push(...resources);
      } catch (error) {
        console.error(`[SeedHub-PW]   ✗ 详情页获取失败: ${error.message}`);
      }
      
      if (i < Math.min(movies.length, maxResults) - 1) {
        await sleep(2000);
      }
    }

    console.log(`[SeedHub-PW] 共提取 ${allResources.length} 个资源`);
    return allResources;

  } catch (error) {
    console.error('[SeedHub-PW] 错误:', error.message);
    throw error;
  }
}

async function fetchPage(url, waitMs, timeout) {
  // seedhub.pro has clean DNS — direct connection works
  // Cloudflare JS Challenge handled by Playwright + anti-detection
  const result = await playwrightFetch(url, { waitAfterLoad: waitMs, timeout, noProxy: true });
  if (!result.success) {
    throw new Error(`Failed to fetch: ${url}`);
  }
  return result.content;
}

function parseMovieList(html) {
  const movies = [];
  const pattern = /<h2><a[^>]*href="(\/movies\/\d+\/)"[^>]*>#<\/a>\s*([^<]+)<\/h2>/g;
  let match;
  
  while ((match = pattern.exec(html)) !== null) {
    movies.push({
      url: `https://www.seedhub.pro${match[1]}`,
      title: match[2].trim()
    });
  }
  
  return movies;
}

async function parseDetailPage(html, movie, options = {}) {
  const { targetPan = null } = options;
  const decodedHtml = html.replace(/&amp;/g, '&');
  const resources = [];
  
  // 提取所有跳转链接
  const linkPattern = /href="(\/link_start\/\?redirect_to=[^"]+)"\s*(?:title="([^"]+)")?/g;
  let match;
  
  const redirectLinks = [];
  while ((match = linkPattern.exec(decodedHtml)) !== null) {
    redirectLinks.push({
      url: `https://www.seedhub.pro${match[1]}`,
      title: match[2] || '未知'
    });
  }
  
  console.log(`[SeedHub-PW]   找到 ${redirectLinks.length} 个资源链接`);

  // 标题打分排序：命中 targetPan 的排前面
  function scoreLink(link) {
    let score = 0;
    const t = link.title.toLowerCase();
    
    if (targetPan) {
      if (t.includes(targetPan.toLowerCase())) score += 100;
    } else {
      // 无偏好时：夸克 > 百度
      if (t.includes('夸克')) score += 50;
      if (t.includes('百度')) score += 30;
    }
    // 质量加分
    if (t.includes('4k')) score += 10;
    if (t.includes('1080')) score += 5;
    // 更新时效
    if (t.includes('今天')) score += 3;
    
    return score;
  }

  const sorted = redirectLinks
    .map((link, idx) => ({ ...link, _idx: idx, _score: scoreLink(link) }))
    .sort((a, b) => b._score - a._score);

  // 跳过得分为0的（完全不相关），逐个打开直到找到目标数量
  // 标题未知时降级：不跳过，按顺序探
  const allUnknown = sorted.every(l => l.title === '未知');
  const maxToOpen = targetPan ? 10 : redirectLinks.length;
  let opened = 0;
  
  for (const link of sorted) {
    if (opened >= maxToOpen) break;
    if (!allUnknown && targetPan && link._score < 50) {
      console.log(`[SeedHub-PW]   跳过不匹配: ${link.title}`);
      continue;
    }
    
    opened++;
    
    try {
      const linkHtml = await fetchPage(link.url, 2000, 30000);
      
      const quarkLink = extractLink(linkHtml, 'quark');
      const baiduLink = extractLink(linkHtml, 'baidu');
      const extractCode = extractCodeFromHtml(linkHtml);
      
      const panLink = quarkLink || baiduLink;
      const panType = quarkLink ? 'quark' : (baiduLink ? 'baidu' : 'unknown');
      
      if (panLink) {
        // 有偏好时检查是否匹配目标类型
        if (targetPan && panType !== targetPan) {
          console.log(`[SeedHub-PW]     ${panType} 不匹配目标 ${targetPan}，跳过`);
          continue;
        }
        resources.push({
          title: `${movie.title} - ${link.title}`,
          category: 'movie_tv',
          kind: 'pan',
          linkType: 'pan',
          pan: panType,
          url: panLink,
          extractCode: extractCode || '',
          quality: detectQuality(link.title),
          source: 'SeedHub',
          sourceTier: 'registry',
          confidence: 0.9,
          pageUrl: movie.url
        });
        
        console.log(`[SeedHub-PW]     ✓ ${panType}: ${panLink.substring(0, 50)}...`);
        
        // 找到足够目标就停
        if (targetPan && resources.length >= 5) {
          console.log(`[SeedHub-PW]   已找到 ${resources.length} 个${targetPan}链接，停止`);
          break;
        }
      }
      
      await sleep(1500);
      
    } catch (error) {
      console.error(`[SeedHub-PW]     ✗ 解析失败: ${error.message}`);
    }
  }
  
  return resources;
}

function extractLink(html, type) {
  const patterns = type === 'quark' ? [
    /var panLink = "(https:\/\/pan\.quark\.cn\/s\/[^"]+)"/,
    /https:\/\/pan\.quark\.cn\/s\/[a-zA-Z0-9]+/,
    /pan\.quark\.cn\/s\/[a-zA-Z0-9]+/
  ] : [
    /var panLink = "(https:\/\/pan\.baidu\.com\/s\/[^"]+)"/,
    /https:\/\/pan\.baidu\.com\/s\/[a-zA-Z0-9_-]+/,
    /pan\.baidu\.com\/s\/[a-zA-Z0-9_-]+/
  ];
  
  for (const pattern of patterns) {
    const match = html.match(pattern);
    if (match) {
      const link = match[1] || match[0];
      return link.startsWith('http') ? link : `https://${link}`;
    }
  }
  
  return null;
}

function extractCodeFromHtml(html) {
  const patterns = [
    /提取码[：:]\s*([a-zA-Z0-9]{4})/,
    /密码[：:]\s*([a-zA-Z0-9]{4})/,
    /code[：:]\s*([a-zA-Z0-9]{4})/i,
    /pwd=([a-zA-Z0-9]{4})/
  ];
  
  for (const pattern of patterns) {
    const match = html.match(pattern);
    if (match) return match[1];
  }
  
  return null;
}

function detectQuality(title) {
  if (title.includes('4K')) return '4K';
  if (title.includes('1080') || title.includes('1080P')) return '1080P';
  if (title.includes('720') || title.includes('720P')) return '720P';
  return 'SD';
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

module.exports = { seedhubPlaywrightAdapter };
