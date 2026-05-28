# 夸克网盘扫码登录 API

2026-05-17 探针 pan.quark.cn 登录页时从 Network 请求中提取。

## API 端点

### 1. 获取扫码 Token
```
GET https://uop.quark.cn/cas/ajax/getTokenForQrcodeLogin?client_id=532&v=1.2&request_id=<uuid>
```

响应：
```json
{"status": 2000000, "message": "ok", "data": {"members": {"token": "sta2d6..."}}}
```

### 2. 轮询扫码结果
```
GET https://uop.quark.cn/cas/ajax/getServiceTicketByQrcodeToken?client_id=532&v=1.2&request_id=<uuid>&token=<token>
```

未扫码：
```json
{"status": 50004001, "message": "Query result is empty"}
```

扫码成功（推测）：返回 status=2000000，携带 service ticket，浏览器自动设置 __pus + __puus Cookie。

## 当前实现

`scripts/quark_login_qr.py` 选择了更简单的方案：
- Playwright headless 打开 pan.quark.cn
- 截取页面上的二维码 canvas → 保存为 PNG
- 轮询 context.cookies() 检测 __pus + __puus
- 不直接调 API，让浏览器自然处理登录流程

优点：不需要逆向 API 响应格式、Cookie 设置逻辑；缺点：依赖 Playwright。

如果 Playwright 不可用或需要更轻量方案，可以用上述 API 端点 + `qrencode` 终端生成二维码 + curl 轮询实现纯 API 方案。
