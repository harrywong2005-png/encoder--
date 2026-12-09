import os
import re
import html
import smtplib
import datetime as dt
import urllib.parse
import urllib.request
from collections import Counter
from email.mime.text import MIMEText
from email.header import Header

import feedparser

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.126.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
MAIL_TO = os.getenv("MAIL_TO", "harrywong2005@126.com")

# ================= 搜索词与源配置 =================

# 1. 动态生成的 Google News RSS 查询词（包含你的特定词）
GOOGLE_NEWS_QUERIES = [
    "编码器", "旋转编码器", "绝对值编码器", "伺服电机", "运动控制", "机械臂",
    "encoder", "rotary encoder", "servo motor", "motion control", "robotics",
    "肉夹馍", "深圳ts"  # 恢复特定追踪词
]

# 2. 动态生成的 Bing 网页搜索查询词
BING_QUERIES = [
    "编码器 新品 发布",
    "伺服电机 运动控制 技术",
    "rotary encoder new product 2026",
    "servo drive launch",
    "industrial actuator motion control",
    "肉夹馍", 
    "深圳ts"
]

# 3. 你原有的固定 RSS 源保留
FEEDS = [
    "https://spectrum.ieee.org/feeds/topic/robotics.rss",
    "https://www.therobotreport.com/feed/",
    "https://www.controleng.com/feed/",
    "https://www.designworldonline.com/feed/",
    "https://www.eetimes.com/feed/",
    "https://www.edn.com/feed/",
    "https://www.automationworld.com/rss.xml",
    "https://rsshub.app/twitter/keyword/encoder%20OR%20servo",
]

# ================= 关键词配置 =================

