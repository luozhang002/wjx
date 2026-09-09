# 日常 Chrome 本地桥接扩展

这个 Manifest V3 扩展让 `sellersprite-keyword-agent` 在用户日常 Chrome 的专用标签页中操作卖家精灵，从而直接复用已有登录态。

安装时在 Chrome 打开 `chrome://extensions`，开启“开发者模式”，选择“加载已解压的扩展程序”，再选择当前目录。扩展会自动读取运行在 `http://127.0.0.1:8001` 的后端配置；角标显示 `ON` 代表桥接已连接。点击扩展图标可打开设置页并查看连接状态。

升级本目录代码后，请在 `chrome://extensions` 中点击该扩展的“重新加载”。普通网页刷新不会重新载入 Manifest V3 Service Worker；重载成功后，5174 页面会在连接状态中显示当前扩展版本。

权限边界：

- 只声明 `https://www.sellersprite.com/*` 页面权限。
- 只连接 `127.0.0.1:8001` 本机服务。
- 不使用 Cookie API，不读取、复制或导出登录凭证。
- 只控制扩展自己创建的自动化标签页。
- 后端 WebSocket 同时校验随机 Token 和扩展 Origin。
