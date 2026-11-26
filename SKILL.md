---
name: remote-job-hunter
description: 中国大陆求职者专属的海外远程工作 AI 增效 Skill（兼容 OpenBot / Claude Code / Codex / Cursor）：自动扫描公开官方 ATS 招聘库，一键剔除美区限定与大陆禁入 KYC 雷区，按个人档案匹配打分、定制 1 页过机筛（ATS）英文简历与 3 句话直聊邮件，并严格执行提交前人工确认（Human-in-the-Loop），绝不无脑群发海投。
---

# Remote Job Hunter（中国大陆海外远程求职增效 Skill）

> **核心理念**：不靠「无脑群发海投」碰运气，也不帮平台制造垃圾简历；而是用 AI 替代 90% 的机械筛岗、排雷与初版改稿，把人的精力全部留给 **Top 10 高匹配岗位的人工确认与精准直聊**。

## 适用人群与运行环境
- **适用人群**：中国大陆常住的大学生、应届生、自由职业者与远程求职者（零外挂、零 API Key，仅需 Python 3.9+ 标准库）。
- **兼容 Agent**：OpenBot、Claude Code、Codex、Cursor 及支持 `SKILL.md` 规范的任意本地 Agent。
- **合规安全红线（不可违背）**：
  1. **只读公开接口与公开招聘页**：绝不绕过验证码、绝不破解网站反爬、绝不模拟批量骚扰打招呼。
  2. **提交前强制人工确认（Human-in-the-Loop）**：Agent 可以搜岗、排雷、打分、生成定制简历与邮件草稿，但**绝不允许未经用户逐条确认就自动点击最终提交（Submit）**。
  3. **严守 FactGuard 真实性底线**：定制简历时只能重构、量化用户真实提供的经历，严禁编造学历、工作年限或虚构项目。
  4. **中国大陆合法合规准入**：主动拦截明确排除中国大陆的海外平台与美区限定岗（`Remote (US only)`），绝不建议伪造居住地或购买他人账号。

---

## 四步标准工作流（4-Step Pipeline）

### Step 1 · `/profile` 建立候选人档案
先向用户收集或读取本地 `profile.json`（不存在时引导 5 个问题生成，不强索隐私证件号）：
1. 目标方向（如：简体中文 AI 评测 / 数据分析 / 前端开发 / 内容运营 / 英文客户支持）；
2. 语言与时区（默认：`Chinese Simplified Native + English Working Proficiency · UTC+8`）；
3. 真实核心技能关键词（3–8 个，如 `Python`, `SQL`, `Data`, `AI Evaluation`, `Mandarin`, `Operations`, `Content`）；
4. 现有 1 页英文基础简历路径或文本摘要；
5. 每周可投入时间与偏好（兼职弹性 / 全职正式）。

### Step 2 · `/scan` 实时扫描公开官方 ATS 招聘库
运行内置零依赖脚本，直接拉取公开企业 ATS 接口与全球远程库：
```bash
python scripts/scan_remote_jobs.py --profile profile.json --out output
```
脚本会自动：
- 扫描多个公开官方源（LILT Ashby 库、Welo Data Lever 库、RWS Lever 库、Remotive 全球远程库、Wikimedia Greenhouse 库等，单次覆盖 `1,000+` 条真实在招岗）；
- 输出结构化数据 `output/jobs_report.json`、Markdown 简报 `output/top_matches.md` 与可视化战果看板 `output/dashboard.html`。

### Step 3 · `/filter-cn` 自动排雷中国大陆禁入与美区坑
对所有扫描岗位自动执行三层过滤：
1. **第一层（已知大陆禁入 KYC 黑名单拦截）**：明确标记并过滤中国大陆常住难过发薪实名核验的高频热门陷阱（Outlier/Scale AI、DataAnnotation.tech、Mercor、xAI AI Tutor、Mindrift、Micro1、Alignerr、Prolific、Stellar AI）。
2. **第二层（隐藏地区限制清洗）**：自动识别并剔除标 `Remote (US)`、`US Only`、`UK/EU Only`、或虽招中文但限定常住海外（如吉隆坡/新加坡/伦敦/纽约）的岗位。
3. **第三层（0–100 匹配度打分）**：按 `地区明确含 China/Worldwide (+40) + 技能关键词命中 (+40) + 零年限/弹性友好 (+20)` 排序，只把 **Top 10–15 高胜率岗位** 推到看板首页。

### Step 4 · `/tailor` 单岗定制简历与 3 句话直聊邮件（停在确认前）
当用户在看板中选定 1–3 个目标岗后：
1. 对照目标岗位 JD 原文与 `templates/resume_ats_template.md`，生成针对该岗位的 1 页英文 ATS 简历修改建议（标出新增关键词与原经历对应关系，绝不编造）；
2. 生成 1 封 ≤120 词的 3 句话英文直聊邮件/自荐信（突出 `UTC+8` 时区优势与 1 个真实小作品链接）；
3. **停止在最终提交前**，将直投官网入口、定制简历与自荐信一并交由用户本人核对并手动投递。

---

## 目录结构
- `SKILL.md`：Agent 核心技能规范与四步工作流指令
- `scripts/scan_remote_jobs.py`：零依赖 Python 公开在招岗扫描、大陆排雷打分与 HTML 看板生成器
- `prompts/zero_code_4step_prompts.md`：零基础纯对话框 4 步提示词（豆包 / ChatGPT / Claude / DeepSeek 通用）
- `templates/resume_ats_template.md`：中国大陆远程求职 1 页过机筛（ATS）英文简历标准模板
- `README.md`：项目说明与快速上手指南
