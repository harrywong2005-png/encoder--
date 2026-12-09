import os
import re
import html
import smtplib
import datetime as dt
from collections import Counter
from email.mime.text import MIMEText
from email.header import Header

import feedparser
# 使用 duckduckgo-search 替代 webless，更轻量稳定
from duckduckgo_search import DDGS

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.126.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
MAIL_TO = os.getenv("MAIL_TO", "harrywong2005@126.com")

# —— 原有静态 RSS 源保留 ——
FEEDS = [
    "https://news.google.com/rss/search?q=%E7%BC%96%E7%A0%81%E5%99%A8+OR+%E4%BC%BA%E6%9C%8D%E7%94%B5%E6%9C%BA+OR+%E8%BF%90%E5%8A%A8%E6%8E%A7%E5%88%B6+when:7d&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
    "https://news.google.com/rss/search?q=encoder+OR+servo+OR+actuator+when:7d&hl=en-US&gl=US&ceid=US:en",
    "https://spectrum.ieee.org/feeds/topic/robotics.rss",
    "https://www.therobotreport.com/feed/",
    "https://www.controleng.com/feed/",
    "https://www.designworldonline.com/feed/",
    "https://www.eetimes.com/feed/",
    "https://www.edn.com/feed/",
    "https://www.automationworld.com/rss.xml",
    "https://rsshub.app/twitter/keyword/encoder%20OR%20servo",
    "https://news.google.com/rss/search?q=%E8%82%89%E5%A4%B9%E9%A6%8D+when:7d&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
    "https://news.google.com/rss/search?q=%E6%B7%B1%E5%9C%B3ts+when:7d&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
    "https://rsshub.app/twitter/keyword/%E8%82%89%E5%A4%B9%E9%A6%8D",
    "https://rsshub.app/twitter/keyword/%E6%B7%B1%E5%9C%B3ts",
]

# —— 全网搜索查询词 ——
SEARCH_QUERIES = [
    "编码器 新品 发布",
    "旋转编码器 2026",
    "伺服电机 编码器 上市",
    "磁编码器 技术方案",
    "rotary encoder new product launch",
    "servo encoder 2026",
    "position sensor encoder release",
    "肉夹馍",
    "深圳ts",
]

ENCODER_KW = [
    "编码器", "旋转编码器", "绝对值编码器", "增量式编码器", "磁编码器", "光编码器",
    "光电编码器", "电容编码器", "电感编码器", "中空轴", "多圈", "单圈", "伺服编码器",
    "电机编码器", "位置传感器", "角度传感器", "旋变", "多摩川", "海德汉", "雷尼绍",
    "堡盟", "西克", "倍加福", "图尔克", "易福门", "库伯勒", "禹衡", "奥通", "瑞普",
    "汇川", "禾川", "埃斯顿", "鸣志", "雷赛", "步科", "纳芯微", "赛卓", "麦歌恩",
    "多维科技", "矽睿", "明皜", "伺服电机", "运动控制", "机械臂", "肉夹馍", "深圳ts",
    "encoder", "rotary encoder", "absolute encoder", "incremental encoder",
    "magnetic encoder", "optical encoder", "capacitive encoder", "inductive encoder",
    "hollow shaft", "multi-turn", "single-turn", "servo encoder", "motor encoder",
    "position sensor", "angle sensor", "resolver", "biss", "endat", "hiperface",
    "ssi", "tamagawa", "heidenhain", "renishaw", "baumer", "sick",
    "pepperl+fuchs", "turck", "ifm", "posital", "fraba", "kubler", "siko",
    "tr electronic", "leine linde", "lenord+bauer", "wachendorff", "hengstler",
    "dynapar", "encoder products", "us digital", "cui devices", "broadcom",
    "ic-haus", "netzer", "zettlex", "celera motion", "gurley", "servo motor",
    "servo drive", "stepper motor", "motion control", "actuator"
]

