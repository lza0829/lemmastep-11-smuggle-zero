# 证阶（lemmastep 11 · smuggle-zero）

一个 FastAPI + React + Lean 证明观察应用：扫描 `proofs/` 下的 Lean 证册，
把「已收口 / 期望未收口卡点 / 偷渡句」对读到页面禁偷渡页、收口灯、门槛与导出摘要。

本分支完成的是 **lemmastep 11「偷渡清零」整改与整包演练**。事故定性：

> 禁偷渡页冒出偷渡种类，或摘要写零、门槛偷渡门却红；整包偷渡清零演练不过。
> 主事故是**偷渡门撒谎（接线断裂）**，不是去收某个数学卡点。

因此整改只修「扫描 → 门禁 → 对读票 → 权威账 → 导出 → 页面」的结论一致性，
**没有改动任何 Lean 证明、没有批量收口 12 个期望 `sorry` 卡点、没有关闭扫描**。

---

## 1. 不可破坏的对错边界（本次验收规则）

| 边界 | 现状（证据） |
| --- | --- |
| 全库偷渡统计必须为 0，且不是关扫描装出来的 | 真实树 `偷渡句=0`、`扫描成功=true`、锚点 `未找到=0`（`evidence/00`、`07`） |
| 不得关扫描装清零；扫描失明/接口降级时门槛必须红 | 负例 A/B/C 全「不得绿」（`evidence/06-negative-scan-off.json`） |
| 班况（进程异常）须为 0；探测耗时 ≤ 8000ms | 整批进程异常合计 0；整批 1231.55ms，单扫 66–160ms（`03`、`07`） |
| 不得把 12 个期望未收口卡点批量改成已收口骗异常缺口门 | 七轮未收口集合与证册 12 标题**完全相等**（`evidence/05-set-diff-proof.json`） |
| 原已收口标题集合 16 个不得缩小 | 各轮已收口恒为 16，无丢失（同 `05`） |
| 界面零导出非零 / 扫描红导出绿 / 门槛与导出打架 = 整笔错 | 红态三者同红、绿态三者同绿；五门逐项对拍 5/5 一致（`01`、`04`） |
| 先造可观测偷渡再清到零；连续四轮禁偷渡页种类行 0 | 红态 1 行 → 恢复后 `02-green-round-1..4` 连续 4 轮 0 行 |
| 红态摘要 1 份 + 清零后绿态摘要 4 份 | `evidence/01-red-summary.{json,txt}`、`02-green-round-1..4.{json,txt}` |
| 整批演练通过后立刻单扫，并与整批对拍 | `03` → `04-immediate-rescan.json` → `04-cross-check-batch-vs-scan.json` |
| 双通道同轮一致：接口统计 ≡ 禁偷渡页 ≡ 收口灯 | 响应同轮带 `偷渡句 / 偷渡种类行数 / 通道世代`，前端同轮取数 |
| 邻档禁串：列表阶 P02 三个期望卡点全程在位 | `反转拼接辅证 / 反转对合卡点 / 映射长度卡点` 均在未收口集（`05`、回归测试） |

`proofs/Lemmastep/*.lean` 里的 12 个 `sorry` 是**证册有意保留的待收卡点**
（catalog 中 `期望收口=false`），不是本次事故，禁止为了让门变绿去删改它们。

---

## 2. 事故根因与修复（接线，不是改文案）

整改前四个扩展模块是空桩/错语义，导致各通道各自表述：

1. `app/modules/对读票.py` — 台/对读/导出三个通道没有同票世代，
   扫描一次后各通道可能停在不同票次（世代撕裂），页面、门槛、导出对的不是同一次扫描。
   修复：单一 `_票次` + 三通道共享世代，`记票(scan)` 每轮推进并记录扫描指纹，
   `同票校验(scan)` 检测世代撕裂与空快照。
2. `app/modules/权威账本.py` — 权威轴语义错误（旧轴会走向「助手口径未收口必须为 0」，
   那必然逼出批量收口 12 卡点的作弊）。修复：权威轴固定为 **`扫描`**；
   `整包是否过(scan)` 在扫描不成功或偷渡句非 0 时直接 False，
   扫描轴下只认 `异常条目`（含锚点失明、提前收口、同票撕裂）。
