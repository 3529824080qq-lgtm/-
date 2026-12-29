#!/usr/bin/env python3
"""免费大模型 API 统一调用：翻译 / 文案 / 转字幕。

密钥只从环境变量读（GitHub Secrets / 本地环境），绝不写进代码。
- GEMINI_API_KEY：翻译+文案主力（Gemini Flash-Lite）
- GROQ_API_KEY：转字幕主力（Whisper），也可做文案备份
- ZHIPU_API_KEY / SILICONFLOW_API_KEY：国内备份（可选）
"""
import os
import sys
import json
import urllib.request

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
GROQ_CHAT_MODEL = os.environ.get("GROQ_CHAT_MODEL", "openai/gpt-oss-120b")
GROQ_WHISPER_MODEL = os.environ.get("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo")


def _post(url, payload, headers):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(resp.read().decode())


def gemini_chat(prompt):
    key = os.environ["GEMINI_API_KEY"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    data = _post(url, {"contents": [{"parts": [{"text": prompt}]}]}, {"x-goog-api-key": key})
    return data["candidates"][0]["content"]["parts"][0]["text"]


def groq_chat(prompt):
    key = os.environ["GROQ_API_KEY"]
    data = _post(
        "https://api.groq.com/openai/v1/chat/completions",
        {"model": GROQ_CHAT_MODEL, "messages": [{"role": "user", "content": prompt}]},
        {"Authorization": f"Bearer {key}"},
    )
    return data["choices"][0]["message"]["content"]


def zhipu_chat(prompt):
    key = os.environ["ZHIPU_API_KEY"]
    data = _post(
        "https://open.bigmodel.cn/api/paas/v4/chat/completions",
        {"model": os.environ.get("ZHIPU_MODEL", "glm-4.7-flash"),
         "messages": [{"role": "user", "content": prompt}]},
        {"Authorization": f"Bearer {key}"},
    )
    return data["choices"][0]["message"]["content"]


def chat(prompt):
    """优先智谱（已实测），失败或无 Key 时降级 Gemini / Groq。"""
    errors = []
    for name, fn in [("ZHIPU_API_KEY", zhipu_chat), ("GEMINI_API_KEY", gemini_chat), ("GROQ_API_KEY", groq_chat)]:
        if os.environ.get(name):
            try:
                return fn(prompt)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{name}: {e}")
    raise SystemExit("没有可用的 API Key（ZHIPU_API_KEY / GEMINI_API_KEY / GROQ_API_KEY）" + ("; ".join(errors)))


def translate(text, target="中文"):
    return chat(f"把下面内容翻译成{target}，只输出译文，不要解释：\n\n{text}")


def copywriting(topic, style="小红书种草风"):
    return chat(f"用{style}写一篇文案，主题：{topic}。要求：标题吸睛、分段清晰、带3-5个话题标签。")


def transcribe(audio_path):
    """Groq Whisper 转字幕，输出带时间戳的 SRT 文本。单文件需 <=25MB。"""
    key = os.environ["GROQ_API_KEY"]
    boundary = "----museboundary"
    with open(audio_path, "rb") as f:
        audio = f.read()
    parts = []
    for name, value in [("model", GROQ_WHISPER_MODEL), ("response_format", "srt"), ("language", "zh")]:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode())
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{os.path.basename(audio_path)}\"\r\n"
        "Content-Type: application/octet-stream\r\n\r\n".encode() + audio + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/audio/transcriptions",
        data=b"".join(parts),
        headers={"Authorization": f"Bearer {key}", "Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        return resp.read().decode()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    arg = " ".join(sys.argv[2:])
    if cmd == "translate":
        print(translate(arg))
    elif cmd == "copy":
        print(copywriting(arg))
    elif cmd == "transcribe":
        print(transcribe(arg))
    elif cmd == "test":
        print(chat("用一句话介绍你自己，并把这句话翻译成英文。"))
    else:
        sys.exit("用法: llm.py translate|copy|transcribe|test <内容或音频路径>")
