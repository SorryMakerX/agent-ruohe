const { BaseAdapter } = require('./base-adapter');

const ANTI_DETECT_SCRIPT = `() => {
  Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
  Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
  Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN', 'zh', 'en'] });
  window.chrome = { runtime: {}, loadTimes: () => {}, csi: () => {}, app: { isInstalled: false } };
  const originalQuery = window.navigator.permissions.query;
  window.navigator.permissions.query = (parameters) => (
    parameters.name === 'notifications'
      ? Promise.resolve({ state: Notification.permission })
      : originalQuery(parameters)
  );
}`;

const CODE_PATTERN = /^[A-Z]{2,6}-\d{2,5}$/i;

const ACTRESS_NAMES = {
  '波多野结衣': '波多野結衣',
  '三上悠亚': '三上悠亜',
  '桥本有菜': '橋本ありな',
  '深田咏美': '深田えいみ',
  '明里紬': '明里つむぎ',
  '桃乃木香奈': '桃乃木かな',
  '相泽南': '相沢みなみ',
  '松下纱荣子': '松下紗栄子',
  '葵司': '葵つかさ',
  '大槻响': '大槻ひびき',
  '篠田优': '篠田ゆう',
  '北条麻妃': '北条麻妃',
  '东条夏': '東条なつ',
  '水卜樱': '水卜さくら',
  '安斋拉拉': '安齋らら',
  '河北彩花': '河北彩花',
  '石川澪': '石川澪',
  '新有菜': '新ありな',
  '宫下玲奈': '宮下玲奈',
  '小凑四叶': '小湊よつ葉',
  '未步奈奈': '未歩なな',
  '乃木坂真夏': '乃木坂真夏',
  '藤森里穂': '藤森里穂',
  '木下凛凛子': '木下凛々子',
  '长泽茉里奈': '長澤まりな',
  '向井蓝': '向井藍',
  '枢木葵': '枢木あおい',
  '樱空桃': '桜空もも',
  '宇都宫紫苑': '宇都宮しをん',
  '桃谷绘里香': '桃谷エリカ',
  '白石茉莉奈': '白石茉莉奈',
  '高桥圣子': '高橋しょう子',
  '纱仓真菜': '紗倉まな',
  '佐山爱': '佐山愛',
  '加藤桃香': '加藤ももか',
  '架乃由罗': '架乃ゆら',
  '坂道美琉': '坂道みる',
  '七泽米亚': '七沢みあ',
  '小野六花': '小野六花',
  '八木奈奈': '八木奈々',
  '百濑飞鸟': '百瀬あすか',
  '坂井千晴': '坂井千晴',
  '白桃花': '白桃はな',
  '二宫光': '二宮ひかり',
  '小岛南': '小島みなみ',
  '希岛爱理': '希島あいり',
  '川上奈奈美': '川上奈々美',
  '园田美樱': '園田みおん',
  '爱音麻里亚': '愛音まりあ',
  '山岸逢花': '山岸逢花',
  '黑川堇': '黒川すみれ',
  '川村晴': '川村晴',
  '久留木玲': '久留木玲',
  '永濑唯': '永瀬ゆい',
  '渚光希': '渚みつき',
  '河合明日菜': '河合あすな',
  '衣吹花音': '衣吹かのん',
  '乃木萤': '乃木蛍',
  '美谷朱里': '美谷朱里',
  '水野朝阳': '水野朝陽',
  '樱井步': '桜井あゆ',
  '吉高宁宁': '吉高寧々',
  '星宫一花': '星宮一花',
  '夏目彩春': '夏目彩春',
  '小野夕子': '小野夕子',
  '美乃雀': '美乃すずめ',
  '辻井穗香': '辻井ほのか',
  '叶可怜': '叶カレン',
  '月云夜': '月雲よる',
  '神宫寺奈绪': '神宮寺ナオ',
  '松本一香': '松本いちか',
  '八掛海': '八掛うみ',
  '流川莉央': '流川莉央',
  '村上悠华': '村上悠華',
  '石原希望': '石原希望',
  '古川穗花': '古川ほのか',
  '宫城理惠': '宮城りえ',
  '南乃空': '南乃そら',
  '宇野美玲': '宇野みれい',
  '弥生美月': '弥生みづき',
  '森日向子': '森日向子',
  '小花暖': '小花のん',
  '河西丽央奈': '河西れおな',
  '神木丽': '神木麗',
  '西宫梦': '西宮ゆめ',
  '白峰美羽': '白峰ミウ',
  '北野未奈': '北野未奈',
  '樱空桃': '桜空もも',
  '天马唯': '天馬ゆい',
  '宫城理惠': '宮城りえ',
  '笕纯': '筧ジュン',
  '鹫尾芽衣': '鷲尾めい',
  '梦乃爱华': '夢乃あいか',
  '伊东爱瑠': '伊東める',
  '广濑里绪菜': '広瀬りおな',
  '奥田咲': '奥田咲',
  '乃木坂真夏': '乃木坂真夏',
};

