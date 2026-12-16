# 二十五史人物传 MCP 服务器

让 AI（Claude 等支持 MCP 的客户端）直接查询本项目的人物传与史书原文，回答时可附可核对的出处（如“史记·6·81”）。只读，不改任何数据。

## 工具

| 工具 | 用途 |
|---|---|
| `search_people` | 按姓名、别称、编号查人；可按书、卷、品评、身份、时代筛选 |
| `get_biography` | 取某人的传：元数据（生卒、品评、异文等）、正文原文（分节、按时间）、品评依据、互见、后世、全史扫描；长传分页 |
| `get_passage` | 按定位符取原文段落，如 史记 卷6 第81段 |
| `get_family` | 取家族世系（世代、父母、存疑关系） |
| `about` | 字段含义、授权、收录规模 |

## 安装与连接（本地）

需要 Python 3.10+：

```bash
pip install mcp            # 可选：pip install opencc-python-reimplemented（繁体查询）
git clone https://github.com/yuanqingfei/25history.git
```

在 Claude Desktop 的配置文件 `claude_desktop_config.json` 里加入（路径改成你的实际路径）：

```json
{
  "mcpServers": {
    "25history": {
      "command": "python3",
      "args": ["/你的路径/25history/mcp_server/server.py"]
    }
  }
}
```

重启 Claude Desktop 后即可提问，例如：“赵高是怎么死的？请引原文。”“史记卷7 里品评为小人的人有哪些？”

服务器默认从线上网站读取数据（`https://yuanqingfei.github.io/25history/api/`），不需要本地构建。若要用本地刚构建的数据：
设环境变量 `ERSHIWU_API=/你的路径/25history/_site/api`（先运行 `python3 scripts/build_site.py`）。

## 远程部署

`python3 server.py --http 8000` 以 Streamable HTTP 方式运行（端点 `/mcp`），可部署到任何能跑 Python 的主机，
用户在支持自定义连接器的客户端里填入网址即可使用。

## 数据接口

服务器读取的是网站随附的静态 JSON 接口，也可直接使用：

- `api/index.json`：说明、授权、字段含义、各接口
- `api/people.json`：人物索引
- `api/p/<编号>.json`：人物
- `api/y/<书>/<卷三位数>.json`：原文分段
- `api/f/<家族名>.json`：家族

授权：CC BY-SA 4.0（底本 TLS、维基文库同此授权），转用请注明“二十五史人物传”。

本 MCP 服务器代码用 MIT 许可（见 LICENSE）；它提供的数据为 CC BY-SA 4.0（见仓库根目录 LICENSE）。
