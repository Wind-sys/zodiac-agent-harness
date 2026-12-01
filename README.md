# zodiac-agent-harness

全维度星座运势 Agent Skill。核心设计是**确定性星历计算与 LLM 深度解读分离**：本命盘、宫位、对宫轴、相位与 Transit 推运由脚本算，性格、四维人生和周期建议由模型按规则库输出。

```text
用户输入（出生年月日时 / 出生地 / 目标周期 / 关注维度）
   │
   ▼  scripts/astrology_engine.py   本命盘 · 宫位 · 对宫轴 · 相位 · Transit → JSON
   │
   ▼  references/  按需加载（对宫轴 → 行星宫位相位 → 四维人生 → 推运）
   │
   ▼  SKILL.md  分级降级 + 六段式报告 + 反宿命论/医疗护栏
```

## 安装

推荐 Python 3.12（3.13/3.14 缺少部分预编译包，可能触发本地编译）：

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
```

依赖已锁定 `kerykeion>=4.0.0,<6`：6.x 依赖 `libephemeris`（Rust 混合包），缺少 wheel 的平台需要 Rust 工具链才能安装。

未安装依赖时脚本会降级到内置近似模式，并在 JSON 的 `limits` 中说明。

## 使用

```bash
.venv/bin/python scripts/astrology_engine.py \
  --birth "2000-06-21 17:05" --city "北京" \
  --house-system "W" --target-date "2026-12-01" --horizon "3m"
```

常用参数：`--lat`、`--lon`、`--tz`、`--target-month YYYY-MM`、`--house-system W|P`、`--horizon 3m|12m`。

输出 JSON 顶层字段：`input`、`location`、`limits`、`natal_chart`、`transits`、`meta`。其中 `natal_chart` 包含 `positions`、`houses`、`angles`、`natalAspects`、`axisEmphasis`、`bodyZone`。

## 评测

```bash
.venv/bin/python evals/run_evals.py
```

覆盖完整模式、无出生时间、无出生日期、水逆窗口、对宫轴统计，并校验输出结构。

## 目录

- `SKILL.md` — 触发边界、分级模式、六段式报告和护栏
- `scripts/astrology_engine.py` — 确定性全盘排盘与推运引擎
- `references/axis_polarity.md` — 六大对宫轴线与对分相整合
- `references/planets_houses_aspects.md` — 行星、宫位与相位辞典
- `references/life_dimensions.md` — 事业、感情、学业、健康四维路由
- `references/transit_forecasting.md` — 流年流月与 Transit 推运法则
- `evals/` — 边界用例与断言脚本

## 边界

仅供自我觉察、时间管理和沟通复盘参考，不构成医疗、法律或投资建议。