AUDIO_CODEC_KW = [
    "audio encoder", "audio encoders", "audio encoding", "audio codec",
    "speech encoder", "speech encoders", "speech recognition",
    "voice encoder", "voice codec",
    "音频编码器", "音频编码", "语音编码器", "语音编码", "语音识别", "音频编解码",
    "mp3", "aac", "opus", "flac", "vorbis", "codec",
]

VIDEO_CODEC_KW = [
    "video encoder", "video encoders", "video encoding", "video codec",
    "hevc", "h.264", "h.265", "av1", "视频编码器", "视频编码",
]

AI_MODEL_KW = [
    "causal-encoder-decoder", "causal encoder decoder",
    "encoder-decoder", "encoder decoder", "encdec",
    "transformer", "attention", "self-attention",
    "llm", "大模型", "大语言模型", "语言模型", "生成式",
    "token", "tokens", "embedding", "fine-tune", "fine tuning",
    "模型架构", "神经网络", "深度学习", "neural network",
    "hbm", "显存", "参数量", "激活量", "稀疏激活",
    "gpt", "bert", "llama", "qwen", "gemini", "claude",
]

HARDWARE_KW = [
    "旋转", "绝对值", "增量", "磁", "光电", "霍尔", "轴", "转速", "角度",
    "位置", "伺服", "电机", "运动控制", "机械臂", "传感器", "分辨率", "精度",
    "肉夹馍", "深圳ts",
    "rotary", "absolute", "incremental", "magnetic", "optical", "hall",
    "shaft", "speed", "angle", "position", "servo", "motor",
    "motion control", "robot", "sensor", "resolution", "accuracy",
]

NEW_KW = [
    "新品", "发布", "推出", "上市", "量产", "新一代", "全新", "升级", "首发",
    "亮相", "问世", "面世", "开售", "发售", "投产", "下线", "交付", "新系列",
    "新产品", "新型", "新方案", "新平台",
    "launch", "launches", "launched", "new", "introduces", "introduced",
    "unveils", "unveiled", "release", "released", "product", "series",
    "next-gen", "next generation", "debuts", "available", "sampling",
    "mass production",
]

TECH_KW = [
    "技术", "原理", "方案", "设计", "算法", "精度", "分辨率", "抗干扰",
    "可靠性", "校准", "补偿", "technology", "design", "algorithm",
    "accuracy", "resolution", "calibration",
]

MARKET_KW = [
    "市场", "融资", "收购", "并购", "财报", "营收", "出货", "份额", "趋势",
    "预测", "报告", "market", "funding", "acquisition", "merger", "revenue",
    "shipment", "forecast", "report",
]

PAPER_KW = [
    "论文", "研究", "专利", "学术", "期刊", "ieee", "arxiv", "白皮书",
    "paper", "patent", "study", "research", "journal", "conference",
]


def hit(text, kws):
    t = text.lower()
    return any(k.lower() in t for k in kws)


def is_audio_codec(text):
    t = text.lower()
    if hit(t, AUDIO_CODEC_KW):
        return True
    has_audio = any(w in t for w in ["audio", "speech", "voice", "音频", "语音", "声音"])
    has_enc = any(w in t for w in ["encoder", "encoders", "encoding", "编码器", "编码"])
    return has_audio and has_enc


def is_ai_model(text):
    return hit(text, AI_MODEL_KW)


def score_item(title, summary):
    text = f"{title} {summary}"
    s = 0
    if hit(title, NEW_KW):
        s += 12
    elif hit(summary, NEW_KW):
        s += 6
    if hit(title, ENCODER_KW):
        s += 8
    elif hit(summary, ENCODER_KW):
        s += 4
    if hit(text, PAPER_KW):
        s += 2
    if hit(text, MARKET_KW):
        s += 1
    return s


