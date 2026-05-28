# 网盘系统状态审计清单

一键检查所有网盘的登录状态、凭证存在性和基础功能可用性。

## 快速审计命令

```bash
export PATH="$HOME/.hermes/pan-cli/bin:$PATH"

echo "===== 网盘登录状态检查 ====="

echo "🟣 百度网盘:"
BaiduPCS-Go who 2>&1 | head -3
BaiduPCS-Go ls / 2>&1 | head -3

echo "🔵 夸克网盘:"
kuake user 2>&1 | head -5

echo "🟠 PikPak:"
~/.hermes/pan-cli-venv-py312/bin/python3 \
  ~/.hermes/skills/pan-login-manager/scripts/pikpak.py user 2>&1 | head -5

echo "🟡 115网盘:"
~/.hermes/pan-cli-venv-py312/bin/python3 \
  ~/.hermes/skills/pan-login-manager/scripts/pan115.py ls / 2>&1 | head -5

echo "===== 配置文件检查 ====="
echo "百度: $(ls ~/.config/BaiduPCS-Go/ 2>/dev/null | wc -l) 文件"
echo "夸克: $(ls ~/.hermes/pan-cli/quark-config/ 2>/dev/null | wc -l) 文件"
echo "PikPak: $(ls ~/.hermes/pan-cli/pikpak-config/ 2>/dev/null | wc -l) 文件"
echo "115: $(ls ~/.hermes/pan-cli/115-config/ 2>/dev/null | wc -l) 文件"
```

## 各网盘健康判断标准

| 网盘 | 登录成功标志 | 常见失败原因 |
|------|-------------|-------------|
| 百度 | `who` 返回有效 uid > 0 且 `ls /` 能列出文件 | 扫码过期、凭证被清除 |
| 夸克 | `user` 返回 success=true 的用户信息 | Cookie 过期、配置文件缺失 |
| PikPak | `user` 返回用户信息 JSON | 未登录、凭证文件缺失 |
| 115 | `ls /` 能列出目录内容 | 未登录、py115 库未安装 |

## 已知缺口 (2026-05-15 审计结果)

- **115 网盘脚本**: `pan115.py` 中 `info/download/upload/mkdir/delete/transfer` 均为"待实现"状态，仅 `login` 和 `ls` 有框架代码
- **夸克登录**: `quark_login_playwright.py` 提供浏览器自动化提取 Cookie，但需手动运行
- **全平台未登录**: 首次部署后所有网盘均需重新登录

## 与 films-search 的集成缺口

films-search 能提取网盘链接（SeedHub→夸克/百度，LIBVIO→百度），但当前架构是"输出链接给用户"，没有自动转存管道。打通需要：

1. 至少一个网盘登录成功
2. 桥接脚本：接收 films-search 输出的 pan 链接 → 调用对应 CLI 转存
3. 目录整理规则：按类型/年份/画质自动归档
