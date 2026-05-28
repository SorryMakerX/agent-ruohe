# 夸克 kuake CLI 功能限制

## 现状（2026-05-20）

当前安装的 `kuake` CLI（`~/.hermes/pan-cli/bin/kuake-real`）功能有限，且**不同版本/构建支持的命令可能不同**。不要凭印象、文档或直觉假设哪些命令可用。

### 关键教训：先探测，再调用

2026-05-20 会话中曾出现：先以为 `move`/`delete` 不可用（因 `--help` 不工作且之前返回过 `UNKNOWN_COMMAND`），后用 `strings` 探测发现实际支持 `move` 和 `delete`，成功完成了文件移动和清理。这说明**命令可用性会随版本变化，必须每次探测**。

### 探测可用命令的正确方法

`kuake` 不支持 `--help`，直接执行无参数或传 `--help` 都返回空或报错。确认可用命令的唯一可靠方式：

```bash
strings ~/.hermes/pan-cli/bin/kuake-real | grep -oE "^[a-z]{3,20}$" | sort -u | grep -E "^(list|user|move|delete|create|rename|share-save)$"
```

从输出中筛选实际支持的命令。例如某版本输出包含 `list`、`user`、`move`、`delete`，则这四个命令可用；若输出不含 `move`，则 `move` 会返回 `UNKNOWN_COMMAND`。

### 典型可用命令（需以实际探测为准）

| 命令 | 典型可用性 | 说明 |
|------|-----------|------|
| `user` | ✅ | 查询账号信息、会员状态、容量 |
| `list` | ✅ | 列出目录内容 |
| `share-save` | ✅ | 转存分享链接到网盘 |
| `move` | ⚠️ 版本依赖 | 移动文件/目录 |
| `delete` | ⚠️ 版本依赖 | 删除文件/目录 |

### 典型不可用命令

- `create` / `mkdir` — 创建目录
- `rename` — 重命名
- `share` — 生成分享链接
- `upload` — 上传本地文件
- `download` / `fetch` — 下载文件到本地

**注意**：`mv` 不是 `move` 的别名，调用 `kuake mv` 会返回 `UNKNOWN_COMMAND`。同理 `rm` 不是 `delete` 的别名。

## 验证方法

```bash
# 方法1：探测二进制中的命令名（推荐，不实际执行）
strings ~/.hermes/pan-cli/bin/kuake-real | grep -oE "^[a-z]{3,20}$" | sort -u | grep -E "^(list|user|move|delete|create|rename)$"

# 方法2：直接尝试调用（会实际执行）
kuake move /源 /目标
# → 若支持：返回移动成功/失败
# → 若不支持：{"success":false,"code":"UNKNOWN_COMMAND","message":"Unknown command: move"}
```

## 对整理工作的影响

1. **命令可用性不确定**：同一套 CLI 在不同时间/不同构建中支持的命令可能不同，必须先探测再调用
2. **无法自动归位**：若 `move` 不可用，转存后文件散落在多个分享者目录中，无法通过 CLI 合并
3. **无法重命名**：`rename` 通常不可用，分享者乱码目录无法通过 CLI 改成规范名称
4. **无法清理**：若 `delete` 不可用，多余目录和文件无法通过 CLI 删除
5. **只能扫描汇报**：用 `kuake list` 确认目录结构后，告知用户需要手动操作的内容

## 应对策略

### 策略A：先探测，再执行（推荐）

```bash
# 1. 探测
HAS_MOVE=$(strings ~/.hermes/pan-cli/bin/kuake-real | grep -oE "^[a-z]{3,20}$" | sort -u | grep -c "^move$")
HAS_DELETE=$(strings ~/.hermes/pan-cli/bin/kuake-real | grep -oE "^[a-z]{3,20}$" | sort -u | grep -c "^delete$")

# 2. 根据探测结果决定动作
if [ "$HAS_MOVE" -gt 0 ]; then
    kuake move "/源" "/目标/"
else
    echo "move 不可用，需手动整理"
fi
```

### 策略B：告知用户手动整理

用 `kuake list` 扫描后，直接告诉用户：
- 哪些目录有重复内容
- 哪个文件是目标文件
- 建议手动把 X 从 Y 移到 Z

### 策略C：通过浏览器操作

用 `browser_navigate` 打开夸克网页版，模拟点击完成移动/重命名/删除。但操作复杂，容易出错。

## 历史背景

此 CLI 是第三方实现的夸克网盘命令行工具，功能覆盖不完整且版本间差异大。相比百度 `BaiduPCS-Go` 和 115 `115cli`，夸克 CLI 的文件管理能力差距明显。关键教训：**不要凭直觉假设命令不可用，每次先探测**。

## 相关参考

- `pan-manager/SKILL.md` — 四盘能力矩阵和常见陷阱已更新
- `references/file-cleanup-policy.md` — 整理策略已标注夸克限制