ENCODER_KW = [
    "编码器", "旋转编码器", "绝对值编码器", "增量式编码器", "磁编码器", "光编码器",
    "光电编码器", "电容编码器", "电感编码器", "中空轴", "多圈", "单圈", "伺服编码器",
    "电机编码器", "位置传感器", "角度传感器", "旋变", "多摩川", "海德汉", "雷尼绍",
    "堡盟", "西克", "倍加福", "图尔克", "易福门", "库伯勒", "禹衡", "奥通", "瑞普",
    "汇川", "禾川", "埃斯顿", "鸣志", "雷赛", "步科", "纳芯微", "赛卓", "麦歌恩",
    "多维科技", "矽睿", "明皜", "伺服电机", "运动控制", "机械臂", 
    "肉夹馍", "深圳ts", # 恢复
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
    "肉夹馍", "深圳ts", # 恢复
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

# ================= 核心工具函数 =================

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

def extract_domain(url):
    try:
        return urllib.parse.urlparse(url).netloc.replace("www.", "")
    except:
        return "Web"

# ================= 第一步：处理 RSS 源 =================
items = []

def process_entry(title, summary, link, source_title, feed_url, default_pub=""):
    if not title or not link:
        return
    
    # 处理 Google News 的标题格式 "标题 - 来源"
    if "Google" in source_title and " - " in title:
        title_parts = title.rsplit(" - ", 1)
        title = title_parts[0].strip()
        real_source = title_parts[1].strip()
    else:
        real_source = extract_domain(link) if source_title == "Bing" else source_title

    summary = clean_html(summary)[:250]
    text = f"{title} {summary}"

    # 过滤逻辑：必须有硬件词汇（含肉夹馍等），且不是纯音视频/AI
    if not hit(text, HARDWARE_KW):
        return
    if is_audio_codec(text) or hit(text, VIDEO_CODEC_KW) or is_ai_model(text):
        return

    sc = score_item(title, summary)
    if sc <= 0:
        return

    items.append({
        "title": title,
        "link": link,
        "summary": summary,
        "source": real_source,
        "published": default_pub,
        "ts": dt.datetime.now(dt.timezone.utc).timestamp(),
        "score": sc,
        "cat": classify(title, summary),
    })

print("[START] Gathering RSS and Web Searches...")

# 1. 跑原有的静态 RSS
for feed_url in FEEDS:
    try:
        feed = feedparser.parse(feed_url)
        print(f"[FEED] {feed_url} -> {len(feed.entries)} entries")
        for e in feed.entries[:30]:
            pub = e.get("published", "") or e.get("updated", "")
            process_entry(e.get("title", ""), e.get("summary", ""), e.get("link", ""), feed.feed.get("title", feed_url), feed_url, pub)
    except Exception as ex:
        print(f"[FEED ERROR] {feed_url}: {ex}")

# 2. 动态跑 Google News RSS 搜索
for q in GOOGLE_NEWS_QUERIES:
    encoded_q = urllib.parse.quote(f"{q} when:7d")
    url = f"https://news.google.com/rss/search?q={encoded_q}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans"
    try:
        feed = feedparser.parse(url)
        print(f"[G-NEWS] {q} -> {len(feed.entries)} entries")
        for e in feed.entries[:15]:
            pub = e.get("published", "") or e.get("updated", "")
            process_entry(e.get("title", ""), e.get("summary", ""), e.get("link", ""), "Google News", url, pub)
    except Exception as ex:
        print(f"[G-NEWS ERROR] {q}: {ex}")

# 3. 爬取 Bing 网页搜索
def fetch_bing(q):
    url = f"https://www.bing.com/search?q={urllib.parse.quote(q)}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            html_content = response.read().decode('utf-8', errors='ignore')
            blocks = re.findall(r'<li class="b_algo".*?</li>', html_content, re.DOTALL)
            for block in blocks:
                title_match = re.search(r'<h2><a href="(.*?)"[^>]*>(.*?)</a></h2>', block)
                snippet_match = re.search(r'<p[^>]*>(.*?)</p>', block)
                if title_match:
                    link = title_match.group(1)
                    title = clean_html(title_match.group(2))
                    snippet = clean_html(snippet_match.group(1)) if snippet_match else ""
                    process_entry(title, snippet, link, "Bing 搜索", url)
    except Exception as ex:
        print(f"[BING ERROR] {q}: {ex}")

for q in BING_QUERIES:
    print(f"[BING] fetching: {q}")
    fetch_bing(q)

# ================= 第二步：去重与排序 =================

print(f"\n[SUMMARY] Total raw items = {len(items)}")

seen = set()
uniq = []
for it in sorted(items, key=lambda x: (x["score"], x["ts"]), reverse=True):
    key = re.sub(r'\W+', '', it["title"].lower())[:40]
    if key in seen:
        continue
    seen.add(key)
    uniq.append(it)

# 限制每个分类最大显示数量，保持 15 条，让内容看起来更多
cat_order = ["新品", "技术", "市场", "论文专利", "其他"]
grouped = {c: [] for c in cat_order}

for it in uniq:
    c = it["cat"] if it["cat"] in grouped else "其他"
    if len(grouped[c]) < 15:
        grouped[c].append(it)

# ================= 第三步：生成 HTML 邮件 =================

today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d")

parts = [
    f"<h2>工业与运动控制每日简报 {today}（全网聚合）</h2>",
    "<p style='color:#555;'>覆盖：编码器 / 伺服电机 / 运动控制 / 机器人 / 肉夹馍 / 深圳ts。</p>",
    "<hr>"
]

for c in cat_order:
    arr = grouped.get(c, [])
    if not arr:
        continue

    parts.append(f"<h3 style='color:#0056b3;'>{c} <span style='font-size:14px;color:#888;'>({len(arr)}条)</span></h3><ol>")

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
    parts.append("<p>今天没有抓到匹配条目，可能是源暂时不可用或关键词过窄。</p>")

parts.append("<hr><p style='color:#999;font-size:12px;'>由自动脚本生成。</p>")
html_body = "\n".join(parts)

if not SMTP_USER or not SMTP_PASS:
    raise SystemExit("缺少 SMTP_USER / SMTP_PASS")

msg = MIMEText(html_body, "html", "utf-8")
msg["Subject"] = Header(f"工业与运动控制简报 {today}｜全网聚合", "utf-8")
msg["From"] = SMTP_USER
msg["To"] = MAIL_TO

with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as server:
    server.login(SMTP_USER, SMTP_PASS)
    server.sendmail(SMTP_USER, [MAIL_TO], msg.as_string())

print("sent to", MAIL_TO)
