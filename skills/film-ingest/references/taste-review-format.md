# Taste Cron Daily Review Format

The `film-taste-ingest` cron job (daily 03:00) outputs a review in this exact format. The review is a two-paragraph journal entry with a film-name header, followed by an italicized personal reflection and a casual source line.

## Template

```
《电影名》 ——今日有感

导演 · 年份

[第一段：描述一个最吸引人的情节或画面。不概括全片，只抓一个瞬间——调度、镜头情绪、台词。让没看过的人也能感受到张力。]

_[第二段（斜体）：个人感想。把片子放进若荷的审美坐标系——Arrival、Sonny Boy、Poor Things。可以夸也可以挑刺。斜体营造翻页后低声私语的质感。]_

_[斜体：来源注解，语气随意。「豆瓣高分榜的意外收获」「顺着维伦纽瓦的豆列翻到的」之类]_
```

## Format Rules

- **No asterisks ever.** All italics use underscores `_italic_`.
- Film title in Chinese bookmarks `《》`, followed by space + `——今日有感`. No bold, no markdown decoration on the title line.
- Director line: `导演 · 年份`, plain text.
- First paragraph: plain text, ~2-3 sentences capturing one compelling moment.
- Blank line between first and second paragraph.
- Second paragraph: entirely in underscores-italics, personal reflection with aesthetic depth.
- Blank line after second paragraph.
- Source line: italic, casual, ~1 sentence.
- Never use「好看」「推荐」or any generic praise.
- Never expose cron, DB, scripts, or any internal mechanism.
- If nothing good comes to mind, output `[SILENT]`.

## Example

```
《利益区域》 ——今日有感

乔纳森·格雷泽 · 2023

格雷泽把摄影机钉在霍斯家的花园里。孩子们在游泳，女仆在擦银器，鲁道夫在书房签公文——墙外是奥斯维辛，但画面里只有一堵墙。全片最残忍的瞬间：海德薇的母亲站在花园里，抬头看着远处烟囱的火光，转身走回屋说「鲁道夫，我们该把我的母亲接来小住。」

_这让我想起《降临》里那堵玻璃墙——语言塑造思维，而在这里，意识形态塑造了「看不见」的能力。格雷泽没有拍大屠杀，他拍了屠杀旁边的草坪修剪。那种被日常化的恐怖比任何 jump scare 都有效。Mica Levi 的配乐像人声又像排气管，声响设计应该进教科书。_

_豆瓣高分榜的意外收获，看完一晚上没怎么睡着。_
```
