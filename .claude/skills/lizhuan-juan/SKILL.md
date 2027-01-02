---
name: lizhuan-juan
description: 在 25history 仓库为二十五史的一卷（或连续几卷）人物立传：列名单、编号、写批次脚本、复核全史扫描、校验、提交并确认网站发布。
---

# 逐卷立传（25history）

仓库 yuanqingfei/25history，工作目录为仓库根目录。规则以 `docs/编写规范.md` 为准，本技能只说流程和常见坑；进度、待办与用户偏好见根目录 `HANDOFF.md`。动手前先读编写规范里与本卷有关的节（3a 生卒、3d 可读性、5 消歧、全史扫描的复核与去向、汉书阶段补正文）。一律用简体中文，对用户的汇报也用中文。

## 总原则

- 只用原文，史实优先；正文按事件、按时间编排，事迹丰富者加小标题（`H("…")`）。
- **暂缓品评**：新立传者一律写 `**WEIPING`（品评“未评”、依据类型“无”）。古今人表等第、论赞照常收入正文、后世或互见，留待日后补评。已评者不动。
- 他卷有本传的人：本卷只编号、状态“待立传”、备注“本传在X（卷N）”，到本传卷再立传。表格单元格登记到 `docs/待补互见.tsv`，立传时 `write_person` 按正名自动并入互见。
- 已立传的人：用 `addhx.add(姓名, 定位符…)` 补互见，不重写。汉书独有且关乎生平大节的，用 `bu()` 补入正文（登记 `docs/补正文.tsv`）。
- 身份：“帝王”只用于天子；诸侯王、诸侯国君为“国王”（见编写规范第 4 节与 `docs/身份修订.tsv`）。
- 一卷一提交；连做 3～5 卷、网站构建成功后再向用户汇报。

新开一部史书，或一批立传做完之后，按 [zhijian](../zhijian/SKILL.md) 过关口：底本修补、试点、抽查与同名筛查。

## 步骤

1. **读原文**：`corpus.juan_paras(书, 卷)` 按段读全卷，记下段号。
2. **列名单**：`python3 scripts/draft.py 名单 <书> <卷>` 得候选表（含古今人表等第、已立传匹配）。逐个核对：
   - “已立传”匹配常是同名异人，要看编号对应的人是否真是同一人；
   - `python3 scripts/find.py 史记,汉书 <名1> <名2> --ctx 30 --exclude <本卷>` 查别卷出现，决定本传在哪卷；
   - 只在别人言谈中出现的人也立传；若该段在 `lizhuan.YINSHU` 中，需把人名加入该段集合，否则会被移到互见。
3. **写人物表**：`人物/<书>/_<篇名>人物表.tsv`（编号、正名、本卷称谓、备注、状态、文件）。新编号接本卷前缀（史记 `SJ032-001`，汉书 `HS015-001`；15上、15下共用 HS015）。同名者正名加括注。改了旧表某人正名时旧表一并改。
4. **写批次脚本** `scripts/批次/batchNN.py`（参照最近几个批次，如 batch153；表卷用 houhs.py/hb*.py）：
   - `load_ids(ROSTER)`；`s = lambda pn,a,b=None: S(书,卷,pn,a,b)` 取句，`P(书,卷,pn)` 取整段，`H("标题")` 加小标题；
   - `W(正名, meta, main=…, huxian=…, houshi=…, 时代=…, qh=…)`；meta 含别称、身份、备注、检索词、消歧/异文，以及 `**WEIPING`；
   - 生卒：共和（前841）以前不写（`qh=True`）；有年表可据者用 `die(...)`，存疑加 `q=True` 并写异文；`stubkit.dz` 负数表示公元后；
   - 末尾 `mark_built(ROSTER, built)`，再用 `addhx.add` 给已立传者补互见；
   - 重跑时要沿用本批已发的编号，不能把本批新文件当作“已立传”（见 batch153 的 MINE/IDX 写法）；
   - `S` 的关键词必须是原文里的连续字串。
5. **跑流水线**：
   ```
   python3 scripts/批次/batchNN.py
   python3 scripts/sync_roster.py && python3 scripts/reanchor.py && python3 scripts/rescan_flag.py
   ```
6. **复核全史扫描**（当场做，不留未复核）：
   - `python3 scripts/scanreview.py 列出 <编号前缀>`；
   - 写决定文件，每行“编号 互见 0,3 ; 后世 1,2”或“编号 无”：复述事迹 → 互见；评论、典故、追封、后裔、著述 → 后世；同名异人、字面误中 → 不收；
   - `python3 scripts/scanreview.py 决定 <决定文件>`；
   - 误中的互见登记到 `docs/互见排除.tsv`。检索词太泛时改检索词重跑。
7. **校验**：`scripts/tools/vchg.sh`（同步、重排、原文链接、索引、校验改动文件），必须 0 错误。大改后跑一次全量 `python3 scripts/verify.py`。
8. **说明与提交**：新规则写进 `docs/编写规范.md`；然后
   `scripts/tools/commit.sh "| batchNN | <书>卷N <篇名> |" "<书>卷N <篇名>：立传X人 …"`
   （自动在 `scripts/批次/README.md` 加一行、提交并推送 main；署名用环境变量 COMMIT_NAME/COMMIT_EMAIL/COMMIT_TRAILER）。
9. **确认网站发布**：`scripts/tools/ci_wait.sh`；失败时 `gh run view <id> --log-failed` 查原因修好。

## 汇报

中文、简短：立传几人（分组）、待立传几人、生卒或异文的取舍、需用户裁定的事项、下一卷。

## 常见坑

- “时代”须能归入 `build_site.PERIODS`（新国号先在 `PERIOD_ALIAS` 登记）；新建家族须在 `docs/家族分类.tsv` 写明类别和时期。
- `load_ids` 读全部人物表，名字会跨表撞车；同名者务必加括注。
- 年表“元年”与世家纪年常差一年，取哪个要写明依据，另一说入异文；生年须早于兄弟、子女相应年份，寿命合理（verify 检查 ≤110 岁）。
- `addhx.add` 按（定位符、前8字）去重，重跑不会重复。
- 两字字号、单谥作检索词极易误中，须逐条复核。
- 底本取自 tls-texts 的固定提交（`fetch_sources.sh` 的 TLS_PIN），不要改成跟随上游。
- 用户直接说明如何改判，用 `scripts/caiding.py 改判` 记录；GitHub Issue 不作为裁定依据。
