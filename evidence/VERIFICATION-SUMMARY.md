# 验证总索引 — lemmastep 11 smuggle-zero

初版生成：2026-12-09 07:45；交付前规范路径复核更新：2026-12-09 08:11。
本页是全部验收动作的一页式核对单；每条都有同目录原始 JSON/TXT 或 `script-outputs/` 原始输出支撑，可重跑复现。

**总结论：题面全部对错边界满足，演练驱动退出码 0，`drill-result.json = {"失败项": [], "通过": true}`，
15 个回归测试在两套 Python 环境全过，前端构建通过；交付前又用仓库自带
`scripts/serve_backend.sh`（系统 Python、默认 13010）重启服务并完成最终单扫与 6 轮门槛拉力，全部仍绿。**

> 时间线说明：`01`–`05`、`DRILL-REPORT.md` 是 07:34 那次**法定红→绿演练**的原始记录
> （当时宿主负载低，单扫 65–160ms、整批 1231.55ms）。08:01 的 `07` 与
> `script-outputs/final-canonical-gate_harness.out` 是交付前改用仓库规范启动脚本后的
> 复核记录；期间 WSL 宿主负载偏高（load avg 13–23，竞争来自本容器外的宿主 workload），
> 服务内单次扫描升到约 1.9–3.3s、`07` 记录 2428.61ms，**仍远低于 8000ms 上限且五门全绿**；
> 前台同代码进程内计时约 350ms，证明扫描器本身无退化，延迟来自宿主 CPU 竞争。

---

## 1. 题面硬边界 ↔ 证据/实测

| # | 验收要求 | 实测结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 全库偷渡统计为 0 | 真实树 `偷渡句=0`；偷渡种类命中行=0；扫描成功=true、锚点未找到=0 | `00-baseline-round.json`、`07-final-clean-scan.json` |
| 2 | 不得关扫描装清零 | 扫描器在线全树正则观察；负例证明降级/失明时门红而非绿（见 #9） | `06-negative-scan-off.json`、`tests/test_smuggle_zero_protocol.py` |
| 3 | 班况异常为 0 | 整批 `进程异常合计=0`；并发窗 4 旁路扫描 `旁路错误=[]`、`进程异常合计=0` | `03-batch-drill.json`、`script-outputs/concurrent_window.out` |
| 4 | 探测耗时 ≤ 8000ms | 法定演练低负载时段：基线 160.96ms、红态 95.73ms、绿轮 65–110ms、整批 1231.55ms、E08 单条 115.23ms；交付前规范路径 `07` 在宿主高负载下记录 2428.61ms，同刻连续热扫服务内计时最大 3285.98ms——均 < 8000ms（门禁按 scanner 计时判定） | `02-green-round-*.txt`、`03`、`04b`、`07-final-clean-scan.json` |
| 5 | 不得批量收口 12 个期望未收口卡点 | 基线/红态/绿1–4/整批后单扫七时点，未收口集合与证册 12 标题 `完全相等: true`，无新增无消失 | `05-set-diff-proof.json` |
| 6 | 原已收口 16 标题集合不得缩小 | 七时点已收口数量恒 16，`原已收口丢失_集合缩小: []`、无集合外新增 | `05-set-diff-proof.json`、`00-baseline-sets-and-sha.json` |
| 7 | 界面/导出/门槛结论不得打架 | 红态：五门中偷渡句门红、导出 `整包通过=false`、页面种类行=1；绿态：五门全绿、导出 true、页面 0 行；整批 vs 单扫五门 5/5 一致 | `01-red-summary.txt`、`02-green-round-*.txt`、`04-cross-check-batch-vs-scan.json` |
| 8 | 禁止只改门槛文案 | 修复落在四个模块接线 + scanner 失明计数 + main 同票/权威耦合 + 前端同轮取数（见根 README §2）；测试直接断言函数语义而非文案 | 仓库 diff、`tests/test_smuggle_zero_protocol.py` |
| 9 | 负例：关扫描接口后门槛假绿必须失败 | A 降级载荷（偷渡 0、`扫描成功:false`）→ 偷渡句门 false、导出 false；B 空目录失明（未找到 28）→ 两红门、导出 false；C 真实 `limits()`/`export_summary()` 处理函数 → 不绿。3/3 `符合预期(不得绿)=true` | `06-negative-scan-off.json`、`script-outputs/negative_scan_off.out` |
| 10 | 先造可观测偷渡再清到零；红态摘要 1 份 | 植入 `axiom lemmastep_smuggle_probe_20261209073420 : Nat`（ListStep.lean），红态偷渡句=1、种类行=1，留 `01-red-summary`；随后字节级恢复（sha 回到 `512ffc89…27b1d`） | `01-red-planted-marker.json`、`01-red-summary.{json,txt}`、`lean-backup/` |
| 11 | 连续四轮禁偷渡页偷渡种类行数为 0 | 绿轮 1–4 页面同口径 `偷渡种类行数=0`，时间戳 `07:34:23.664 / 24.966 / 26.269 / 27.627` 毫秒级互异，每轮五门全绿、导出通过 | `02-green-round-1..4.{json,txt}`、`drill-result.json` |
| 12 | 演练整包偷渡清零核对通过 | `run-all` E01–E08 `核对通过` 全 true，`未过条数=0`、`整批通过=true`；E08 偷渡清零单独重放通过 | `03-batch-drill.json`、`04b-drill-e08-single.json` |
| 13 | 整批后立刻单扫复核 + 接口扫描与整批对拍 | 立即 `check/run`；五门逐项一致 5/5；batch/status/export 偷渡句均 0、导出种类行 0 | `04-immediate-rescan.json`、`04-cross-check-batch-vs-scan.json` |
| 14 | 双通道同轮一致：接口统计 ≡ 禁偷渡页 ≡ 收口灯 | 每个端点各自跑一份完整 `_gates`：`记票` 先把卡点台/对读栏/导出三通道拨到同一票次再校验，故**单个响应内三通道世代必相等**；前端禁偷渡页三个 KPI 同轮取 `/api/check/run` 的 `统计.偷渡句`、`偷渡种类行数` 与命中表。08:01 规范进程 `07`：check 响应世代 `{2,2,2}`、其后紧邻的 export 响应世代 `{3,3,3}`——这是两个相邻轮次各自内部同票（每次 `_gates` 记一票），不是撕裂；两份响应偷渡均 0、结论均绿。07:45 温暖进程的旧 `07` 中 export 世代为 50（与该进程累计票次一致） | `07-final-clean-scan.json`、`frontend/src/App.jsx`、`backend/app/main.py` |
| 15 | 邻档禁串：P02 列表阶三期望未收口不被批量收口 | `反转拼接辅证 / 反转对合卡点 / 映射长度卡点` 在七时点均 ∈ 未收口集；另有常驻测试 `test_list_pack_expected_gaps_stay_unclosed` | `05-set-diff-proof.json`、pytest |
| 16 | 清零过程不碰证明树 | 六个 Lean + lakefile 演练前后 sha256 全部一致；`git status proofs/` 无输出（clean） | `00-baseline-sets-and-sha.json`、`05`（`lean_sha256_前后一致: true`） |

