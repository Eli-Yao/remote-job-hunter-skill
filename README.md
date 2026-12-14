# 远程岗位筛选助手

看远程招聘时，我最先核对两件事。岗位允许在哪里工作？工作内容和我的技能有多少交集？

这个项目把筛选和简历准备分成两步。Python 脚本从公开招聘源收集职位，按地区和关键词筛选、排序。选出值得细看的岗位后，可以用 [AI 提示词](prompts/zero_code_4step_prompts.md) 对照岗位要求整理经历，再用[英文简历模板](templates/resume_ats_template.md)准备初稿。

## 为什么有的岗位排在前面

[筛选脚本](scripts/scan_remote_jobs.py)先检查地区和语言限制，再给通过初筛的岗位打分。例如，地区规则命中中国得 45 分，命中全球范围得 32 分。每个匹配的技能关键词加 9 分，最多加 35 分。脚本还会考虑职位标题和预设的平台信息。

这套分数用来安排阅读顺序。一个标为全球远程的岗位仍可能有合同或居住地限制，地区写得不清楚的岗位也容易被漏掉。最终申请资格要回到招聘原文核对。

## 运行与复核

下载仓库后，在根目录运行以下命令。

```bash
python3 scripts/scan_remote_jobs.py --out output
```

- 打开 `output/dashboard.html` 查看候选岗位和筛选理由。
- 用 `output/top_matches.md` 逐条打开招聘原文。
- 在 `output/jobs_report.json` 查看各来源返回的数量。结果偏少时，先检查数据源，再调整关键词。

可以通过 `--profile` 指定个人配置，字段参考脚本中的 `DEFAULT_PROFILE`。使用 AI 助手时，可直接阅读 [SKILL.md](SKILL.md)。简历内容需要逐项核实，投递由本人完成。
