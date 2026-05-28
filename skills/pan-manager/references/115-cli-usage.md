# 115 CLI 用法参考

## 命令参数格式

115cli (`~/.hermes/pan-cli/bin/115cli`) 的命令参数格式与路径直觉不同，以下是实测正确的用法：

### ls — 列目录

```bash
# 列根目录
115cli ls "/"

# 列指定路径
115cli ls "/动漫"

# ⚠️ 传目录ID也可能返回同样内容（疑似bug）
115cli ls "<dir_id>"
```

**注意**：`ls` 在某些情况下传目录ID和传路径返回同样的内容。如果怀疑输出不对，尝试换另一种方式（路径 vs ID）。

### mkdir — 建目录

```bash
# ❌ 错误：不能直接传路径
115cli mkdir "/动漫/Re0"
# Error: -name flag is required

# ✅ 正确：需要 -name 和 -parent
115cli mkdir -name "Re0" -parent "<parent_dir_id>"

# 建根目录下的目录（parent 默认是 0）
115cli mkdir -name "电影"
```

### mv — 移动文件

```bash
# ❌ 错误：不能直接传源和目标
115cli mv "<file_id>" "<dir_id>"
# Error: both -dir and -ids flags are required

# ✅ 正确：需要 -dir（目标目录ID）和 -ids（逗号分隔的文件ID）
115cli mv -dir "<target_dir_id>" -ids "<file_id>"

# 移动多个文件
115cli mv -dir "<target_dir_id>" -ids "id1,id2,id3"
```

### cp — 复制文件

参数格式与 `mv` 相同：
```bash
115cli cp -dir "<target_dir_id>" -ids "<file_id>"
```

### rename — 重命名

```bash
115cli rename -h
# Usage of rename:
#   -name string    New name
#   -id string      File ID

# ✅ 正确用法
115cli rename -id "<file_id>" -name "新名字.mkv"
```

### offline — 离线下载

```bash
# 添加离线任务
115cli offline add -urls "magnet:?xt=urn:btih:..."

# 列离线任务
115cli offline list

# 删除离线任务
115cli offline delete -ids "<task_id>"
```

### search — 搜索

```bash
# ❌ 错误：不能直接传关键词
115cli search "关键词"
# Error: -keyword flag is required

# ✅ 正确：
115cli search -keyword "关键词"
```

**注意**：搜索功能当前可能有bug，返回 `unexpected end of JSON input`。

### transfer — 分享链转存

```bash
115cli transfer "<分享链接>"
```

### userinfo — 验证登录

```bash
115cli userinfo
```

## 目录ID获取

由于 `ls` 传ID可能返回异常，获取目录ID的可靠方式：
1. `115cli ls "/"` 看根目录列表，获取一级目录ID
2. `115cli ls "/动漫"` 获取子目录ID
3. 从输出中读取 `File ID` 列

## 目录结构探查 — 先看清再动手

**用户明确要求：操作前先看清目录结构，不要盲目执行。**

115cli 的 `ls` 有已知 bug：传子目录 ID 经常返回根目录内容。探查结构时必须用 `stat` 交叉验证：

```bash
# 1. 先看根目录
115cli ls "/"

# 2. 对可疑结果用 stat 验证
115cli stat -id "<dir_id>"
# 输出包含 Parent ID，可确认层级关系

# 3. 确认子目录存在且 parent 正确
115cli stat -id "<child_dir_id>"
# 如果 Parent ID 匹配父目录 ID，说明结构正确
```

**关键原则**：
- 不要假设目录结构——`ls "/动漫"` 可能返回根目录内容
- `stat -id` 是验证目录位置和层级的唯一可靠方式
- 新建目录前先用 `ls "/"` + `stat` 确认现有结构
- 用户说"目录不对"时，立即停止操作，用 `stat` 逐层验证后再继续

## 常见问题

**Q: `ls` 传目录ID返回的内容和传路径一样？**
A: 这是已知的115cli行为问题。必须用 `stat -id` 验证目录真实位置和层级。

**Q: 怎么确定文件在哪个目录？**
A: `115cli search -keyword "文件名"` 可以搜索，但如果搜索功能有bug，用 `stat -id "<file_id>"` 看 Parent ID。

**Q: 离线完成的文件默认在哪里？**
A: 通常在根目录下。用 `ls "/"` 找文件名，再用 `stat -id "<file_id>"` 确认 Parent ID。

**Q: 用户说"目录不对"怎么办？**
A: 立即停止所有文件操作。用 `ls "/"` 和 `stat -id` 逐层验证现有结构，确认问题后再执行。不要凭印象继续操作。