const HOT_PAGES = {
  '排行榜': '/ja/actresses/ranking',
  '女优排行榜': '/ja/actresses/ranking',
  '人气女优': '/ja/actresses/ranking',
  '排行': '/ja/actresses/ranking',
  'ranking': '/ja/actresses/ranking',
  '本周最热': '/dm169/ja/weekly-hot',
  '本周热门': '/dm169/ja/weekly-hot',
  '本周': '/dm169/ja/weekly-hot',
  'weekly': '/dm169/ja/weekly-hot',
  '本月最热': '/dm169/ja/monthly-hot',
  '本月热门': '/dm169/ja/monthly-hot',
  '本月': '/dm169/ja/monthly-hot',
  'monthly': '/dm169/ja/monthly-hot',
  '今日最热': '/dm169/ja/today-hot',
  '今日热门': '/dm169/ja/today-hot',
  '今日': '/dm169/ja/today-hot',
  'today': '/dm169/ja/today-hot',
  '新作': '/ja/new',
  '最新': '/ja/new',
  '新片': '/ja/new',
  'new': '/ja/new',
  '最新发布': '/ja/release',
  '最新发售': '/ja/release',
  'release': '/ja/release',
  '今日更新': '/ja/today',
  'daily': '/ja/daily',
  '热门': '/ja/popular',
  'popular': '/ja/popular',
  'hot': '/ja/hot',
  '趋势': '/ja/trending',
  ' trending': '/ja/trending',
  '最热': '/ja/hot',
  'top': '/ja/top',
  '最新上架': '/ja/latest',
  'latest': '/ja/latest',
  '最近更新': '/ja/recent',
  'recent': '/ja/recent',
  '最近': '/ja/updated',
  'updated': '/ja/updated',
  '女优': '/ja/actresses',
  'actresses': '/ja/actresses',
  'stars': '/ja/stars',
  '类别': '/ja/categories',
  'categories': '/ja/categories',
  '标签': '/ja/tags',
  'tags': '/ja/tags',
  '类型': '/ja/genres',
  'genres': '/ja/genres',
  '系列': '/ja/series/new-release',
  'series': '/ja/series/new-release',
  '新系列': '/ja/series/new-release',
};

async function scrapeSearchResults(query, maxResults = 10) {
  const searchUrl = `https://missav.com/search/${encodeURIComponent(query)}`;

  let browser;
  try {
    const { page, browser: br } = await BaseAdapter.launchPage(searchUrl, {
      waitMs: 20000,
      timeout: 30000,
      initScript: ANTI_DETECT_SCRIPT,
      userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
    });
    browser = br;

    const title = await page.title();
    console.log(`[MissAV-Adult] 搜索页面标题: ${title}`);

    if (title.includes('Just a moment') || title.includes('Checking')) {
      console.log('[MissAV-Adult] CF验证中，再等待10秒...');
      await page.waitForTimeout(10000);
    }

    const videos = await page.evaluate((max) => {
      const results = [];
      const seen = new Set();

      document.querySelectorAll('a[href]').forEach(a => {
        const href = a.getAttribute('href') || '';
        const pathMatch = href.match(/^https:\/\/missav\.com\/([a-z]+-\d+(?:-uncensored-leak)?)$/) ||
                          href.match(/^\/([a-z]+-\d+(?:-uncensored-leak)?)$/);
        if (pathMatch && !href.includes('/search/') && !href.includes('/genres/')
            && !href.includes('/actresses/') && !href.includes('/makers/')
            && !href.includes('/dm') && !href.includes('/categories/')
            && !href.includes('/tags/') && !href.includes('/stars/')) {
          const code = pathMatch[1].toUpperCase();
          if (!seen.has(code)) {
            seen.add(code);
            const card = a.closest('[class*="thumbnail"], [class*="video"], [class*="card"], li') || a.parentElement;
            const titleEl = card.querySelector('img');
            const videoTitle = titleEl?.alt || titleEl?.title || card.textContent.trim() || code;
            results.push({
              code,
              title: videoTitle,
              url: href.startsWith('http') ? href : 'https://missav.com' + href
            });
          }
        }
      });

      return results.slice(0, max);
    }, maxResults);

    console.log(`[MissAV-Adult] 搜索找到 ${videos.length} 个视频`);
    return videos;
  } finally {
    if (browser) await browser.close().catch(() => {});
  }
}

