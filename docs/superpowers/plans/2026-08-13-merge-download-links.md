# 合并下载链接 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将夸克和百度网盘工作簿按文件名合并为一份四列 Excel。

**Architecture:** 读取两份源表，以文件名作为唯一键，将各自链接映射到同一行。新工作簿只保留序号、文件名、夸克链接、百度网盘链接，使用 Excel 表格、筛选、冻结首行和交替底纹。

**Tech Stack:** Node.js、`@oai/artifact-tool`

---

### Task 1: 读取并校验来源数据

**Files:**
- Read: `修改器库代码+记录+资源/（夸克）修改器库3600+（持续更新）2026-08-06.xlsx`
- Read: `修改器库代码+记录+资源/批量分享_百度网盘.xlsx`

- [ ] 从夸克表 A12:B3621 和百度表 A2:B3611 读取文件名、链接。
- [ ] 验证双方各有 3,610 个唯一文件名且集合完全一致。
- [ ] 验证链接分别以 `https://pan.quark.cn/` 和 `https://pan.baidu.com/` 开头。

### Task 2: 创建合并工作簿

**Files:**
- Create: `.artifact-work/build_merged_download_links.mjs`
- Create: `outputs/merged-links/修改器库下载链接（夸克+百度网盘）.xlsx`

- [ ] 创建“下载链接”工作表，写入四列表头和 3,610 行数据。
- [ ] 添加表格筛选、冻结首行、深蓝表头、交替底纹和适当列宽。
- [ ] 导出唯一的最终工作簿。

### Task 3: 验证

- [ ] 重新导入输出文件并检查 `A1:D3611`。
- [ ] 验证 3,610 行、序号连续、文件名唯一、两类链接无缺失且与来源逐行一致。
- [ ] 扫描公式错误并渲染首屏预览，确认标题和网址未被不合理截断。
