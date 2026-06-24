# spaCy 语言模型离线包（构建 Kokoro 镜像用）

`en_core_web_sm` **不在清华 PyPI** 上，只发布在 GitHub Releases。  
服务器构建时若访问 GitHub 超时，会安装失败。

**做法**：把 wheel 放在本目录，由 `Dockerfile.kokoro` 在镜像内 `pip install`（无需外网）。

首次缺失时在本机（能访问 GitHub 或 ghfast 的机器）执行：

```powershell
.\scripts\fetch-spacy-wheel.ps1
```

或 Linux：

```bash
bash scripts/fetch-spacy-wheel.sh
```

`sync-deploy.ps1` 打包前会自动检查并尝试下载。
