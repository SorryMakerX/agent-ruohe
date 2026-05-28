# Verification

## Should Trigger

- `黑袍第三季第七集讲了什么？`
- `re0什么时候播？`
- `昨天更新了吗？`
- `你记不记得飞驰人生2？`

## Should Not Trigger

- `我喜欢看飞驰人生2`
- `我在追鬼灭`
- `把这部加入我在追`
- `帮我找资源`

## Answer Shape Checks

### Plot Query

- only return concrete plot facts
- do not add review or commentary

### Status Query

- only return dates, progress, or completion state
- do not add plot

### Memory Presence Query

- only return presence / pending / absent state
- do not add plot or status unless explicitly asked

## Safety Checks

- do not guess alternate DB files
- read only from `data/film/film_tracker.db`
- do not write to any table
- if title or scope is unstable, ask one clarification question
