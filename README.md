# 企管车车队助手 · Fleet Agent

在 AI 客户端里排查保险、年检和保养到期事项，核验加油票据，分析车队费用变化。本仓库发布车队 Skill、校验脚本和客户端配置。业务查询和操作由 [企管车官方 MCP](https://ai.qiguanche.com/mcp) 根据账号权限提供。

## 安装

- **WorkBuddy**：从 [企管车官方安装页](https://qiguanche.com/tools/ai-fleet/) 打开官方应用，按照页面指引安装。首次连接请在企管车页面完成授权。
- **Claude Code / Codex**：从 [Releases](https://github.com/wk240/fleet-agent/releases) 或 [企管车官方安装页](https://qiguanche.com/tools/ai-fleet/) 下载 Skill ZIP，保留完整的 `qiguanche-fleet/` 目录。把它解压到 Claude Code 的 `~/.claude/skills/` 或 Codex 的 `~/.agents/skills/`，再按客户端运行下方命令。其他客户端可参考 [官方接入指南](https://qiguanche.com/tools/ai-fleet/agent.md)。

```sh
# Claude Code，添加后在客户端用 /mcp 授权
claude mcp add --scope user --transport http qiguanche https://ai.qiguanche.com/mcp

# Codex
codex mcp add qiguanche --url https://ai.qiguanche.com/mcp
codex mcp login qiguanche
```

其他支持 Streamable HTTP 和 OAuth 的客户端可以参考 [MCP 配置示例](configs/mcp.json)。已有同名连接时，先检查它是否指向官方地址。

安装并授权后，可以输入 **「排查未来 30 天要办理的保险、年检和保养，列出待办和档案缺项」**。有数据时，结果包含车辆、事项、日期和可核对的来源。下面是虚构台账示例。

| 车辆 | 事项 | 到期日 | 来源 |
| --- | --- | --- | --- |
| 示例车辆 A | 年检 | 2027-01-08 | 档案 A-001 |
| 示例车辆 B | 商业险 | 2027-01-15 | 保单 B-001 |
| 示例车辆 C | 保养日期待核实 | 档案缺项 | 档案 C-001 |

## MCP 能力

客户端连接官方 MCP 后，可以用工具发现查看当前账号可用的工具和参数。

| 任务 | Skill 常用工具 |
| --- | --- |
| 查询车辆和车务记录 | `query_vehicles`、`query_car_records` |
| 排查到期事项 | `analyze_expiry_warnings` |
| 分析成本与里程 | `analyze_fleet_cost_and_mileage` |

## 开发与发布

`skills/qiguanche-fleet/` 是企管车车队 Skill 的源码目录。通用规则维护在 `SKILL.md`，业务边界和场景步骤维护在 `references/`。GitHub 发行包、官网静态文件及 ZIP、WorkBuddy 连接器内的 Skill 都用本仓库的打包脚本从该目录生成。变更条目时在此处修改，再重新生成对应产物。Skill 中的 Python 脚本使用标准库。

```sh
python3 -B -m unittest discover -s tests
python3 -B scripts/check-tool-contract.py
python3 scripts/package-skill.py --zip dist/qiguanche-fleet.zip
python3 scripts/package-skill.py --zip dist/qiguanche-fleet.zip --check
```

官网工作区使用 `--website-web /path/to/websit/web` 生成同版本的在线文件和 ZIP。GitHub 是项目的维护仓库，开源许可证见 [Apache-2.0](LICENSE)。

### 提审 WorkBuddy 市场技能

```sh
python3 scripts/package-skill.py --zip dist/workbuddy/qiguanche-fleet.zip --workbuddy
python3 scripts/package-skill.py --zip dist/workbuddy/qiguanche-fleet.zip --workbuddy --check
```

在 WorkBuddy 开放平台的「发布管理 → 技能」上传 ZIP，核对展示名称「企管车-车辆管理专家」和版本。市场展示分类选「办公协同」，服务类目选「工具 → 办公」。确认信息时上传企管车官方 Logo，使用 512×512 像素且不超过 500 KB 的 PNG 或 JPG。总仓内的品牌原图位于 `ai-server/connectors/workbuddy/brand/logo-1024.png`。提交后在技能列表查看审核进度。 [WorkBuddy 技能管理](https://open.workbuddy.cn/skill/all)

### 更新 MCP 契约快照

1. 在 AI Server 提交工具契约变更。工具改名、删除或参数发生变化时，先检查并更新 Skill 中的引用和使用说明。
2. 在总仓工作区的 `fleet-agent/` 下生成并审查快照。脚本只提取 Skill 引用的工具名称、说明和输入 schema，并记录 AI Server 的来源提交。引用的工具缺失时，脚本报错并保留原快照。

   ```sh
   python3 -B scripts/check-tool-contract.py --contract ../ai-server/src/mcp_contract.json --update
   git diff -- contracts/mcp-tool-contract.json
   ```

3. 核对参数与 Skill 文档后，运行下面的命令，再提交快照和相应的 Skill 变更。CI 使用仓库里的快照运行检查。

   ```sh
   python3 -B scripts/check-tool-contract.py --contract ../ai-server/src/mcp_contract.json
   python3 -B -m unittest discover -s tests
   ```
