# IAIUSE 全站公开演讲、Google SEO 找词与 AI 工程多模型精解手册

> 在线阅读：<https://siuserxiaowei.github.io/iaiuse-talks-handbook/>

基于大雨（Richardson / [iaiuse.com/talks/](https://iaiuse.com/talks/)）公开演讲资料库、微信群聊实证核验的 33 页 Keynote PDF（`Google SEO找词_讲课版_v4.pdf`）、全站 58 篇旗舰全文及 234 篇索引，由 **6 路多模型并发 Agent（以 GPT-6.3-Astra ×4 Ultra 为主力，辅以 Gemini Neon 视觉精校与 Gemini Carbon 红队批判）** 联合拆解编撰的交互式静态在线手册。

## 核心亮点

- **微信聊天记录 PDF 字节级验真**：在微信群 `🚢HackDali2026 · 02`（2026-12-23 16:24 猫总分享）定位到 `Google SEO找词_讲课版_v4.pdf`，与官网 `https://iaiuse.com/talks/google-seo/google-seo.pdf` 经 SHA-256 校验完全一致（`8b4c134139b2f44bd190be9ee6bfdea30f8bc0f8dbd05ba6ed9f13826b6b6583`）。
- **33 页 Keynote PDF 图文双栏视觉精校画廊**：解决 Apple Keynote 导出 PDF 纯文本丢字问题，逐页还原全部工具截图精确数字（Semrush 67.7K / Trends 71 vs 25 / SE Ranking CTR 15.9%→9.0% / Ahrefs Exact URL / Semrush Questions），支持按章节筛选与全屏灯箱（`←` / `→` / `Esc`）。
- **交互式 Google SEO 6 步 + v2 工作台**：
  - 六步跟练路线 + 课堂经典陷阱模拟（`email signature generator` vs `signature generator` vs `transparent signature maker` 原版与 v2 商业双视角对照）
  - 6 套一键复制 AI 提示词军火库（4 套原版 + 课堂 5 行模板 + 跨模型 v2 红队审校 Prompt）
  - 零后端 Go / Kill 选词计算器（融合原版四问与 v2 商业 CPC / DR / AIO 闸门，数据仅存本机 `localStorage`）
- **全站 234 篇精选 Top 30 四轨导航器**：按「出海 SEO 与增长 / Coding Agent & Harness / 企业 AI 与治理 / 商业定位与战略」实时筛选。
- **6 章约 12.7 万字全量多模型精读正文**：支持章节切换、自动二级/三级目录联动、代码块一键复制、日夜主题切换与 `/` 全局全文检索。

## 多模型协作席位

| 席位 | 模型 | 分工 | 章节 |
|---|---|---|---|
| 主力 #1 | **GPT-6.3-Astra (Ultra)** | Google SEO 找词工作坊 + PDF + 在线跟练 + Prompt +《SEO 之后》 | `chapters/ch01-google-seo-workshop.md` |
| 主力 #2 | **GPT-6.3-Astra (Ultra)** | `/talks/` 全部 5 场演讲 + 咨询定位 + 7 篇核心代表作 + 云栖观察 8 篇 | `chapters/ch03-talks-and-core-frameworks.md` |
| 主力 #3 | **GPT-6.3-Astra (Ultra)** | 旗舰专题《AI Engineer Shanghai 2026》全 10 篇五段式精拆 | `chapters/ch04-aie-shanghai-2026.md` |
| 主力 #4 | **GPT-6.3-Astra (Ultra)** | 2026 年 11–12 月 25 篇最新前沿反共识 + 全站 234 篇地图与 Top 30 | `chapters/ch05-frontier-and-site-map.md` |
| 审校 #5 | **Gemini Carbon (High)** | 独立站/出海小团队价值分拣 + SEO 工作坊 6 大盲点批判与 v2 补丁 | `chapters/ch06-crossmodel-critique-v2.md` |
| 视觉 #6 | **Gemini Neon (High)** | 多模态逐页精校 33 页 Keynote PDF（零缺字还原全部表格与截图数字） | `chapters/ch02-pdf-33-slides-exact.md` |

## 本地重新构建

```bash
python3 build.py
```

## 版权与致谢

原始演讲、文章与 PDF 课件版权均归大雨（Richardson / [iaiuse.com](https://iaiuse.com/)）所有；本仓库为个人研究整理、多模型交叉校对与实战批判笔记，所有章节均保留原文直达链接。
