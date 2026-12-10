# OmniDownloader 组件仓库

OmniDownloader 桌面客户端（WinUI 3）的**组件市场**官方索引仓库。客户端在
「设置 → 引擎、硬件与更新 → 核心与扩展组件清单 → 添加组件 → 在线获取」中读取本仓库的
[`registry.json`](registry.json)，展示可安装的解析/媒体扩展组件。

## 目录

| 路径 | 说明 |
| --- | --- |
| `registry.json` | 组件清单索引（协议 v1），客户端唯一拉取入口 |
| `scripts/validate_registry.py` | 清单校验脚本（本地与 CI 共用） |
| `.github/workflows/validate-registry.yml` | PR / Push 自动校验 |

## registry.json 协议 v1

```json
{
  "schemaVersion": 1,
  "repoId": "omni-official",
  "repoName": "官方组件仓库",
  "description": "……",
  "updatedAt": "2026-12-10T00:00:00Z",
  "components": [
    {
      "id": "ffmpeg-win-x64",
      "name": "FFmpeg 媒体处理核心",
      "description": "……",
      "kind": "binary",
      "version": "7.1.0",
      "minAppVersion": "1.7.65",
      "arch": "win-x64",
      "glyph": "\uE714",
      "iconUrl": "",
      "entryPoint": "ffmpeg.exe",
      "sizeBytes": 0,
      "sha256": "",
      "urls": [],
      "status": "unpublished",
      "statusNote": "……"
    }
  ]
}
```

字段约定：

- `kind`：`binary` / `python` / `extension` / `asset`
- `status`：`available`（可下载）或 `unpublished`（占位，不触发下载）
- `available` 项**必须**提供至少一个 `https://` 地址与 64 位十六进制 `sha256`，客户端强制校验后才安装；
- `unpublished` 项必须保持 `urls: []`、`sha256: ""`、`sizeBytes: 0`，避免出现虚假下载失败；
- `entryPoint` 为包内入口相对路径（`.zip` 包解压后据此定位）；
- `minAppVersion` 形如 `1.7.65`，低于该版本的客户端不会展示该组件。

## 提交规范

1. Fork 本仓库并新建分支；
2. 修改 `registry.json`（新增组件或更新版本），本地运行：

   ```bash
   python scripts/validate_registry.py registry.json
   ```

3. 若为 `available` 组件，请先把安装包上传到本仓库的 GitHub Release，并把 Release 资产的
   `browser_download_url` 与对应 SHA-256 写入 `urls[]` / `sha256`；
4. 提交 PR，CI 会自动运行校验脚本，通过后方可合并。

## 接入自定义组件仓库

任何实现相同协议的仓库都可以在客户端中作为自定义源添加：

- 输入 `owner/repo` → 客户端自动转换为
  `https://raw.githubusercontent.com/owner/repo/main/registry.json`（`main` 404 时回退 `master`）；
- 输入 `https://github.com/owner/repo` → 同上转换；
- 也可以直接填写 `https://.../registry.json` 完整地址（仅允许 `https://`，本地调试可使用
  `http://localhost` / `http://127.0.0.1`）。

来自非官方仓库的组件在获取前会由客户端内联提示确认，安装包仍会强制校验 `sha256`。
