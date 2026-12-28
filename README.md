# muse-scripts

Muse 自动化脚本仓库：翻译、转字幕、写文案等重复活跑在 GitHub Actions 免费额度上。

- `scripts/llm.py`：统一调用免费大模型 API（Gemini 翻译/文案、Groq Whisper 转字幕）
- `.github/workflows/llm-jobs.yml`：手动触发任务 + 每周保活自检
- 密钥只存 GitHub Secrets：`GEMINI_API_KEY`、`GROQ_API_KEY`（可选 `ZHIPU_API_KEY`、`SILICONFLOW_API_KEY`）
