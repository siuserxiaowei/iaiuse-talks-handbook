#!/usr/bin/env python3
"""Static site generator for IAIUSE Multi-Model Knowledge Handbook."""
import csv
import html
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHAPTERS_DIR = ROOT / "chapters"
DATA_DIR = ROOT / "data"


def inline_md(text: str) -> str:
    # Escape HTML first, then restore intentional <br> tags
    text = text.replace("<br>", "___BR___").replace("<br/>", "___BR___")
    t = html.escape(text)
    # Inline code first (protect content inside backticks)
    code_stash = []
    def stash_code(m):
        code_stash.append(f"<code>{m.group(1)}</code>")
        return f"___CODE_{len(code_stash)-1}___"
    t = re.sub(r"`([^`]+)`", stash_code, t)
    # Links [label](url)
    t = re.sub(
        r"\[([^\]]+)\]\((https?://[^\s)]+|#[^\s)]+)\)",
        lambda m: f'<a href="{m.group(2)}"' + (' target="_blank" rel="noopener"' if m.group(2).startswith('http') else '') + f'>{m.group(1)}</a>',
        t,
    )
    # Auto-link bare https URLs not already inside href=""
    t = re.sub(
        r'(?<!href=")(?<!">)(https?://[^\s<>"\')]+)',
        r'<a href="\1" target="_blank" rel="noopener">\1</a>',
        t,
    )
    # Bold & italic
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", t)
    for i, c in enumerate(code_stash):
        t = t.replace(f"___CODE_{i}___", c)
    t = t.replace("___BR___", "<br>")
    return t


def md_to_html(md_text: str, prefix: str = "sec"):
    lines = md_text.splitlines()
    out = []
    headings = []
    i = 0
    n = len(lines)
    h_idx = 0

    def is_table_sep(line: str) -> bool:
        s = line.strip()
        return bool(s) and "|" in s and bool(re.match(r"^\|?[\s:\-|]+\|?$", s)) and "-" in s

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            code_esc = html.escape("\n".join(code_lines))
            out.append(
                f'<div class="code-block"><button class="code-copy" type="button">复制</button>'
                f'<pre><code class="lang-{html.escape(lang)}">{code_esc}</code></pre></div>'
            )
            continue

        # HR
        if re.match(r"^[-*_]{3,}$", stripped):
            out.append("<hr>")
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,4})\s+(.*)$", line)
        if hm:
            lvl = len(hm.group(1))
            raw_title = hm.group(2).strip()
            h_idx += 1
            hid = f"{prefix}-h{h_idx}"
            out.append(f'<h{lvl} id="{hid}">{inline_md(raw_title)}</h{lvl}>')
            if lvl in (2, 3):
                clean_t = re.sub(r"`|\*\*|\[([^\]]+)\]\([^)]+\)", lambda m: m.group(1) if m.group(1) else "", raw_title)
                headings.append((lvl, hid, clean_t))
            i += 1
            continue

        # Table
        if "|" in line and i + 1 < n and is_table_sep(lines[i + 1]):
            def split_row(r):
                r = r.strip()
                if r.startswith("|"): r = r[1:]
                if r.endswith("|"): r = r[:-1]
                return [c.strip() for c in r.split("|")]
            headers = split_row(line)
            i += 2
            rows = []
            while i < n and "|" in lines[i] and lines[i].strip():
                rows.append(split_row(lines[i]))
                i += 1
            tbl = ['<div class="table-wrap"><table><thead><tr>']
            for hcell in headers:
                tbl.append(f"<th>{inline_md(hcell)}</th>")
            tbl.append("</tr></thead><tbody>")
            for row in rows:
                tbl.append("<tr>")
                for ci in range(len(headers)):
                    val = row[ci] if ci < len(row) else ""
                    tbl.append(f"<td>{inline_md(val)}</td>")
                tbl.append("</tr>")
            tbl.append("</tbody></table></div>")
            out.append("".join(tbl))
            continue

        # Blockquote
        if stripped.startswith(">"):
            bq_lines = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            bq_html = "<br>".join(inline_md(x) for x in bq_lines if x)
            out.append(f"<blockquote><p>{bq_html}</p></blockquote>")
            continue

        # Unordered list
        if re.match(r"^\s*[-*+]\s+", line):
            items = []
            while i < n and re.match(r"^\s*[-*+]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*+]\s+", "", lines[i]).strip())
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline_md(it)}</li>" for it in items) + "</ul>")
            continue

        # Ordered list
        if re.match(r"^\s*\d+\.\s+", line):
            items = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+\.\s+", "", lines[i]).strip())
                i += 1
            out.append("<ol>" + "".join(f"<li>{inline_md(it)}</li>" for it in items) + "</ol>")
            continue

        # Paragraph
        p_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if not nxt or nxt.startswith("#") or nxt.startswith("```") or nxt.startswith(">") or re.match(r"^[-*+]\s+", nxt) or re.match(r"^\d+\.\s+", nxt) or re.match(r"^[-*_]{3,}$", nxt):
                break
            if "|" in lines[i] and i + 1 < n and is_table_sep(lines[i + 1]):
                break
            p_lines.append(nxt)
            i += 1
        out.append(f"<p>{inline_md(' '.join(p_lines))}</p>")

    return "\n".join(out), headings