def classify(title, summary):
    text = f"{title} {summary}"
    if hit(text, NEW_KW):
        return "新品"
    if hit(text, PAPER_KW):
        return "论文专利"
    if hit(text, MARKET_KW):
        return "市场"
    if hit(text, TECH_KW):
        return "技术"
    return "其他"


def clean_html(raw_html):
    if not raw_html:
        return ""
    cleanr = re.compile('<.*?>')
    cleantext = re.sub(cleanr, '', raw_html)
    cleantext = html.unescape(cleantext)
    cleantext = cleantext.replace('\xa0', ' ')
    return cleantext.strip()


def source_label(feed_url, fallback):
    u = feed_url.lower()
    if "rsshub" in u or "twitter" in u or "x.com" in u:
        return "Twitter/RSSHub"
    return fallback


items = []

# —— 第一步：原有 RSS 抓取（不变）——
for feed_url in FEEDS:
    is_twitter = ("rsshub" in feed_url.lower()) or ("twitter" in feed_url.lower())
    try:
        feed = feedparser.parse(feed_url)
        source_title = feed.feed.get("title", feed_url)

        print(f"[FEED] {feed_url}")
        print(f"       entries={len(feed.entries)} bozo={feed.bozo} "
              f"status={feed.get('status')} source_title={source_title!r}")

        for e in feed.entries[:30]:
            raw_title = e.get("title", "")
            raw_summary = e.get("summary", "") or e.get("description", "")
            link = e.get("link", "")

            if is_twitter:
                print("  [TW] raw:", (raw_title or "")[:80])

            if "Google" in source_title and " - " in raw_title:
                title_parts = raw_title.rsplit(" - ", 1)
                title = title_parts[0].strip()
                real_source = title_parts[1].strip()
            else:
                title = raw_title.strip()
                real_source = source_title

            summary = clean_html(raw_summary)[:250]

            if not link or not title:
                continue

            text = f"{title} {summary}"
            if not hit(text, ENCODER_KW):
                if is_twitter:
                    print("  [TW] SKIP(no-encoder-kw):", title[:80])
                continue

            if is_audio_codec(text) or hit(text, VIDEO_CODEC_KW) or is_ai_model(text):
                print("FILTERED(audio/video/ai):", title)
                continue

            if not hit(text, HARDWARE_KW):
                print("FILTERED(no-hw):", title)
                continue

            sc = score_item(title, summary)
            if sc <= 0:
                if is_twitter:
                    print("  [TW] SKIP(score<=0):", title[:80])
                continue

            published = e.get("published", "") or e.get("updated", "")
            ts = 0
            if getattr(e, "published_parsed", None):
                ts = dt.datetime(*e.published_parsed[:6], tzinfo=dt.timezone.utc).timestamp()
            elif getattr(e, "updated_parsed", None):
                ts = dt.datetime(*e.updated_parsed[:6], tzinfo=dt.timezone.utc).timestamp()

            final_source = source_label(feed_url, real_source)

            items.append({
                "title": title,
                "link": link,
                "summary": summary,
                "source": final_source,
                "published": published,
                "ts": ts,
                "score": sc,
                "cat": classify(title, summary),
            })

            if is_twitter:
                print("  [TW] KEPT:", title[:80], "| cat=", classify(title, summary), "| score=", sc)

    except Exception as ex:
        print("feed error:", feed_url, ex)

# —— 第二步：全网搜索（新增）——
print("\n[WEB SEARCH] starting...")