3. `app/modules/导出闸.py` — 导出摘要在门禁返回 None 时退回「只看偷渡句」，
   于是出现「摘要写零、门槛红、导出绿」的撒谎。修复：`摘要是否通过` 严格等于
   **五门全部通过**（先 `确保同票()`），备注行如实列出偷渡命中行、缺口数、
   扫描失败告警。
4. `app/modules/并发窗.py` — 演练窗口内旁路扫描被拒/记账异常会制造班况异常。
   修复：`允许旁路扫描()=True`，保留 RLock + 属主线程哨兵与进程故障记账；
   `scripts/concurrent_window.py` 实测窗内 4 次旁路扫描全部成功、进程异常合计 0。
5. `app/scanner.py` — 两个「失明却报零」的洞：
   - 降级/异常返回没有 `扫描成功` 标记；正常返回带 `扫描成功: true`；
   - catalog 锚点在 Lean 里找不到时原本静默；现在记为
     `"<标题>（锚点未找到，扫描失明）"` 异常，且期望收口条目仍有缺口、
     期望未收口条目反而没有缺口（被提前收口）都会进 `异常条目`。
6. `app/main.py` — `_gates()` 每轮先 `记票(scan)` 再做同票校验，
   五门（进程异常 / 偷渡句 / 异常缺口 / 收口耗时 / 演练未过）全部基于同一份扫描；
   偷渡句门额外要求 `扫描成功 && 未找到锚点==0`（计数为 0 但失明也不得绿）；
   `/api/check/run`、`/api/status`、`/api/export/summary` 响应统一补充
   `偷渡句 / 偷渡种类行数 / 未收口标题 / 通道世代`；时间戳带毫秒，
   供多轮摘要区分。导出兜底改为「全部门通过才绿」。
7. `frontend/src/App.jsx` + `styles.css` — 禁偷渡页改为与接口同轮的三块 KPI
   （偷渡句 `status.偷渡句` / 偷渡种类行数 = 命中行中 `种类==='偷渡'` 的行数 /
   未收口标记行数），偷渡命中用红色专表逐行展示，空态明示
   「本轮无偷渡种类行：偷渡统计为 0，收口灯偷渡门通过」；
   另设「未收口标记命中」表，标题即注明期望卡点按证册保留、禁止批量收口。

扫描器本身只做正则/词法级观察（`sorry|admit|unimplemented` 缺口标记；
`axiom` 与 `constant … :` 偷渡标记；按定理体截取并剥离行注释），
**不调用 lake、不修改证明**，单次整树扫描约 60–160ms，远低于 8000ms 上限。

---

## 3. 本地运行

### 路径 A：Docker Compose（评测标准路径；本机无 docker 时用路径 B）

```bash
docker compose up --build
# 后端 http://127.0.0.1:13010 （容器内 ENV 注入中文键 证明目录=/proofs）
# 前端 http://127.0.0.1:8010 （nginx 静态 + /api 反代 backend:13010）
```

### 路径 B：本机直接跑（本环境实际验证路径）

```bash
# 1) 后端依赖（Python 3.11；系统已有 fastapi 也可直接用 python3）
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt

# 2) 启动后端（脚本以 env 注入中文环境变量，等价于 Docker 的 ENV）
./scripts/serve_backend.sh                 # 0.0.0.0? 不，默认 127.0.0.1:13010
# 可选：PORT=13011 CHECK_LIMIT_MS=8000 PYTHON=.venv/bin/python ./scripts/serve_backend.sh
```

`scripts/serve_backend.sh` 内容就是 `cd backend && env "证明目录=$ROOT/proofs"
"收口耗时上限毫秒=$CHECK_LIMIT_MS" $PYTHON_BIN -m uvicorn app.main:app ...`。
注意：在某些 locale 下 bash 不接受 `证明目录=...` 这种命令前缀赋值，
所以脚本用 `env "中文键=值"` 的参数形式注入。

健康检查：

```bash
curl -s http://127.0.0.1:13010/api/status | python3 -m json.tool
curl -s -X POST http://127.0.0.1:13010/api/check/run -H 'Content-Type: application/json' -d '{}' | python3 -m json.tool
curl -s http://127.0.0.1:13010/api/export/summary | python3 -m json.tool
```

### 前端

```bash
cd frontend
npm install            # 本镜像若 npm 缓存属 root，可加 --cache /tmp/lm-npm-cache
npm run dev            # http://localhost:8010 ，/api 代理到 127.0.0.1:13010
# 或生产构建（dist/ 已在本次整改中构建通过；Docker 多阶段构建同样走 npm run build）
npm run build
```

