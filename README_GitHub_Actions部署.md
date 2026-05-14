# GitHub Actions 定时运行说明

这个项目已配置为每天北京时间 23:00 自动运行 `爬取价格.py`。

## 使用步骤

1. 在 GitHub 新建一个仓库。
2. 把本文件夹里的代码推送到该仓库。
3. 打开仓库页面，进入 `Actions`。
4. 选择 `Daily price crawl`。
5. 点击 `Run workflow` 可以手动测试一次。
6. 每次运行结束后，在该次 workflow 的 `Artifacts` 里下载 `price-crawl-...`，里面包含生成的 Excel 和错误截图。

## 已做的部署适配

- Playwright 已改为 `headless=True`，适合 GitHub Actions 的 Linux 环境。
- 生成的 Excel 会保存到 `outputs/`。
- workflow 会上传 `outputs/` 作为 artifact，保留 30 天。

## 定时时间

当前配置：

```yaml
cron: "0 15 * * *"
```

GitHub Actions 的 cron 使用 UTC 时间，`15:00 UTC` 对应北京时间 `23:00`。

如果要改为北京时间上午 9 点运行，应改成：

```yaml
cron: "0 1 * * *"
```