def parse_33_slides(md_text: str):
    chunks = re.split(r"^##\s+Slide\s+(\d+)[｜|](.*)$", md_text, flags=re.M)
    slides = []
    # chunks = [preamble, num1, rest1, body1, num2, rest2, body2, ...]
    for idx in range(1, len(chunks), 3):
        num = int(chunks[idx])
        header_rest = chunks[idx + 1].strip()
        body = chunks[idx + 2].strip()
        if num == 1:
            part_key, part_label = "cover", "封面"
        elif 2 <= num <= 11:
            part_key, part_label = "p1", "Part 1 · 看见搜索"
        elif 12 <= num <= 19:
            part_key, part_label = "p2", "Part 2 · 看懂数据"
        elif 20 <= num <= 26:
            part_key, part_label = "p3", "Part 3 · 跟我走一遍"
        elif 27 <= num <= 29:
            part_key, part_label = "p4", "Part 4 · 自己动手与收尾"
        else:
            part_key, part_label = "backup", "备用页"

        # Extract a punchy slide title from body if available
        m_title = re.search(r"\*\*(?:主标题|标题)\*\*[：:]\s*(.+)", body)
        title = m_title.group(1).strip() if m_title else header_rest
        title = re.sub(r"[`*_]", "", title)
        plain_lines = []
        for l in body.splitlines():
            s = re.sub(r"^\s*[-*+]\s+", "", l).strip()
            s = re.sub(r"[#>*`|]", "", s).strip()
            s = re.sub(r"^(?:所属章节|主标题|标题|副标题|页眉|页面视觉|页面布局)[：:]\s*", "", s).strip()
            if s and s != title and len(s) > 4:
                plain_lines.append(s)
        excerpt = " · ".join(plain_lines[:2])[:110]
        slide_html, _ = md_to_html(body, prefix=f"sl{num:02d}")
        slides.append({
            "num": num,
            "part": part_key,
            "partLabel": part_label,
            "title": title,
            "excerpt": excerpt,
            "img": f"assets/slides/slide-{num:02d}.jpg",
            "html": slide_html,
            "plain": " ".join(plain_lines)[:500],
        })
    return slides