async function scrapeHotVideos(pageUrl, maxResults = 10) {
  let browser;
  try {
    const { page, browser: br } = await BaseAdapter.launchPage(pageUrl, {
      waitMs: 20000,
      timeout: 30000,
      initScript: ANTI_DETECT_SCRIPT,
      userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
    });
    browser = br;

    const title = await page.title();
    console.log(`[MissAV-Adult] 热门页标题: ${title}`);

    if (title.includes('Just a moment') || title.includes('Checking')) {
      console.log('[MissAV-Adult] CF验证中，再等待10秒...');
      await page.waitForTimeout(10000);
    }

    const videos = await page.evaluate((max) => {
      const results = [];
      const seen = new Set();

      document.querySelectorAll('a[href*="/ja/"], a[href*="/cn/"], a[href*="/dm/"]').forEach(a => {
        const href = a.getAttribute('href') || a.href || '';
        const match = href.match(/missav\.\w+\/(ja|cn|dm|en)\/([^\/]+)$/);
        if (match) {
          const slug = match[2];
          if (!seen.has(slug)) {
            seen.add(slug);
            const card = a.closest('[class*="thumbnail"], [class*="video"], [class*="card"], li') || a.parentElement;
            const titleEl = card.querySelector('img');
            const videoTitle = titleEl?.alt || titleEl?.title || card.textContent.trim() || slug;
            results.push({
              code: slug.toUpperCase(),
              title: videoTitle,
              url: href.startsWith('http') ? href : 'https://missav.com' + href
            });
          }
        }
      });

      return results.slice(0, max);
    }, maxResults);

    console.log(`[MissAV-Adult] 热门页找到 ${videos.length} 个视频`);
    return videos;
  } finally {
    if (browser) await browser.close().catch(() => {});
  }
}

async function scrapeActressRanking(pageUrl, maxResults = 20) {
  let browser;
  try {
    const { page, browser: br } = await BaseAdapter.launchPage(pageUrl, {
      waitMs: 20000,
      timeout: 30000,
      initScript: ANTI_DETECT_SCRIPT,
      userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
    });
    browser = br;

    const title = await page.title();
    console.log(`[MissAV-Adult] 女优排行页标题: ${title}`);

    if (title.includes('Just a moment') || title.includes('Checking')) {
      console.log('[MissAV-Adult] CF验证中，再等待10秒...');
      await page.waitForTimeout(10000);
    }

    const actresses = await page.evaluate((max) => {
      const results = [];
      const seen = new Set();

      document.querySelectorAll('a[href*="/ja/actresses/"]').forEach((a, index) => {
        const href = a.getAttribute('href') || a.href || '';
        const match = href.match(/actresses\/([^\/]+)$/);
        if (match) {
          const name = decodeURIComponent(match[1]);
          if (!seen.has(name)) {
            seen.add(name);
            const card = a.closest('[class*="actress"], [class*="card"], li, div') || a.parentElement;
            const titleEl = card.querySelector('img');
            const displayName = titleEl?.alt || titleEl?.title || name;
            results.push({
              rank: index + 1,
              name: displayName,
              url: href.startsWith('http') ? href : 'https://missav.com' + href
            });
          }
        }
      });

      return results.slice(0, max);
    }, maxResults);

    console.log(`[MissAV-Adult] 女优排行找到 ${actresses.length} 位女优`);
    return actresses;
  } finally {
    if (browser) await browser.close().catch(() => {});
  }
}

