# films-search → pan-manager 管道

## 完整链路（含验证）

```
films-search --cap=pan --format=json
  → JSON 解析（pan/url/extractCode）
  → 浏览器打开链接验证内容 ⚠️
    • 格式：zip/rar → 告知用户不能在线播，给替代方案
    • 格式：mkv/mp4 → 继续
    • 异常：空目录/文件过小/违规 → 反馈并中止
  → CLI 直调转存
  → 验证转存结果（文件名+大小）
```

无中间 wrapper。Agent 解析 JSON → 验证 → 调 CLI。

## films-search 输出格式

```json
{"results":[{"pan":"quark","url":"https://pan.quark.cn/s/d673c8d25834","extractCode":""}]}
```

| 字段 | 用途 |
|------|------|
| `pan` | 判断 CLI：`quark` → kuake, `baidu` → BaiduPCS-Go |
| `url` | 转存链接 |
| `extractCode` | 提取码（空字符串 = 无密码） |

## CLI 映射

```bash
# 夸克
cd ~/.hermes/pan-cli/quark-config && source .env && \
  ../bin/kuake share-save "$url" "$extractCode" "/电影"

# 百度（不支持 --save-dir，需 mv）
~/.hermes/pan-cli/bin/BaiduPCS-Go transfer "$url" "$extractCode" && \
  ~/.hermes/pan-cli/bin/BaiduPCS-Go mv "/<文件名>" "/电影"
```

## 实测验证

- 搜索词："奥本海默"
- 耗时：~52s（SeedHub 多页导航）
- LIBVIO 先跑但返回 stream 结果被过滤，fallthrough 到 SeedHub
- SeedHub 返回 1 条夸克盘 → CLI 转存 `/电影/` → 成功
