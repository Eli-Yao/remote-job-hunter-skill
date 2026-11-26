# Remote Job Hunter Skill（中国大陆海外远程求职 AI 增效技能包）

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![Human-in-the-Loop](https://img.shields.io/badge/Safety-Human--in--the--Loop-orange.svg)](#安全与合规原则)

一套专为**中国大陆常住求职者（UTC+8）**打造的开源 AI 远程求职增效 Skill（兼容 **OpenBot / Claude Code / Codex / Cursor**，同时附带 **零基础纯聊天框 4 步提示词**）。

它不鼓吹「无脑全自动群发海投」，而是用自动化把 **90% 机械筛岗、排美区/KYC 雷区、改初版英文简历** 的苦活干完，把最终点击确认与精准沟通留给人。

---

## 它能帮你做什么？

1. **实时直连公开官方 ATS 库（0 API Key）**：秒级扫描 LILT (Ashby)、Welo Data (Lever)、RWS (Lever)、Remotive、Wikimedia (Greenhouse) 等公开在招库，单次覆盖 `1,000+` 条真实在招岗。
2. **中国大陆专属 KYC 与地区防火墙**：自动剔除 `Remote (US only)`、标中文但限定海外常住的陷阱岗，内置 8 家中国大陆实测难过发薪 KYC 的平台避坑库。
3. **可视化战果看板（HTML Dashboard）**：按你的技能档案给岗位 `0–100` 打分，生成一页高颜值本地网页看板，清晰列出 Top 10 高匹配岗位、收款通道与被拦下的雷区样本。
4. **零基础友好**：不会敲命令也没关系，直接复制 [`prompts/zero_code_4step_prompts.md`](prompts/zero_code_4step_prompts.md) 到豆包 / ChatGPT / Claude / DeepSeek 即可跑通 80% 效果。

---

## 1 分钟快速上手

### 方式 A：装进 AI Agent（OpenBot / Claude Code / Codex / Cursor）
1. 克隆本仓库或将文件夹放到你的 Agent `skills/` 目录：
   ```bash
   git clone https://github.com/Eli-Yao/remote-job-hunter-skill.git
   ```
2. 直接对 Agent 说：**「用 remote-job-hunter 帮我建档并扫描今天中国大陆可申的高匹配远程岗」**。

### 方式 B：命令行 1 行直接跑出战果看板（仅需 Python 3，零第三方依赖）
```bash
python scripts/scan_remote_jobs.py --out output
```
运行完成后，用浏览器打开 `output/dashboard.html` 即可查看实时战果看板，文本简报见 `output/top_matches.md`。

### 方式 C：零代码小白直接用
打开 [`prompts/zero_code_4step_prompts.md`](prompts/zero_code_4step_prompts.md) 和 [`templates/resume_ats_template.md`](templates/resume_ats_template.md)，复制 4 段提示词即可使用。

---

## 安全与合规原则
- **Human-in-the-Loop（提交前人工确认）**：本工具只做公开信息聚合、排雷、打分与草稿生成，**绝不自动提交任何申请表，也不绕过任何网站验证码或反爬限制**。
- **FactGuard 真实性底线**：改写简历时绝不编造学历、年限或虚构项目。
- **零报名费红线**：正规海外远程与 AI 评测平台均为 0 报名费、0 押金，凡要求先交钱的请立即拉黑。

---

## 目录结构
```text
remote-job-hunter-skill/
├── SKILL.md                           # Agent 标准技能规范与 4 步指令流
├── scripts/scan_remote_jobs.py        # 零依赖 Python 公开 ATS 扫描与 HTML 看板生成器
├── prompts/zero_code_4step_prompts.md # 零基础 4 步通用 AI 提示词包
├── templates/resume_ats_template.md   # 1 页过机筛（ATS）英文简历标准模板
├── README.md
└── LICENSE
```