try:
    with DDGS() as ddgs:
        for q in SEARCH_QUERIES:
            try:
                # 获取搜索结果
                results = list(ddgs.text(q, max_results=10))
                print(f"[SEARCH] query={q!r} hits={len(results)}")

                for hit_obj in results:
                    title = (hit_obj.get("title") or "").strip()
                    snippet = (hit_obj.get("body") or "").strip()
                    link = (hit_obj.get("href") or "").strip()

                    if not title or not link:
                        continue

                    summary = clean_html(snippet)[:250]
                    text = f"{title} {summary}"

                    if not hit(text, ENCODER_KW):
                        continue

                    if is_audio_codec(text) or hit(text, VIDEO_CODEC_KW) or is_ai_model(text):
                        print("  [WEB] FILTERED(audio/video/ai):", title[:80])
                        continue

                    if not hit(text, HARDWARE_KW):
                        print("  [WEB] FILTERED(no-hw):", title[:80])
                        continue

                    sc = score_item(title, summary)
                    if sc <= 0:
                        continue

                    items.append({
                        "title": title,
                        "link": link,
                        "summary": summary,
                        "source": f"全网搜索({q})",
                        "published": "",
                        "ts": dt.datetime.now(dt.timezone.utc).timestamp(),
                        "score": sc,
                        "cat": classify(title, summary),
                    })

                    print("  [WEB] KEPT:", title[:80], "| cat=", classify(title, summary), "| score=", sc)

            except Exception as ex:
                print("[SEARCH] query error:", q, ex)

except Exception as e:
    print("[SEARCH] DDGS init error:", e)

# —— 以下逻辑完全不变 ——
print("\n[SUMMARY] items by source:")
for src, cnt in Counter(it["source"] for it in items).most_common():
    print(f"  {src}: {cnt}")
print(f"[SUMMARY] total items = {len(items)}\n")

seen = set()
uniq = []

for it in sorted(items, key=lambda x: (x["score"], x["ts"]), reverse=True):
    key = re.sub(r'\W+', '', it["title"].lower())[:40]
    if key in seen:
        continue
    seen.add(key)
    uniq.append(it)

cat_order = ["新品", "技术", "市场", "论文专利", "其他"]
grouped = {c: [] for c in cat_order}

for it in uniq:
    c = it["cat"] if it["cat"] in grouped else "其他"
    if len(grouped[c]) < 8:
        grouped[c].append(it)

today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d")

parts = [
    f"<h2>编码器每日简报 {today}（全网搜·新品优先）</h2>",
    "<p style='color:#555;'>覆盖：编码器 / 旋转编码器 / 绝对值 / 磁/光/电容/电感 / 伺服电机编码器 / "
    "位置角度传感器 / 运动控制 / 机器人 / 伺服。</p >",
    "<hr>"
]

for c in cat_order:
    arr = grouped.get(c, [])
    if not arr:
        continue

    parts.append(f"<h3 style='color:#0056b3;'>{c}</h3><ol>")

    for it in arr:
        title = html.escape(it["title"])
        summary = html.escape(it["summary"])
        source = html.escape(it["source"])
        pub = html.escape(it["published"])
        link = it["link"]

        parts.append(
            f'<li style="margin-bottom:12px;">'
            f'<a href="{link}" target="_blank" style="font-weight:bold;text-decoration:none;color:#333;">{title}</a>'
            f'<br><small style="color:#888;">{source} | {pub}</small>'
            f'<br><span style="color:#444;">{summary}</span>'
            f'</li>'
        )

    parts.append("</ol>")

if not any(grouped.values()):
    parts.append("<p>今天没有抓到匹配条目，可能是源暂时不可用或关键词过窄。</p >")

parts.append("<hr><p style='color:#999;font-size:12px;'>由自动脚本生成。</p >")
html_body = "\n".join(parts)

if not SMTP_USER or not SMTP_PASS:
    raise SystemExit("缺少 SMTP_USER / SMTP_PASS")

msg = MIMEText(html_body, "html", "utf-8")
msg["Subject"] = Header(f"编码器每日简报 {today}｜全网搜·新品优先", "utf-8")
msg["From"] = SMTP_USER
msg["To"] = MAIL_TO

with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as server:
    server.login(SMTP_USER, SMTP_PASS)
    server.sendmail(SMTP_USER, [MAIL_TO], msg.as_string())

print("sent to", MAIL_TO)