function buildMissavLinks(query, maxResults = 10) {
  const results = [];
  const normalizedQuery = query.trim();

  // 1. 番号直达
  if (CODE_PATTERN.test(normalizedQuery)) {
    const code = normalizedQuery.toUpperCase();
    results.push({
      code,
      title: `${code} - MissAV 直达`,
      url: `https://missav.com/${code.toLowerCase()}`,
      source: 'constructed'
    });
    return results;
  }

  // 2. 女优名映射
  const actressRealName = ACTRESS_NAMES[normalizedQuery];
  if (actressRealName) {
    results.push({
      name: actressRealName,
      title: `${normalizedQuery} (${actressRealName}) - MissAV 女优页`,
      url: `https://missav.com/ja/actresses/${encodeURIComponent(actressRealName)}`,
      source: 'constructed'
    });
    return results;
  }

  // 3. 热门页面关键词
  for (const [keyword, path] of Object.entries(HOT_PAGES)) {
    if (normalizedQuery.includes(keyword)) {
      results.push({
        keyword,
        title: `${normalizedQuery} - MissAV ${keyword}`,
        url: `https://missav.com${path}`,
        source: 'constructed'
      });
      if (results.length >= maxResults) break;
    }
  }

  if (results.length > 0) return results;

  // 4. 通用搜索链接
  results.push({
    title: `${normalizedQuery} - MissAV 搜索`,
    url: `https://missav.com/search/${encodeURIComponent(normalizedQuery)}`,
    source: 'constructed'
  });

  return results;
}

async function missavAdultAdapter(query, options = {}) {
  const { maxResults = 10, timeout = 60000 } = options;
  const normalizedQuery = query.trim();

  console.log(`[MissAV-Adult] 查询: ${normalizedQuery}`);

  let results = [];

  try {
    // 1. 热门页面/排行榜关键词 → 直接抓取
    for (const [keyword, path] of Object.entries(HOT_PAGES)) {
      if (normalizedQuery.includes(keyword)) {
        const pageUrl = `https://missav.com${path}`;
        console.log(`[MissAV-Adult] 匹配热门关键词 "${keyword}"，抓取 ${pageUrl}`);

        if (path.includes('actresses/ranking') || path.includes('actresses')) {
          const actresses = await scrapeActressRanking(pageUrl, maxResults);
          results = actresses.map(a => ({
            title: `${a.rank ? `#${a.rank} ` : ''}${a.name}`,
            category: 'adult',
            kind: 'person',
            linkType: 'page',
            url: a.url,
            quality: null,
            source: 'MissAV',
            sourceTier: 'registry',
            confidence: 0.8,
            pageUrl: a.url
          }));
        } else {
          const videos = await scrapeHotVideos(pageUrl, maxResults);
          results = videos.map(v => ({
            title: v.title,
            category: 'adult',
            kind: 'stream',
            linkType: 'stream',
            url: v.url,
            quality: 'HD',
            source: 'MissAV',
            sourceTier: 'registry',
            confidence: 0.85,
            pageUrl: v.url
          }));
        }
        break;
      }
    }

    // 2. 搜索结果抓取
    if (results.length === 0) {
      try {
        const videos = await scrapeSearchResults(normalizedQuery, maxResults);
        results = videos.map(v => ({
          title: v.title,
          category: 'adult',
          kind: 'stream',
          linkType: 'stream',
          url: v.url,
          quality: 'HD',
          source: 'MissAV',
          sourceTier: 'registry',
          confidence: 0.85,
          pageUrl: v.url
        }));
      } catch (searchError) {
        console.error(`[MissAV-Adult] 搜索抓取失败: ${searchError.message}`);
      }
    }

    // 3. Fallback: 构造直达链接
    if (results.length === 0) {
      console.log('[MissAV-Adult] 抓取失败，fallback 到直达链接');
      const links = buildMissavLinks(normalizedQuery, maxResults);
      results = links.map(l => ({
        title: l.title,
        category: 'adult',
        kind: l.name ? 'person' : 'stream',
        linkType: l.name ? 'page' : 'stream',
        url: l.url,
        quality: l.code ? 'HD' : null,
        source: 'MissAV',
        sourceTier: 'registry',
        confidence: 0.7,
        pageUrl: l.url,
        constructed: true
      }));
    }

    console.log(`[MissAV-Adult] 返回 ${results.length} 个结果`);
    return results;

  } catch (error) {
    console.error(`[MissAV-Adult] 错误: ${error.message}`);
    // 最终 fallback
    const links = buildMissavLinks(normalizedQuery, maxResults);
    return links.map(l => ({
      title: l.title,
      category: 'adult',
      kind: l.name ? 'person' : 'stream',
      linkType: l.name ? 'page' : 'stream',
      url: l.url,
      quality: l.code ? 'HD' : null,
      source: 'MissAV',
      sourceTier: 'registry',
      confidence: 0.6,
      pageUrl: l.url,
      constructed: true
    }));
  }
}

module.exports = { missavAdultAdapter, scrapeSearchResults, scrapeHotVideos, scrapeActressRanking, buildMissavLinks };