def load_top30():
    rows = []
    with open(DATA_DIR / "top30.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(r)
    return rows


def build():
    chapters_meta = [
        ("ch01", "Ch 01 · Google SEO 找词工作坊全解", "GPT-6.3-Astra #1 主力", "ch01-google-seo-workshop.md"),
        ("ch02", "Ch 02 · 33 页 PPT 视觉逐页精校全录", "Gemini Neon #6 视觉精校", "ch02-pdf-33-slides-exact.md"),
        ("ch03", "Ch 03 · 5 场公开演讲与六大核心支柱", "GPT-6.3-Astra #2 主力", "ch03-talks-and-core-frameworks.md"),
        ("ch04", "Ch 04 · AIE Shanghai 2026 全 10 篇精拆", "GPT-6.3-Astra #3 主力", "ch04-aie-shanghai-2026.md"),
        ("ch05", "Ch 05 · 2026.11–12 前沿与 234 篇地图", "GPT-6.3-Astra #4 主力", "ch05-frontier-and-site-map.md"),
        ("ch06", "Ch 06 · 跨模型批判与 SEO v2 作战补丁", "Gemini Carbon #5 批判审校", "ch06-crossmodel-critique-v2.md"),
    ]

    chapter_panes_html = []
    chapter_tabs_html = []
    search_index = []

    for idx, (cid, cname, cmodel, fname) in enumerate(chapters_meta):
        raw_md = (CHAPTERS_DIR / fname).read_text(encoding="utf-8")
        rendered_html, headings = md_to_html(raw_md, prefix=cid)
        active_cls = " active" if idx == 0 else ""
        chapter_tabs_html.append(
            f'<button class="chapter-tab{active_cls}" data-ch="{cid}" type="button">'
            f'<div class="ch-kicker">{cname.split(" · ")[0]}</div>'
            f'<div class="ch-name">{html.escape(cname.split(" · ", 1)[1])}</div>'
            f'<div class="ch-model">{html.escape(cmodel)}</div>'
            f'</button>'
        )
        chapter_panes_html.append(
            f'<article id="{cid}" class="chapter-pane prose{active_cls}">{rendered_html}</article>'
        )
        # Index H2/H3 for instant search
        for lvl, hid, htitle in headings:
            search_index.append({
                "kind": "chapter",
                "chId": cid,
                "anchorId": hid,
                "group": f"{cname.split(' · ')[0]} · {cmodel}",
                "title": htitle,
                "snip": f"跳转至 {cname}",
                "text": htitle,
            })

    # Parse 33 slides
    ch02_md = (CHAPTERS_DIR / "ch02-pdf-33-slides-exact.md").read_text(encoding="utf-8")
    slides = parse_33_slides(ch02_md)
    slides_cards = []
    for idx, s in enumerate(slides):
        slides_cards.append(
            f'<div class="slide-card" data-idx="{idx}" data-part="{s["part"]}">'
            f'<div class="slide-thumb"><img src="{s["img"]}" alt="Slide {s["num"]}" loading="lazy">'
            f'<span class="slide-num-tag">P.{s["num"]:02d}</span></div>'
            f'<div class="slide-info">'
            f'<div class="slide-part">{html.escape(s["partLabel"])}</div>'
            f'<div class="slide-title">{html.escape(s["title"])}</div>'
            f'<div class="slide-excerpt">{html.escape(s["excerpt"])}</div>'
            f'</div></div>'
        )
        search_index.append({
            "kind": "slide",
            "slideIdx": idx,
            "group": f"PPT Slide {s['num']:02d} · {s['partLabel']}",
            "title": s["title"],
            "snip": s["excerpt"],
            "text": s["plain"],
        })

    # Top 30 rows
    top30 = load_top30()
    track_names = {
        "A": ("轨 A · 出海 SEO 与增长", "badge-go"),
        "B": ("轨 B · Coding Agent & Harness", "badge-accent"),
        "C": ("轨 C · 企业 AI 与治理", "badge-warn"),
        "D": ("轨 D · 商业定位与战略", "badge-neutral"),
    }
    top30_rows_html = []
    for r in top30:
        tcode = r["track"].strip()
        tlabel, tcls = track_names.get(tcode, (tcode, "badge-neutral"))
        top30_rows_html.append(
            f'<tr data-track="{tcode}">'
            f'<td style="font-family:var(--font-mono);font-weight:700;white-space:nowrap">{html.escape(r["rank"])}</td>'
            f'<td><span class="badge {tcls}">{html.escape(tlabel)}</span></td>'
            f'<td><a href="{html.escape(r["url"])}" target="_blank" rel="noopener" style="font-weight:600;color:var(--ink)">{html.escape(r["title"])} ↗</a></td>'
            f'<td style="color:var(--ink-2)">{html.escape(r["reason"])}</td>'
            f'<td style="font-family:var(--font-mono);font-size:12.5px;white-space:nowrap;color:var(--ink-3)">{html.escape(r["date"])}</td>'
            f'</tr>'
        )
        search_index.append({
            "kind": "url",
            "url": r["url"],
            "group": f"全站 Top 30 · {tlabel}",
            "title": r["title"],
            "snip": f"{r['date']} · {r['reason']}",
            "text": f"{r['title']} {r['reason']} {tlabel}",
        })

    # Verbatim prompts (extracted from iaiuse.com/talks/google-seo/practice/ + v2 upgrade)
    prompt_a = """我的方向是【填入方向】，目标用户说英语。
请从大词开始，一层层缩小，列出 30 个用户可能在 Google 搜索的英文词：
1. 大词：这类需求最常见的叫法
2. 具体任务：用户想完成的某一个动作
3. 长尾：加上图片类型、格式、大小、平台、人群或场景
每个词用中文说明：用户想拿走什么，现在用什么办法解决，麻烦在哪。
不要编造搜索量和 KD。"""

    prompt_b = """你是我的找词教练。请带我一步一步找到一个值得做的英文关键词。每次只做一步，做完停下来等我回复，再进入下一步。
规则：
- 不要编造搜索量、KD、排名、流量或趋势。需要数据时，告诉我去哪个工具查、看哪一栏，等我填回来。
- 我说“待查”的数据，就按未知处理，不要替我猜。
- 用简单的中文解释，关键词保留英文。
第一步，拓展。根据我的方向，从大词开始一层层缩小，列出 30 个用户可能在 Google 搜索的英文词：先大词，再具体任务，最后是带类型、格式、大小、平台、人群或场景的长尾词。每个词用一句中文说明用户想拿走什么。
第二步，分类。把这 30 个词分成四类：想学方法、找某个网站、在做比较、马上要用。再把用户动作相同、可以共用一个页面的词合并成一组。
第三步，初选。挑出最适合我能力的 5 组，说明理由，列成表格，留出这几栏让我填：月搜索量、KD、首页前五名是什么、有没有小站、过去 12 个月走势。
第四步，找差距。让我亲手试 1 到 2 个竞品，把不舒服的地方告诉你，你帮我归成四类：没做的、做不好的、太复杂的、太贵的，并建议我从哪一条切入。
第五步，判断。等我填完，用四个问题给每组打 0 到 2 分：做得出吗、有人搜吗、打得过吗、能赚钱吗。有一项 0 分就先放下。推荐 1 个先验证，并说出哪条证据会让你改变主意。
第六步，写页面。为选中的词写 2 组英文 Title、Description 和 H1。只写我确认能做到的功能，不要写没有证据的“免费”“免注册”“最好”。
第七步，验证。告诉我第一个应该找谁试、去哪里找他、问他哪 3 个问题。问他上一次是怎么做的，不要问他喜不喜欢。
我的方向：【例如，处理图片的小工具】
我会做什么：【例如，能用 AI 做网页，不会写后端】
目标市场：【例如，美国，英语】"""

    prompt_c = """下面是我从 Google 前五名页面记下的标题、描述和出现最多的词。请告诉我：它们在服务哪类用户，哪些词说的是同一件事，还有哪个用户需求没人讲清楚。只根据我给的内容判断，不确定就写待查，不要猜流量和排名。
【粘贴你的记录】"""

    prompt_d = """请依据【目标查询】、【用户任务】和【已经实现的功能】，写两组自然的英文 Title、Meta Description、H1 和首屏按钮文案。每组解释用户能拿到什么。没有证据的免费、免登录、隐私或效果承诺一律删去。"""

    prompt_v2 = """你是出海 SEO + GEO 商业选词红队审校官。我给你一组英文候选词及我从工具查到的真实数据（Volume、CPC、首页前 10 最低 DR、单页外链 RD、是否出现 AI Overview 截流、以及 Reddit/Trustpilot 用户原声痛点）。
请严格按以下四道红线帮我做 Go / Kill 裁决：
1. 商业价值：CPC 是否 ≥ $1.5 或具备明确付费卡点（拒绝低频白嫖 AdSense 词）；
2. AIO 免疫度：AI Overview 能否一段话闭环？我的产品是否卡住了“资金/实物履约、隐私本地交互或最新实测信任”的最后一公里？
3. 小站缝隙：前 10 名是否有 DR < 25 且 RD < 10 的独立站，或陈旧论坛残帖？
4. 72 小时快测方案：给我 1 条最具体的差异化尖刀 + 3 个适合去 Reddit/X 找真实用户的检索指令，以及 72 小时止损线。
严禁编造任何搜索量、CPC 或排名数据；缺失字段一律标“待查”。
【粘贴你的候选词与实测数据】"""

    prompt_share = """我的方向：______
先验证的词：______
竞品没做好的地方：______
英文标题：______
第一个找谁试：______"""

    slides_json = json.dumps(slides, ensure_ascii=False).replace("</", "<\\/")
    search_json = json.dumps(search_index, ensure_ascii=False).replace("</", "<\\/")

    page_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>IAIUSE 全站演讲、Google SEO 找词与 AI 工程多模型精解手册</title>
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%2314171a'/%3E%3Ctext x='16' y='21' text-anchor='middle' font-family='Georgia,serif' font-size='14' font-weight='700' fill='%23faf9f6'%3EIA%3C/text%3E%3C/svg%3E">
  <meta name="description" content="以 GPT-6.3-Astra ×4 为主力，联动 Gemini Neon 视觉精校与 Gemini Carbon 批判审校，完整拆解 iaiuse.com/talks/、33 页 Google SEO Keynote PDF、AIE Shanghai 2026 全 10 篇与 234 篇全站知识地图。">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <div class="read-progress" id="readProgress"></div>

  <header class="topbar">
    <div class="topbar-inner">
      <a href="#top" class="brand">
        <span class="brand-mark">IA</span>
        <span>IAIUSE · 多模型精解手册</span>
      </a>
      <nav class="nav-links" aria-label="主导航">
        <a href="#overview">多模型总览</a>
        <a href="#seo-workbench">SEO 6步+v2工作台</a>
        <a href="#slides-gallery">33页PPT精校</a>
        <a href="#top30-map">234篇四轨地图</a>
        <a href="#reader-section">6章全量精读</a>
      </nav>
      <div class="topbar-actions">
        <button class="icon-btn" id="openSearchBtn" type="button" aria-label="全文搜索">搜索 <span class="kbd">/</span></button>
        <button class="icon-btn" id="themeToggle" type="button">☾ 夜间</button>
      </div>
    </div>
  </header>

  <main id="top">
    <!-- First Screen Hero: Breathing Room + Single Pill + Single-Line Desktop H1 + Minimalist 4-Column Trust Strip -->
    <section class="hero">
      <div class="container hero-inner">
        <div class="trust-pill">
          <span class="trust-dot"></span>
          <span>GPT-6.3-Astra ×4 主力 · Gemini 双核校对 · 2026-12-26</span>
        </div>
        <h1>IAIUSE 公开演讲、SEO 找词与 AI 工程全站精解</h1>
        <p class="hero-sub">
          基于 <code>iaiuse.com/talks/</code> 全部 5 场公开演讲、微信群聊实证核验的 33 页 Keynote PDF（<code>Google SEO找词_讲课版_v4.pdf</code>）与全站 58 篇旗舰全文、234 篇索引，由 6 路多模型并发精拆、视觉逐页校对并附带独立站实战批判补丁。
        </p>
        <div class="hero-cta">
          <a href="#seo-workbench" class="btn-primary">打开 SEO 找词工作台 &amp; 提示词库</a>
          <a href="#slides-gallery" class="btn-secondary">浏览 33 页 Keynote 视觉精校</a>
          <a href="assets/google-seo-v4.pdf" target="_blank" rel="noopener" class="btn-secondary">在线打开完整 PDF ↗</a>
        </div>

        <div class="trust-strip">
          <div class="trust-item">
            <div class="trust-val">33 页 PPT</div>
            <div class="trust-label">微信群 <code>v4.pdf</code> 与官网 SHA-256 字节级一致，全页视觉还原零丢字</div>
          </div>
          <div class="trust-item">
            <div class="trust-val">5 场演讲 · 58 篇</div>
            <div class="trust-label">完整精读 <code>/talks/</code>、AIE 上海 10 篇、云栖 8 篇与 2026.12 前沿</div>
          </div>
          <div class="trust-item">
            <div class="trust-val">234 篇总地图</div>
            <div class="trust-label">按出海 SEO、Coding Agent、企业治理与商业战略拆出四轨 Top 30</div>
          </div>
          <div class="trust-item">
            <div class="trust-val">6 路多模型</div>
            <div class="trust-label">4× GPT-6.3-Astra Ultra 主力拆解 + Gemini 视觉校对与红队批判</div>
          </div>
        </div>
      </div>
    </section>

    <!-- Section 1: Multi-Model Audit & Value Triage Radar -->
    <section class="section" id="overview">
      <div class="container">
        <div class="section-head">
          <div>
            <div class="section-kicker">01 · EVIDENCE &amp; TRIAGE RADAR</div>
            <h2 class="section-title">先看底牌：哪些真值钱，哪些要裁剪，哪些直接跳过</h2>
            <p class="section-desc">大雨（Richardson / IAIUSE）的真实商业漏斗是国内大 B 端政企 AI 咨询与内训，强项在于硅谷一线工程实证的高信噪比策展；出海独立开发者与小团队吸收这套资料时，必须做好分层过滤。</p>
          </div>
        </div>

        <div class="grid-3">
          <div class="card">
            <span class="badge badge-go">🟢 立刻照抄级（本周见效）</span>
            <h3 style="margin-top:12px">工程减法 + GEO 证据底座</h3>
            <ul class="triage-list">
              <li><strong>百行 <code>AGENTS.md</code> 地图法则</strong>：砍掉 80% 软说教提示词，把校验下沉到脚本硬门禁。</li>
              <li><strong>35% 上下文水位 + KV-Cache 死守</strong>：禁头部动态时间戳，同报错 2 轮熔断。</li>
              <li><strong>单写手主循环 + 只读 Sub-Agent</strong>：清剿常驻 MCP 开机税，数据清洗进 Code Mode 脚本。</li>
              <li><strong>GEO 五维证据 + <code>/llms.txt</code></strong>：实体/事实/日期/来源/主题完整 + 守住高信任收银台。</li>
            </ul>
          </div>

          <div class="card">
            <span class="badge badge-warn">🟡 裁剪复用级（砍 70% 仪式感）</span>
            <h3 style="margin-top:12px">SEO 找词课 + Skill 治理</h3>
            <ul class="triage-list">
              <li><strong>Google SEO 6 步找词法</strong>：新手极佳，但实战必须打上 <strong>v2 补丁</strong>（补 CPC、DR/RD 小站缝隙、AIO 截流率与 0 搜索量新词快验）。</li>
              <li><strong>Uber 5000 Skill 治理</strong>：砍自研平台，保留单仓软链、正反触发描述与季度盲测消融。</li>
              <li><strong>SDD 规范驱动</strong>：砍合规双签，保留 30 行 <code>spec.md</code> 签字 + 施工与监理上下文隔离。</li>
            </ul>
          </div>

          <div class="card">
            <span class="badge badge-kill">🔴 直接跳过级（政企重甲）</span>
            <h3 style="margin-top:12px">大企业政治与多语种灌水</h3>
            <ul class="triage-list">
              <li><strong>央国企/银行组织政治</strong>：外包刷 PR 防控、CAB 变更双签、影子 AI 特赦、内网弱模型限流。</li>
              <li><strong>十年宏观与具身硬件综述</strong>：适合管理层谈资，但无法转化为代码、外链或 MRR。</li>
              <li><strong>古早教程与多语种机翻</strong>：2024 Coze/GPTs 旧范式，以及站内 200+ 未归一化小语种机翻分类页。</li>
            </ul>
          </div>
        </div>

        <div class="evidence-bar">
          <div>
            <strong>微信聊天记录 PDF 溯源验真：</strong>
            在群聊 <code>🚢HackDali2026 · 02</code>（2026-12-23 16:24 猫总分享）定位到 <code>Google SEO找词_讲课版_v4.pdf</code>（33 页 / 4.7 MB），与官网 <code>iaiuse.com/talks/google-seo/google-seo.pdf</code> 字节级完全一致。
          </div>
          <div>SHA-256: <code>8b4c134139b2f44b...6b6583</code></div>
        </div>

        <div class="table-wrap" style="margin-top:18px">
          <table>
            <thead>
              <tr>
                <th>席位</th>
                <th>调用模型</th>
                <th>任务分工</th>
                <th>核心交付物</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>主力 #1</strong></td>
                <td><span class="badge badge-accent">GPT-6.3-Astra Ultra</span></td>
                <td>Google SEO 找词工作坊 + 33 页 PPT + 在线跟练手册 + 全部 Prompt +《SEO 之后》</td>
                <td>Ch 01（39 KB）· 完整六步 SOP 与提示词库</td>
              </tr>
              <tr>
                <td><strong>主力 #2</strong></td>
                <td><span class="badge badge-accent">GPT-6.3-Astra Ultra</span></td>
                <td><code>/talks/</code> 全 5 场公开演讲 + <code>/about/</code> + <code>/consulting/</code> + 7 篇核心代表作 + 云栖观察 8 篇</td>
                <td>Ch 03（41 KB）· 大雨六大方法论支柱</td>
              </tr>
              <tr>
                <td><strong>主力 #3</strong></td>
                <td><span class="badge badge-accent">GPT-6.3-Astra Ultra</span></td>
                <td>旗舰完结专题《AI Engineer Shanghai 2026》全 10 篇逐篇五段式精拆</td>
                <td>Ch 04（42 KB）· 10 篇案例数据与 8 条铁律</td>
              </tr>
              <tr>
                <td><strong>主力 #4</strong></td>
                <td><span class="badge badge-accent">GPT-6.3-Astra Ultra</span></td>
                <td>2026 年 11–12 月 25 篇最新前沿反共识长文 + 全站 234 篇分类版图与四轨 Top 30</td>
                <td>Ch 05（40 KB）+ <code>top30.csv</code> 导航表</td>
              </tr>
              <tr>
                <td><strong>审校 #5</strong></td>
                <td><span class="badge badge-go">Gemini Carbon High</span></td>
                <td>跨模型红队审校 + 出海小团队价值分拣 + SEO 工作坊 6 大盲点批判与 v2 增强补丁</td>
                <td>Ch 06（42 KB）· 8 步 v2 清单与 7 天冲刺</td>
              </tr>
              <tr>
                <td><strong>视觉 #6</strong></td>
                <td><span class="badge badge-go">Gemini Neon High</span></td>
                <td>多模态逐页读取 Keynote 33 页 PDF（解决 <code>pdftotext</code> 丢字，提取全部截图隐藏数据）</td>
                <td>Ch 02（36 KB）· 33 页图文双栏画廊</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- Section 2: Interactive Google SEO 6-Step + v2 Workbench -->
    <section class="section" id="seo-workbench">
      <div class="container workbench-tabs-wrap">
        <div class="section-head">
          <div>
            <div class="section-kicker">02 · INTERACTIVE SEO + GEO WORKBENCH</div>
            <h2 class="section-title">Google SEO 找词实战工作台（原版 6 步 + 跨模型 v2 闸门）</h2>
            <p class="section-desc">把大雨工作坊的六步路线、课堂陷阱案例、全套可复制 Prompt 与跨模型 v2 Go/Kill 商业计算器整合为一站式零后端交互工具。</p>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <a class="icon-btn" href="assets/google-seo-v4.pdf" target="_blank" rel="noopener">在线阅读 / 下载 33 页 PDF (4.7M) ↗</a>
            <a class="icon-btn" href="https://iaiuse.com/talks/google-seo/" target="_blank" rel="noopener">工作坊原页 ↗</a>
            <a class="icon-btn" href="https://iaiuse.com/talks/google-seo/practice/" target="_blank" rel="noopener">原版跟练手册 ↗</a>
          </div>
        </div>

        <div class="tabs" role="tablist">
          <button class="tab-btn active" data-tab="wb-sop" type="button">① 六步路线 &amp; 课堂陷阱模拟</button>
          <button class="tab-btn" data-tab="wb-prompts" type="button">② 一键复制 Prompt 军火库（6 套）</button>
          <button class="tab-btn" data-tab="wb-calc" type="button">③ 选词 Go/Kill 打分计算器</button>
        </div>

        <!-- Tab 1: 6-Step Pipeline & Classroom Trap Simulator -->
        <div class="tab-panel active" id="wb-sop">
          <div class="steps-grid">
            <div class="step-card">
              <div class="step-num">STEP 01 · 5 分钟</div>
              <h4>AI 拓词（大词 → 任务 → 长尾）</h4>
              <p>用一句方向让 AI 列出 30 个英文词，人工挑 5 个一眼看懂用户想干嘛的词。<strong>严禁让 AI 编造搜索量与 KD。</strong></p>
              <div class="step-meta">工具：常用 AI · v2 升级：叠加 Reddit/Trustpilot 差评黑话与竞品 Top Pages</div>
            </div>
            <div class="step-card">
              <div class="step-num">STEP 02 · 4 分钟</div>
              <h4>Semrush 查搜索量与 KD</h4>
              <p>国家选 US，看 Volume 与 KD，5 留 3。工具显示 0 写“待查”别直接判死刑，仅用来比相对大小。</p>
              <div class="step-meta">工具：Semrush · v2 升级：必看 CPC ≥ $1.5 或付费卡点，拒绝纯白嫖词</div>
            </div>
            <div class="step-card">
              <div class="step-num">STEP 03 · 2 分钟</div>
              <h4>Trends + SERP 核对冷热</h4>
              <p>Trends 看 5 年 + 12 个月走势；回 Google 搜前 5 自然结果，看是工具还是文章、有没有小站。</p>
              <div class="step-meta">工具：Google Trends · v2 升级：绝不跳过 AI Overview，正视 AIO 截流率</div>
            </div>
            <div class="step-card">
              <div class="step-num">STEP 04 · 5 分钟</div>
              <h4>拆竞品页面承诺与结构</h4>
              <p>用插件看前 5 名的 Title / Description 承诺了什么结果、流量结构如何。</p>
              <div class="step-meta">工具：AITDK / Detailed · v2 升级：放弃词频 Density，改查 DR &lt; 25 与单页 RD &lt; 10</div>
            </div>
            <div class="step-card">
              <div class="step-num">STEP 05 · 3 分钟</div>
              <h4>亲手试用到最后一步找差距</h4>
              <p>把竞品全流程跑通，按「没做的 / 做不好的 / 太复杂的 / 太贵的」抓出 1 条可复现真卡点。</p>
              <div class="step-meta">例：导出透明签名仍带白底 · 切口永远是“用户在哪一步卡住”</div>
            </div>
            <div class="step-card">
              <div class="step-num">STEP 06 · 2 分钟</div>
              <h4>四问打分拍板 + 48h 真人测试</h4>
              <p>打 0–2 分：做得出？有人搜？打得过？能赚钱？任一项 0 分先放下，选 1 个词 48 小时找真人测。</p>
              <div class="step-meta">黄金比例：40% 调研 : 20% 开发 : 40% 推广 · v2 升级：72h 真流量快测</div>
            </div>
          </div>

          <div class="card">
            <span class="badge badge-accent">课堂经典模拟题 · 点击切换对比原版结论 vs v2 商业审校</span>
            <h3 style="margin-top:10px">只有一天，做“导出透明签名图”小工具，你先验证哪个词？</h3>
            <p>点击下面三个候选词卡片，同时查看大雨课堂标准推演与跨模型 v2 真实出海变现批判：</p>
            <div class="sim-grid">
              <button class="sim-option" data-sim="email" type="button">
                <div class="sim-kw">email signature generator</div>
                <div class="sim-metrics"><span>Vol 12,000</span><span>KD 18</span><span>MinDR 12</span></div>
              </button>
              <button class="sim-option" data-sim="generic" type="button">
                <div class="sim-kw">signature generator</div>
                <div class="sim-metrics"><span>Vol 8,000</span><span>KD 62</span><span>MinDR 48</span></div>
              </button>
              <button class="sim-option active" data-sim="transparent" type="button">
                <div class="sim-kw">transparent signature maker</div>
                <div class="sim-metrics"><span>Vol 600</span><span>KD 27</span><span>MinDR 16</span></div>
              </button>
            </div>
            <div class="sim-verdict">
              <div>
                <h4 id="simOrigTitle"></h4>
                <p id="simOrigText"></p>
              </div>
              <div>
                <h4 id="simV2Title"></h4>
                <p id="simV2Text"></p>
              </div>
            </div>
          </div>
        </div>

        <!-- Tab 2: One-Click Prompt Arsenal -->
        <div class="tab-panel" id="wb-prompts">
          <div class="evidence-bar" style="margin-top:0;margin-bottom:18px">
            <div><strong>隐私与防幻觉铁律：</strong>不要把真实签名、客户文件或未公开项目资料发给 AI；严禁 AI 编造 Volume、KD 与排名，查不到的全部标为「待查」。</div>
          </div>
          <div class="prompt-grid">
            <div class="prompt-card">
              <div class="prompt-head">
                <div>
                  <div class="prompt-title">Prompt A｜第 1 步 AI 逐层拓词（原版一字未改）</div>
                  <div class="prompt-when">时机：只有一句方向时，30 词分层缩到长尾</div>
                </div>
                <button class="copy-btn" data-copy-target="pa-text" type="button">复制 Prompt</button>
              </div>
              <pre class="prompt-body" id="pa-text">{html.escape(prompt_a)}</pre>
            </div>

            <div class="prompt-card">
              <div class="prompt-head">
                <div>
                  <div class="prompt-title">Prompt B｜课后 7 步 AI 陪练教练（原版全文）</div>
                  <div class="prompt-when">时机：整段复制只改最后三行，每步停下等你填实测数据</div>
                </div>
                <button class="copy-btn" data-copy-target="pb-text" type="button">复制 Prompt</button>
              </div>
              <pre class="prompt-body" id="pb-text">{html.escape(prompt_b)}</pre>
            </div>

            <div class="prompt-card">
              <div class="prompt-head">
                <div>
                  <div class="prompt-title">Prompt C｜拆竞品前五名标题与隐性需求</div>
                  <div class="prompt-when">时机：记下前五名 Title/Description/高频词后归并意图</div>
                </div>
                <button class="copy-btn" data-copy-target="pc-text" type="button">复制 Prompt</button>
              </div>
              <pre class="prompt-body" id="pc-text">{html.escape(prompt_c)}</pre>
            </div>

            <div class="prompt-card">
              <div class="prompt-head">
                <div>
                  <div class="prompt-title">Prompt D｜写英文 Title / Description / H1 与首屏按钮</div>
                  <div class="prompt-when">时机：敲定功能后，只写已验证能力，删掉虚构免费/最好</div>
                </div>
                <button class="copy-btn" data-copy-target="pd-text" type="button">复制 Prompt</button>
              </div>
              <pre class="prompt-body" id="pd-text">{html.escape(prompt_d)}</pre>
            </div>

            <div class="prompt-card">
              <div class="prompt-head">
                <div>
                  <div class="prompt-title">Prompt V2｜出海商业红队 Go/Kill 审校（跨模型新增）</div>
                  <div class="prompt-when">时机：叠加 CPC / MinDR / AIO 截流率与 72h 快测止损</div>
                </div>
                <button class="copy-btn" data-copy-target="pv2-text" type="button">复制 Prompt</button>
              </div>
              <pre class="prompt-body" id="pv2-text">{html.escape(prompt_v2)}</pre>
            </div>

            <div class="prompt-card">
              <div class="prompt-head">
                <div>
                  <div class="prompt-title">课堂 5 行成果发群模板</div>
                  <div class="prompt-when">时机：选词拍板后发群或留档，强制收口到 1 个验证词</div>
                </div>
                <button class="copy-btn" data-copy-target="ps-text" type="button">复制模板</button>
              </div>
              <pre class="prompt-body" id="ps-text">{html.escape(prompt_share)}</pre>
            </div>
          </div>
        </div>

        <!-- Tab 3: Go/Kill Calculator -->
        <div class="tab-panel" id="wb-calc">
          <div class="calc-layout">
            <div class="card">
              <h3>输入你的候选词与实测指标</h3>
              <p>融合原版「四问 0–2 分」与 v2 商业闸门（CPC、首页最低 DR、AI Overview 截流度），实时输出 Go / Caution / Kill 裁决。</p>
              <div class="form-grid" style="margin-top:16px">
                <div class="field full">
                  <label for="calcKw">候选英文词</label>
                  <input id="calcKw" type="text" value="transparent signature maker" placeholder="例如：buy uk sim card in china">
                </div>
                <div class="field">
                  <label for="calcVol">月搜索量（Semrush/Ahrefs）</label>
                  <input id="calcVol" type="number" value="600" min="0">
                </div>
                <div class="field">
                  <label for="calcCpc">商业 CPC（美元 $）</label>
                  <input id="calcCpc" type="number" value="0.4" step="0.1" min="0">
                </div>
                <div class="field">
                  <label for="calcDr">首页前 10 最低 DR</label>
                  <input id="calcDr" type="number" value="16" min="0" max="100">
                </div>
                <div class="field">
                  <label for="calcAio">AI Overview 截流风险</label>
                  <select id="calcAio">
                    <option value="safe">低（需履约/本地交互/实测背书，AI 办不完）</option>
                    <option value="partial">中（AI 给摘要但用户仍需进站比价/操作）</option>
                    <option value="killed">高（AI Overview 一段话直接闭环，自然位被挤到 2.5 屏外）</option>
                  </select>
                </div>
                <div class="field">
                  <label for="qBuild">原版 Q1：做得出吗（0–2）</label>
                  <select id="qBuild"><option value="2" selected>2 · 48h 内可做可验</option><option value="1">1 · 需 1-2 周</option><option value="0">0 · 做不出</option></select>
                </div>
                <div class="field">
                  <label for="qSearch">原版 Q2：有人搜吗（0–2）</label>
                  <select id="qSearch"><option value="2">2 · 明确搜索/趋势上升</option><option value="1" selected>1 · 有量或新词迹象</option><option value="0">0 · 没人搜</option></select>
                </div>
                <div class="field">
                  <label for="qComp">原版 Q3：打得过吗（0–2）</label>
                  <select id="qComp"><option value="2">2 · 首页有小站/旧帖且有明显卡点</option><option value="1" selected>1 · 有局部缝隙</option><option value="0">0 · 巨头霸屏无缝隙</option></select>
                </div>
                <div class="field">
                  <label for="qMoney">原版 Q4：能赚钱吗（0–2）</label>
                  <select id="qMoney"><option value="2">2 · 明确客单/订阅/高佣</option><option value="1" selected>1 · 勉强变现或仅流量</option><option value="0">0 · 赚不到钱</option></select>
                </div>
              </div>
              <div style="margin-top:18px">
                <button class="btn-primary" id="saveKwBtn" type="button" style="height:40px">保存到本机候选池</button>
              </div>
            </div>

            <div class="score-box">
              <div style="display:flex;align-items:center;justify-content:space-between">
                <span style="font-size:12.5px;color:var(--ink-3);font-weight:600">实时裁决结果</span>
                <span class="badge badge-warn" id="calcBadge">CAUTION</span>
              </div>
              <div class="score-big" id="calcScore">5 / 8 分</div>
              <div style="font-weight:700;font-size:15px;margin-bottom:10px" id="calcVerdictTitle"></div>
              <ul id="calcReasons" style="margin:0;padding-left:18px;font-size:13.5px;color:var(--ink-2)"></ul>

              <hr style="border:none;border-top:1px solid var(--border);margin:20px 0 14px">
              <div style="font-size:13px;font-weight:700;margin-bottom:8px">本机候选词短名单（localStorage）</div>
              <div class="saved-list" id="savedKwList"></div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Section 3: 33-Slide Keynote Visual Gallery -->
    <section class="section" id="slides-gallery">
      <div class="container">
        <div class="section-head">
          <div>
            <div class="section-kicker">03 · 33-SLIDE KEYNOTE VISUAL ARCHIVE</div>
            <h2 class="section-title">33 页 Keynote PDF 图文逐页精校画廊</h2>
            <p class="section-desc">点击任意一页打开全屏双栏灯箱（左图右文，支持键盘 <code>←</code> / <code>→</code> / <code>Esc</code>），完整还原 Apple Keynote 导出时纯文本容易丢失的全部图表、截图数字（Semrush 67.7K / Trends 71 vs 25 / SE Ranking CTR 15.9%→9.0% / Ahrefs Exact URL）与四象限结构。</p>
          </div>
        </div>

        <div class="filter-bar" id="slideFilters">
          <button class="pill-btn active" data-part="all" type="button">全部 33 页</button>
          <button class="pill-btn" data-part="cover" type="button">封面 (P.01)</button>
          <button class="pill-btn" data-part="p1" type="button">Part 1 · 看见搜索 (P.02–11)</button>
          <button class="pill-btn" data-part="p2" type="button">Part 2 · 看懂数据 (P.12–19)</button>
          <button class="pill-btn" data-part="p3" type="button">Part 3 · 跟我走一遍 (P.20–26)</button>
          <button class="pill-btn" data-part="p4" type="button">Part 4 · 自己动手与收尾 (P.27–29)</button>
          <button class="pill-btn" data-part="backup" type="button">备用页 (P.30–33)</button>
        </div>

        <div class="slides-grid">
          {''.join(slides_cards)}
        </div>
      </div>
    </section>

    <!-- Section 4: Top 30 Site Atlas -->
    <section class="section" id="top30-map">
      <div class="container">
        <div class="section-head">
          <div>
            <div class="section-kicker">04 · 234-ARTICLE CURATED ATLAS</div>
            <h2 class="section-title">全站 234 篇精选 Top 30 四轨阅读地图</h2>
            <p class="section-desc">GPT-6.3-Astra #4 扫描全站 234 篇归档并精读 2026 年 11–12 月 25 篇前沿爆款后，按角色筛选出最值得花时间精读的 30 篇高信号文章。</p>
          </div>
          <div style="font-family:var(--font-mono);font-size:13px;color:var(--ink-3)" id="top30Count">显示 30 / 30 篇</div>
        </div>

        <div class="search-row">
          <div class="filter-bar" id="trackFilters" style="margin-bottom:0">
            <button class="pill-btn active" data-track="all" type="button">全部 30 篇</button>
            <button class="pill-btn" data-track="A" type="button">轨 A · 出海 SEO 与增长</button>
            <button class="pill-btn" data-track="B" type="button">轨 B · Coding Agent &amp; Harness</button>
            <button class="pill-btn" data-track="C" type="button">轨 C · 企业 AI 与治理</button>
            <button class="pill-btn" data-track="D" type="button">轨 D · 商业定位与战略</button>
          </div>
          <input class="search-input" id="top30Search" type="search" placeholder="筛选标题、主题或关键词…">
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>编号</th>
                <th>轨道</th>
                <th>文章标题（直达原文）</th>
                <th>核心价值 / 推荐理由</th>
                <th>日期</th>
              </tr>
            </thead>
            <tbody id="top30Body">
              {''.join(top30_rows_html)}
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- Section 5: 6-Chapter Full Multi-Model Deep Reader -->
    <section class="section" id="reader-section">
      <div class="container">
        <div class="section-head">
          <div>
            <div class="section-kicker">05 · FULL MULTI-MODEL HANDBOOK (6 CHAPTERS)</div>
            <h2 class="section-title">六章全量多模型精读正文（约 12.7 万字浓缩归档）</h2>
            <p class="section-desc">保留 6 路多模型 Agent 的完整证据链、数据案例、表格与原文链接。可随时切换章节、通过左侧目录定位，或按 <code>/</code> 键全局检索。</p>
          </div>
        </div>

        <div class="chapter-bar">
          {''.join(chapter_tabs_html)}
        </div>

        <div class="reader-layout">
          <aside class="reader-toc">
            <div class="reader-toc-title">本章目录</div>
            <div id="readerTocList"></div>
          </aside>
          <div class="reader-body">
            {''.join(chapter_panes_html)}
          </div>
        </div>
      </div>
    </section>
  </main>

  <footer class="footer">
    <div class="container footer-inner">
      <div>
        <strong>IAIUSE 全站多模型精解手册</strong> · 资料源归属大雨（Richardson / <a href="https://iaiuse.com/talks/" target="_blank" rel="noopener">iaiuse.com/talks/</a>），本页为个人学习整理与多模型交叉批判笔记。
      </div>
      <div>
        编撰：GPT-6.3-Astra ×4 主力 · Gemini Neon &amp; Carbon 校对 · <a href="https://github.com/siuserxiaowei/iaiuse-talks-handbook" target="_blank" rel="noopener">GitHub 全量仓库 ↗</a> · 2026-12-26
      </div>
    </div>
  </footer>

  <!-- Slide Split Lightbox -->
  <div class="modal-backdrop" id="slideModal" role="dialog" aria-modal="true" aria-label="PPT 幻灯片详情">
    <div class="lightbox">
      <div class="lightbox-head">
        <div>
          <div style="font-family:var(--font-mono);font-size:12px;color:var(--accent);font-weight:700" id="lbCounter"></div>
          <div style="font-weight:700;font-size:15px" id="lbTitle"></div>
        </div>
        <div style="display:flex;gap:8px;align-items:center">
          <button class="icon-btn" id="lbPrev" type="button">← 上一页</button>
          <button class="icon-btn" id="lbNext" type="button">下一页 →</button>
          <button class="icon-btn" id="lbClose" type="button">关闭 Esc</button>
        </div>
      </div>
      <div class="lightbox-body">
        <div class="lightbox-img-pane">
          <img id="lbImg" src="" alt="">
        </div>
        <div class="lightbox-text-pane prose" id="lbText"></div>
      </div>
    </div>
  </div>

  <!-- Global Search Modal -->
  <div class="modal-backdrop" id="searchModal" role="dialog" aria-modal="true" aria-label="全文检索">
    <div class="search-modal">
      <div class="search-modal-head">
        <input id="globalSearchInput" type="search" placeholder="搜索全站 6 章内容、33 页 PPT、Top 30 书单…（如：Semrush、Harness、Uber、AIO、收口）">
        <button class="icon-btn" id="closeSearchBtn" type="button">Esc</button>
      </div>
      <div class="search-results" id="searchResults"></div>
    </div>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    window.__SLIDES_DATA__ = {slides_json};
    window.__SEARCH_INDEX__ = {search_json};
  </script>
  <script src="app.js"></script>
</body>
</html>
"""

    (ROOT / "index.html").write_text(page_html, encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Built index.html ({len(page_html):,} chars), {len(slides)} slides, {len(top30)} top30 rows, {len(search_index)} search entries.")


if __name__ == "__main__":
    build()
