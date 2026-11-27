# 验收证据（ACCEPTANCE-EVIDENCE）

任务编码：S2-IMP-016；ClawHunt #3079。
以下逐条对照平台验收标准原文，证据为本仓实跑输出（见 `evidence/`）。

## AC1

原文：不少于 60 条参数化测试全部通过，覆盖 5 个清洗函数

- 测试文件：`tests/test_clean_date.py`、`tests/test_clean_amount.py`、
  `tests/test_clean_enum.py`、`tests/test_clean_bool.py`、
  `tests/test_clean_text.py`、`tests/test_batch.py`、
  `tests/test_no_float.py`，5 个清洗函数（clean_date、
  clean_amount_fen、clean_enum、clean_bool、clean_text）全部覆盖。
- 实跑结果：见 `evidence/pytest.log`（通过数以日志为准）。

## AC2

原文：Excel 日期序列号转换结果与 Excel 显示的日期一致（至少 5 个样例，含 1900 年 3 月 1 日之后的值）

- 测试：`tests/test_clean_date.py::test_excel_serial_matches_excel_display`，
  样例：序列号 1 → 1900-01-01、59 → 1900-02-28、61 → 1900-03-01、
  44927 → 2023-01-01、45658 → 2025-01-01、45988 → 2025-11-27、
  字符串 "44927" → 2023-01-01（共 7 个样例，6 个在 1900-03-01 之后）。
- 另有 `test_excel_serial_60_is_phantom_feb_29`：序列号 60（Excel
  历史缺陷中的 1900-02-29）记 DATE_INVALID。

## AC3

原文：带「万」单位与千分位逗号的金额文本得到正确的整数分，代码中不出现 float 运算（测试断言 + 代码检索）

- 测试断言：`tests/test_clean_amount.py`（1.5万元 → 1500000 分、
  2万 → 200000 分、¥1,234.56 → 123456 分、1,234,567.89 →
  123456789 分等）与 `tests/test_no_float.py::test_amount_results_are_int_not_float`。
- 代码检索：`scripts/verify_no_float.py` 扫描 `src/` 全部 .py 文件，
  0 处 float 相关代码（见 `evidence/no_float.log`）；
  `tests/test_no_float.py::test_no_float_token_in_source` 同口径断言。

## AC4

原文：未知枚举值在批次级汇总中带出现次数（测试断言）

- 测试：`tests/test_batch.py::test_unknown_enum_counts_in_batch_summary`，
  5 行批次中「待定」出现 2 次、「其他」出现 1 次，
  汇总 `unknown_enum == {"status": {"待定": 2, "其他": 1}}`。

## 变异自证

`scripts/mutation_check.py`（见 `evidence/mutation_proof.log`）：
M1 改 Excel 基准日、M2 改「万」乘数、M3 改汇总计数，三项变异均被
测试捕获，变异后源码逐字节恢复并核对 SHA 一致。
