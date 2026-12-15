# sci-figure-publisher

科研数据可视化发表级流水线 Skill —— 把科研数据表做成可投稿图件, 并让图上每个视觉元素都能回到源数据、让他人可重跑。

本仓库是 Agentic Science Playground 题目 **「科研数据可视化」(challenge-9562cc8d)** 的参赛作品。
入口: [SKILL.md](SKILL.md); 作品说明: [SUBMISSION.md](SUBMISSION.md)。

## 一条命令完成全链

```bash
python3 -B scripts/pipeline.py run \
  --input /input --task /input/task.md --work /app/work --out /app/output
python3 -B scripts/verify_figures.py --result /app/output/result.json --out /app/output/figure_checks.json
python3 -B scripts/audit_outputs.py --result /app/output/result.json --out /app/output/audit.json
```

冻结输入 → 数据字典适配与声明式清洗(行级血缘) → 统计 → 图型路由(带拒绝理由)
→ matplotlib 绘图 → PDF(字体嵌入)/600dpi PNG/可编辑 SVG 三格式导出 → 独立纯 Python 数值复核
→ 渲染与色板审计 → result.json 动态回填 output_contract → 第二次全链运行哈希对照。

## 目录结构

```
SKILL.md                     # Skill 执行手册(输入契约/行为契约/异常矩阵/自查)
SUBMISSION.md                # 好任务 / 好作品 / 好效果
scripts/
  pipeline.py                # 主流水线(确定性, 纯 Python + matplotlib, 不依赖 R)
  verify_figures.py          # 独立复核: 纯 Python 重算统计量与渲染值比对
  audit_outputs.py           # PNG 边距/DPI、PDF 字体嵌入、SVG 文本、CIE L*/Machado CVD 色板审计
  suggest_workorder.py       # 缺 figure_requests 时的确定性建议器(假设逐条记录)
  test_pipeline.py           # 回归测试(含两次全链运行哈希对照)
rules/
  chart_routing.json         # 图型路由与拒绝理由
  encoding_rules.json        # 视觉编码、基线、对数轴、可读性防御
  venue_specs.json           # 期刊栏宽/字号/DPI/字体嵌入规格
  palettes.json              # Okabe-Ito 色板与灰度/色觉审计参数
examples/min_example/        # 合成最小示例(明确标注非正式案例)
```

## 图型覆盖

组间比较(小提琴/箱线/均值柱+误差线+原始点, 按样本量自适应)、散点+OLS+置信带(总体/分组拟合)、
成对 Pearson 相关热图(发散色阶固定 [-1,1])、趋势线、分布(直方图+KDE)、构成(堆叠柱)、分类计数(排序横条)。
显著性标记只透传任务结果或渲染实际执行的检验(Levene→ANOVA+Tukey HSD / Kruskal-Wallis+Dunn-Bonferroni)并注明方法, 绝不凭空画星号。

## 自测证据(与平台正式案例无关)

3 个 UCI 数据集(Concrete 1030 / Iris 150 / Wine 178, CSV 与 SQLite 装载)与 2 个合成压力案例
(中文列名、缺失、重复行、n=1 组、零方差列、10 类别、显著性透传)在本地全链运行:
15 张图全部交付, 独立数值复核与渲染审计全 PASS, 第二次全链运行文件哈希全部一致(37/37、21/21)。

## 依赖与适用边界

依赖: Python 3.8+, numpy, matplotlib(必需); pandas、scipy(推荐, 缺失时如实降级并记录)。
适用: 科研数据的比较/相关/趋势/分布/构成/计数与相关热图任务, 期刊单栏/双栏规格导出。
不适用: 实验设计、统计方法创新、图像后期美化、交互式仪表盘。