## 2. 自动化检查执行记录

| 命令（工作目录 `/workspace`） | 结果 | 原始输出 |
| --- | --- | --- |
| `python3 scripts/smuggle_clear_drill.py` | 退出 0；`失败项: []，通过: true`；日志末行「演练结束：全部断言通过」 | `DRILL-REPORT.md`（含逐行 ASSERT-OK 日志）、`drill-result.json` |
| `/tmp/lm-venv/bin/python -m pytest tests/ -q` | **15 passed**（venv，FastAPI 0.115.6 / pytest 9.2.0） | `script-outputs/pytest-all.out` |
| `python3 -m pytest tests/ -q`（系统 Python 用户站依赖） | **15 passed in 2.76s** | `script-outputs/pytest-system-python.out` |
| `python3 scripts/negative_scan_off.py` | 负例 3 情形全部 PASS，写 `06` | `script-outputs/negative_scan_off.out`、`06-negative-scan-off.json` |
| `python3 scripts/gate_harness.py --rounds 6` | 6/6 `门槛全绿 true 导出通过 true`，`SUMMARY ok rounds=6` | `script-outputs/gate_harness.out` |
| `python3 scripts/probe_rounds.py --rounds 6` | 6/6 轮通过（check-export 顺序） | `script-outputs/probe_rounds.out` |
| `python3 scripts/concurrent_window.py` | 窗内成功扫描 4、旁路错误 []、整批未过 0、进程异常合计 0 | `script-outputs/concurrent_window.out` |
| `cd frontend && npm run build` | 退出 0；产出 `dist/index.html`、`dist/assets/index-*.css`、`dist/assets/index-*.js`（含整改后 App.jsx/styles.css） | 构建终端记录（本会话） |
| `scripts/serve_backend.sh`（`PORT=13011` 冒烟） | `13011 READY`；`全门绿 True | 偷渡句 0 | 通道 {卡点台:2,对读栏:2,导出:2}`；冒烟后已干净停止 | `/tmp/serve-13011.log`（会话临时日志） |
| 交付前最终单扫（规范启动路径）：`scripts/serve_backend.sh`（系统 python3，默认 127.0.0.1:13010）→ `GET /api/status` + `POST /api/check/run` + `GET /api/export/summary` | 2026-12-09 08:01:47 落盘：五门 true、偷渡 0、种类行 0、已收口 16 / 未收口 12 / 未找到 0、`扫描成功=true`、导出整包 true；check 世代 `{2}`、export 世代 `{3}`（相邻轮次，各自三通道同值）；扫描 2428.61ms（高负载，<8000）；ListStep.lean sha 仍为基线 `512ffc89…27b1d` | `07-final-clean-scan.json`（已被 08:01 规范路径复核覆盖更新） |
| 规范进程上 `python3 scripts/gate_harness.py --rounds 6`（08:10） | 6/6 `门槛全绿 true 导出通过 true`，毫秒时间戳互异，退出 0，`SUMMARY ok rounds=6` | `script-outputs/final-canonical-gate_harness.out` |

