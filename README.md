# 二十五史人物传

为二十五史（二十四史 + 《清史稿》）中出现的**每一个人**单独立一篇纪传体传记。哪怕此人只出现一句话，也为他立传。

**在线查询：https://yuanqingfei.github.io/25history/**（每次推送后由 GitHub Actions 自动构建）

全部内容用简体中文（底本用繁体精校本，自动转简，繁体原本保留备查）。

核心原则：**传记正文只用史书原文**。只有一个人用到的原文直接写在他的传里；被几个人共用的原文只存一份，传记里写“定位符”（书·卷·段＋起止字），点击即跳到 原文/ 中的对应段落。同一段原文被多人引用时只有一份，由脚本展开成可读的传记。AI 只负责“找、选、排”，不负责“写”。

## 目录

```
人物/<首见书>/<姓名>.md        每人一篇传记
人物/<首见书>/_<篇名>人物表.tsv  按卷整理的人物名单与立传进度
家族/<姓氏>（<郡望>）.md         家族世系
原文/<书>/<卷>.md               底本可浏览版（自动生成，每段带锚点，定位符点击即达）
底本/维基文库/                  由 GitHub Actions 从维基文库下载的原始文件
索引/段落人物.tsv               每段原文涉及哪些人（自动生成）
docs/编写规范.md                传记格式、品评分类、消歧规则
docs/底本说明.md                底本来源与已知问题
scripts/fetch_sources.sh        获取底本到 sources/（不入库）
scripts/find.py                 检索人名，直接给出定位符；“史记+”表示本书及相邻史书
scripts/build_site.py           生成静态网站到 _site/（搜索索引由 Pagefind 生成）
scripts/needed_books.py         列出构建所需的书
scripts/scan.py                 全史扫描：检索首见书之后的全部史书，供整理“后世”一节
scripts/verify.py               校验全部定位符和字段（提交前必须通过）
scripts/render.py               展开成全文传记，输出到 build/
scripts/reanchor.py             规范化引文：独用写原文、共享写定位符，生成链接
scripts/index.py                生成段落→人物反向索引
scripts/build_yuanwen.py        生成 原文/
scripts/import_tls.py           导入 TLS 底本
scripts/import_tables.py        从维基文库补入 TLS 缺失的表格
scripts/duijiao.py              对校：主底本与备选底本逐卷比对（结果在 docs/对校/）
scripts/bulou.py                据对校结果从备选本生成补漏候选
scripts/jiaokan_jian.tsv        简体阶段校勘记
scripts/louzi.tsv               底本漏字、乱码补正表（scripts/apply_louzi.py 应用，scripts/tools/louzi.py 查漏）
scripts/migrate.py              更换底本后迁移定位符
scripts/jiaokan.tsv             底本校勘记
scripts/neighbors.tsv           每部书必查的相邻史书
scripts/leizhuan.tsv            类传→默认品评
```

> 接手开发的 AI 或协作者：先读 [HANDOFF.md](HANDOFF.md)。

## 用法

```bash
./scripts/fetch_sources.sh                 # 获取已用到的底本（全部：fetch_sources.sh 全部）
python3 scripts/find.py 史记+ 范增 亚父      # 检索史记及相邻的汉书
python3 scripts/verify.py                   # 校验（提交前必须通过）
python3 scripts/回归.py                     # 回归测试：已改正的错误不得重犯（提交前必须通过）
python3 scripts/render.py                   # 生成可读传记到 build/
python3 scripts/build_yuanwen.py            # 重新生成 原文/
```

## 进度

| 书 | 状态 |
|---|---|
| 史记 | 已完成，4101 人，已品评 |
| 汉书 | 已完成，3188 人，已品评 |
| 后汉书 | 本纪、列传已完成（志不在底本中），3612 人，已品评 |
| 三国志 | 已完成，2210 人，已品评 |
| 晋书 | 已完成，6983 人，全部已品评 |
| 宋书以下 20 部 | 未开始 |
| 家族 | 772 个 |
| 底本 | 25 部主底本已全部确定并可获取（`scripts/dibens.tsv`）：19 部用 TLS 中华书局点校本（其中旧唐书、新唐书、元史缺卷由维基文库补足），周书、宋史、明史、清史稿用维基文库。详见 docs/底本说明.md |

《左传》《国语》《战国策》计划作为“补编”另行处理；《资治通鉴》不作为来源，只用作互见参证。

## 数据接口

网站附带静态 JSON 数据接口，程序和 AI 都可直接读取，无需安装：

| 接口 | 内容 |
|---|---|
| [`api/index.json`](https://yuanqingfei.github.io/25history/api/index.json) | 说明、字段含义、计数、各接口地址、家族列表、已收原文卷 |
| `api/people.json` | 人物索引（列名见 `cols`），按名、别称查编号 |
| `api/p/{编号}.json` | 人物：元数据、正文（原文引文附定位符）、后世、互见、家族 |
| `api/y/{书}/{卷三位数}.json` | 原文分段，段号与定位符一致（如 `api/y/史记/006.json`） |
| `api/f/{家族名}.json` | 家族：成员、世代、关系 |

另有 [`llms.txt`](https://yuanqingfei.github.io/25history/llms.txt)：写给 AI 的简要用法说明（怎样找人、取原文、读定位符、注明出处）。

授权：数据 CC BY-SA 4.0，代码 MIT，详见下节“许可”。

## 许可

本仓库分两种许可：

- **代码**：`scripts/` 及 `.github/workflows/` 中的程序，用 [MIT 许可](scripts/LICENSE)。
- **其余内容**：人物传、原文、家族、索引、文档、网站与数据接口等，用 [CC BY-SA 4.0](LICENSE)（知识共享 署名—相同方式共享 4.0 国际）。原文底本来自 TLS（Thesaurus Linguae Sericae）与维基文库，本身即为 CC BY-SA 4.0。

转用内容请注明出处“二十五史人物传 https://github.com/yuanqingfei/25history”，衍生作品须以相同许可发布。