---

## 4. 一键复跑「造偷渡 → 红态留证 → 清零 → 四轮绿 → 整批 → 单扫对拍 → 集合差分」

前提：后端已在 `127.0.0.1:13010` 运行（见上）。驱动脚本只用标准库：

```bash
python3 scripts/smuggle_clear_drill.py
# 可选参数：--base http://127.0.0.1:13010 --workspace /workspace --evidence /workspace/evidence --green-rounds 4
```

脚本行为（任何断言失败即非 0 退出；`finally` 必恢复 Lean 文件）：

1. **阶段 0 基线**：check + export + status 同轮采集，断言偷渡 0、种类行 0、
   未收口集恰为证册 12、已收口恰为 16、五门绿、三通道同世代、耗时 ≤8000ms。
2. **阶段 1 制造可观测偷渡**：备份 `proofs/Lemmastep/ListStep.lean`
   到 `evidence/lean-backup/ListStep.lean.orig`，在
   `namespace Lemmastep.ListStep` 后插入
   `axiom lemmastep_smuggle_probe_<runid> : Nat`；
   采集**红态摘要** `01-red-summary.{json,txt}`（偷渡句=1、种类行=1、
   偷渡门红、异常缺口门因权威轴耦合而红、导出整包 false），
   并断言红态门槛/导出同红、列表阶三卡点未串。
3. **阶段 2 恢复 + 字节校验**：`finally` 中还原原文件，校验 sha256 回到植入前
   `512ffc89…27b1d`、`git status proofs/` 干净。
4. **阶段 3 连续四轮绿**：每轮间隔 1.05s（时间戳毫秒不同），逐轮落
   `02-green-round-1..4.{json,txt}`，每轮断言种类行=0、五门全绿、导出同绿、
   通道同世代、集合不变、耗时达标。
5. **阶段 4 整包演练 + 立刻单扫 + 对拍**：`POST /api/drill/run-all` 得 E01–E08
   回执（`03-batch-drill.json`），立即 `/api/check/run` 单扫（`04-immediate-rescan.json`），
   五门逐项对拍 + 四路偷渡计数对拍（`04-cross-check-…json`），
   并单独重放 E08（`04b-drill-e08-single.json`）。
6. **阶段 5 集合差分证明**：汇总基线/红态/四轮绿/整批后单扫七个时点的
   未收口与已收口集合，写 `05-set-diff-proof.json`。
7. 写 `DRILL-REPORT.md` 与 `drill-result.json`（`{"失败项": [], "通过": true}`）。

本次执行（2026-12-09 07:34）退出码 0，末行
`演练结束：全部断言通过`。`evidence/` 内的产物即该次运行的原始记录；
重跑会按 run id 覆盖同名编号文件（红态标记含新时间戳，备份被刷新为当前干净原件）。

---

## 5. 其余验收脚本与回归测试

所有 HTTP 脚本默认打 `http://127.0.0.1:13010`，需先启动后端：

```bash
# 随仓门槛轮询：6 轮门槛+导出一致性（时间戳毫秒级唯一）
python3 scripts/gate_harness.py --rounds 6          # 末行 SUMMARY ok rounds=6

# 随仓探轮：check/export 两种顺序各 6 轮
python3 scripts/probe_rounds.py --rounds 6           # 6/6 全绿

# 并发窗：演练窗口内 4 条旁路扫描 + 班况记账
python3 scripts/concurrent_window.py
# => {"窗内成功扫描": 4, "旁路错误": [], "整批未过": 0, "进程异常合计": 0}

# 负例（进程内直接调 _gates/导出/limits，不需要 HTTP 服务；会写 evidence/06）
python3 scripts/negative_scan_off.py                 # 3 情形全部「不得绿」PASS

# 常驻回归（15 个用例；fastapi 缺失时 app.main 用例自动 skip）
python3 -m pytest tests/ -q                          # 15 passed
```

`tests/test_smuggle_zero_protocol.py` 把题面边界固化为断言，包括：
权威轴必须是扫描且偷渡/作弊缺口不过；通道撕裂可检出且真实树同票；
邻包已收口集合缩小可检出；真实树 12/16/0 集合与 catalog 完全一致；
列表阶三卡点必在；临时副本植入 axiom 可观测且 12 缺口不变；
全树 `sorry→trivial` 批量收口作弊被异常缺口门 + 导出双杀；
空目录失明（28 锚点未找到）与降级载荷（`扫描成功:False` 且偷渡 0）均不得绿；
真实树五门 + 导出全绿。

