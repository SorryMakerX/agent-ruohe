# 115cli 已知 Bug 与 Workaround

## Bug 1: ls 命令返回根目录内容

**现象**：`115cli ls <directory_id>` 传任何目录 ID 都返回根目录 `/` 的内容，而不是该目录下的文件。

**复现**：
```bash
# 根目录
115cli ls "/"
# → 返回根目录内容（正确）

# 子目录 ID
115cli ls "3433699939821606689"
# → 仍然返回根目录内容（错误！应该返回该目录下的文件）
```

**影响**：
- 无法通过 CLI 查看任何子目录的内容
- 目录结构只能靠猜，文件管理效率极低
- 用户说"目录不对"时无法快速验证

**Workaround**：
- 用 `stat -id <directory_id>` 查看单个目录/文件的元信息（Parent ID、Name、Type）
- 通过 Parent ID 链式推断目录层级
- 文件移动/重命名等操作仍然可用（因为用 ID 直接操作，不依赖 ls）

```bash
# 验证目录层级
115cli stat -id "3433699939821606689"
# → Name: 动漫, Parent ID: 0, Type: Directory

115cli stat -id "3433699973954851922"
# → Name: Re0, Parent ID: 3433699939821606689, Type: Directory

115cli stat -id "3433697778689693249"
# → Name: Re0 S04E07.mkv, Parent ID: 3433699973954851922, Type: Directory
```

## Bug 2: stat 把文件显示成 Directory

**现象**：`115cli stat -id <file_id>` 对离线完成的视频文件返回 `Type: Directory`，`Size: 0 B`。

**复现**：
```bash
115cli stat -id "3433697778689693249"
# → Name: Re0 S04E07.mkv
# → Type: Directory  ← 错误！应该是 File
# → Size: 0 B        ← 错误！应该有实际大小
```

**影响**：
- 无法通过 CLI 判断文件类型和大小
- 脚本按类型过滤时会误判（把视频当成目录）
- 无法确认离线任务是否真正完成

**Workaround**：
- 通过 115 网页端验证文件实际状态
- CLI 的 `offline list` 可以查看离线任务进度（显示文件名和状态）
- 文件操作（mv/rename/rm）不受此影响，ID 操作仍然有效

## 综合影响评估

| 操作 | 是否受影响 | 说明 |
|------|-----------|------|
| 离线下载 | ❌ 否 | `offline add` / `offline list` 正常工作 |
| 文件移动 | ❌ 否 | `mv -dir -ids` 用 ID 操作，不依赖 ls |
| 文件重命名 | ❌ 否 | `rename -id -name` 用 ID 操作 |
| 文件删除 | ❌ 否 | `rm` 支持路径，正常工作 |
| 目录创建 | ❌ 否 | `mkdir -name -parent` 正常工作 |
| 查看目录内容 | ✅ 是 | ls 返回根目录，无法查看子目录 |
| 确认文件类型/大小 | ✅ 是 | stat 显示 Directory，无法判断 |
| 搜索文件 | ✅ 是 | `search -keyword` 报错或返回异常 |

## 修复状态

- **当前版本**：v0.3.3（Go 二进制，静态链接）
- **源码位置**：未知（第三方闭源或半开源工具）
- **修复方案**：
  1. 短期：用 `stat` 链式验证代替 `ls`，网页端辅助确认
  2. 中期：用 Python 直接调 115 Web API 替代 CLI（需要提取 cookie）
  3. 长期：等上游修复或换用其他 115 客户端

## 用户沟通策略

当用户发现目录结构不对时：
1. **立即停止操作**，不要继续移动/创建目录
2. 用 `stat -id` 逐个验证关键目录和文件的 Parent ID
3. 简短告知用户："115cli 的 ls 命令有 bug，返回的不是真实目录内容，我用 stat 验证一下"
4. 根据 stat 结果修正操作

不要向用户长篇解释 bug 的技术细节，简短说明 + 立即验证 + 修正即可。
