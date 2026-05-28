# Host-First Pan CLI 边界

## 运行优先级

宿主机是第一优先级。日常操作默认使用：

```text
~/.hermes/pan-cli/
```

Docker 镜像运行目录：

```text
${HERMES_HOME:-$HOME/.hermes}/pan-cli/
```

二者不要混用。Docker 文件可以作为打包来源或新机器验收材料，但不能反向污染宿主机主流程。

## 宿主机期望布局

```text
~/.hermes/pan-cli/
├── bin/
│   ├── kuake
│   ├── kuake-real
│   ├── BaiduPCS-Go
│   ├── ppcli
│   └── ppcli-real
├── quark-config/
├── baidu-config/
├── pikpak-config/
└── playwright-browsers/
```

## 关键路径

| 项 | 宿主机路径 | 说明 |
|----|------------|------|
| 夸克 wrapper | `~/.hermes/pan-cli/bin/kuake` | 直接调用它，不调用 `kuake-real` |
| 夸克配置 | `~/.hermes/pan-cli/quark-config/` | `.env`、`cookies.json`、二维码 |
| 百度 CLI | `~/.hermes/pan-cli/bin/BaiduPCS-Go` | 配置不在 pan-cli 下 |
| 百度配置 | `~/.config/BaiduPCS-Go/pcs_config.json` | BaiduPCS-Go 默认路径 |
| PikPak wrapper | `~/.hermes/pan-cli/bin/ppcli` | 大陆环境自动代理 |
| 登录脚本 | `~/.hermes/skills/pan-manager/scripts/` | Python QR 脚本来源 |

## Docker 专用材料

Docker 新机器打包材料在：

```text
~/.hermes/hermes-agent/docker/pan-cli/
```

这些文件可用于镜像构建或新机器迁移参考，但宿主机不应默认 symlink Docker wrapper。若临时借用，必须确认路径不会指向 `${HERMES_HOME:-$HOME/.hermes}`。

## 检查命令

```bash
export PATH="$HOME/.hermes/pan-cli/bin:$PATH"
which kuake
which BaiduPCS-Go
which ppcli
kuake user
BaiduPCS-Go who
ppcli account info -F json
```

## 禁止事项

- 不要把 `${HERMES_HOME:-$HOME/.hermes}` 写进宿主机技能主流程。
- 不要用 `kuake-real` 绕过 wrapper。
- 不要默认创建 Docker symlink 到宿主机 `bin/`。
- 不要把 Docker 登录入口改写回 `SKILL.md` 主流程。