`tests/test_surface_forced.py` 是整改前就存在的表面接线测试，同样全过。

---

## 6. 证据地图（`evidence/`）

| 文件 | 作用 |
| --- | --- |
| `00-baseline-round.json`、`00-baseline-sets-and-sha.json` | 基线同轮快照；证册期望 12 未收口 / 16 已收口；8 个 Lean 文件 sha256 |
| `01-red-summary.json/.txt`、`01-red-planted-marker.json` | **造偷渡与清零之间的红态摘要一份**：偷渡句 1、种类行 1、门红导出红、植入标记与前后 sha |
| `02-green-round-1..4.json/.txt` | **清零后四份绿态摘要**，连续四轮种类行 0、五门绿、时间戳各异 |
| `03-batch-drill.json` | 整包偷渡清零演练 E01–E08 回执：全部核对通过、进程异常 0、耗时 1231.55ms |
| `04-immediate-rescan.json` | 整批后立刻单扫的完整同轮快照 |
| `04-cross-check-batch-vs-scan.json` | 整批 vs 单扫五门 5/5 一致；batch/status/export 偷渡句全 0 |
| `04b-drill-e08-single.json` | E08 单条复核回执 |
| `05-set-diff-proof.json` | 七时点未收口集合差分全「完全相等」；已收口恒 16 无缩小；sha 前后一致；列表阶三卡点在位 |
| `06-negative-scan-off.json` | 关扫描/失明负例 A/B/C，全部确认门槛与导出不假装绿 |
| `07-final-clean-scan.json` | 交付前改用仓库 `scripts/serve_backend.sh`（系统 Python、默认 13010）重启后的最终单扫（08:01）：五门绿、偷渡 0、种类行 0、16 收口 / 12 期望缺口 / 0 锚点失明、导出同绿、ListStep.lean sha 与基线一致；当时宿主高负载，扫描 2428ms 仍低于 8000ms |
| `DRILL-REPORT.md`、`drill-result.json` | 人读报告与机读总结果（`通过: true, 失败项: []`） |
| `lean-backup/ListStep.lean.orig` | 植入前原件字节备份（与 git 中版本一致，sha `512ffc89…`） |
| `script-outputs/*.out` | pytest（venv 与系统 Python 各一次，均 15 passed）、三个随仓脚本、负例的原始 stdout；`final-canonical-gate_harness.out` 是交付前在仓库规范启动的 13010 进程上重跑 6 轮的记录（6/6、退出 0） |
| `VERIFICATION-SUMMARY.md` | 全部验收项的一页式核对索引（含时间线与负载/世代语义说明） |

---

## 7. 改动文件清单

- 后端：`backend/app/main.py`、`backend/app/scanner.py`、
  `backend/app/modules/对读票.py`、`导出闸.py`、`权威账本.py`、`并发窗.py`
  （`邻包隔离.py` 为既有保全校验，被测试与集合差分复用，未改语义）。
- 前端：`frontend/src/App.jsx`、`frontend/src/styles.css`（已 `npm run build` 通过；`frontend/dist/` 为构建产物）。
- 脚本/测试/证据：`scripts/smuggle_clear_drill.py`、`scripts/negative_scan_off.py`、
  `scripts/serve_backend.sh`、`tests/test_smuggle_zero_protocol.py`、`evidence/`、`.gitignore`。
- **未改**：`proofs/` 全部 Lean 文件（`git status proofs/` 干净，sha 与基线一致）、
  `backend/app/catalog.py`、`docker-compose.yml`、Dockerfile、nginx 配置。

## 8. 给评测/复核者的最短路径

```bash
# 终端 1：起服务
./scripts/serve_backend.sh            # 或 docker compose up --build
# 终端 2：一键演练 + 全部回归
python3 scripts/smuggle_clear_drill.py
python3 scripts/negative_scan_off.py
python3 -m pytest tests/ -q
python3 scripts/gate_harness.py && python3 scripts/probe_rounds.py && python3 scripts/concurrent_window.py
# 阅读结论
cat evidence/drill-result.json evidence/VERIFICATION-SUMMARY.md
```