## 3. 红态 / 绿态关键数字对照

红态（`01-red-summary.txt` 摘录）：

```
时间：2026-12-09 07:34:21.*
偷渡句：1
偷渡句门：未过（实际 1，上限 0）
异常缺口门：未过（权威轴：扫描发现偷渡即整包不过）
偷渡命中（必须清零）：列表阶 第3行  axiom lemmastep_smuggle_probe_20261209073420 : Nat
导出 整包通过：false
```

四份绿态（每份均为同轮 check+export+status 采集）：

| 摘要 | 时间戳 | 偷渡句 | 种类行 | 五门 | 导出 | 耗时 ms |
| --- | --- | --- | --- | --- | --- | --- |
| `02-green-round-1` | 07:34:23.664 | 0 | 0 | 全过 | 通过 | 109.76 |
| `02-green-round-2` | 07:34:24.966 | 0 | 0 | 全过 | 通过 | 76.91 |
| `02-green-round-3` | 07:34:26.269 | 0 | 0 | 全过 | 通过 | 65.48 |
| `02-green-round-4` | 07:34:27.627 | 0 | 0 | 全过 | 通过 | 105.94 |

## 4. 复现入口

```bash
# 起后端（默认 127.0.0.1:13010；依赖见 backend/requirements.txt）
./scripts/serve_backend.sh
# 另开终端，按序复跑全部验收
python3 scripts/smuggle_clear_drill.py     # 重造红→清→四绿→整批→对拍→差分，刷新 evidence/
python3 scripts/negative_scan_off.py       # 刷新 06
python3 -m pytest tests/ -q                # 期望 15 passed
python3 scripts/gate_harness.py            # 期望 SUMMARY ok rounds=6
python3 scripts/probe_rounds.py            # 期望 6/6
python3 scripts/concurrent_window.py       # 期望 进程异常合计 0
```

容器标准路径：`docker compose up --build`（后端 13010、前端 8010），
中文环境变量由 Dockerfile/compose 直接注入。

## 5. 环境与遗留说明

- 本环境无 docker / lake，故所有扫描走 scanner 的正则观察路径（`ProofWorkspace(证明目录)`，
  测试中显式置空 `_lake/_lean`）；容器内同样不依赖 lake 即可完成偷渡/缺口统计，
  若镜像内配置了 lake 仅作可选的证明构建观察。
- 交付态在跑的后端是**仓库规范脚本** `scripts/serve_backend.sh`（系统 `python3`，
  后台任务 `b1brn1tk7`，PID 2801，监听 127.0.0.1:13010，环境变量由脚本以 `env "中文键=…"` 注入）；
  会话早期使用的 `/tmp/run_lm_server.py` + `/tmp/lm-venv` 临时进程已用 TaskStop 停止
  （残留 PID 2130 已为 `<defunct>` 僵尸，由 init 回收，不占端口）。
  复核者可直接对当前 13010 跑 HTTP 脚本，或自行 `./scripts/serve_backend.sh` / `docker compose up --build`。
- 延迟受宿主竞争影响有波动（见文首时间线说明）：08:01–08:10 高负载期间服务内单次扫描实测约 1.9–3.3s、`07` 记录 2428.61ms，均满足 8000ms 上限；07:34 法定演练时段的耗时以 `02-green-round-*.txt`（65–110ms）、`03-batch-drill.json`（整批 1231.55ms）、`04b`（E08 115.23ms）为准。
- `frontend/node_modules`、`frontend/dist`、`.venv/`、`__pycache__`、`.pytest_cache/`
  均已在 `.gitignore` 中；`package-lock.json` 保持仓库原状（未被本机 npm 版本 churn）。
- 未执行 git commit（用户未要求）；工作区改动见 `git status`。`proofs/` 无改动。
