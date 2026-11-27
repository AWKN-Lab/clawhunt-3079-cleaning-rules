# S2-IMP-016 会员空间平台 · 通用清洗器（最小可验证样品）

ClawHunt #3079 的最小可验证样品：日期、金额转分、枚举同义词、布尔值、
文本共 5 个清洗函数 + 批次级清洗与未知枚举值汇总。只用虚构测试数据，
不含任何真实个人信息或企业信息。

## 一键复跑

```bash
bash setup.sh
```

setup.sh 会建本地 venv（`.venv`）、安装 `requirements.txt`、跑 pytest、
跑变异自证、核对 MANIFEST，最后打印 `SELFTEST: PASS`。
已在 Python 3.12.3、pytest 9.2.0、PyYAML 6.0.2 下实测通过。

也可以直接用已有环境复跑：

```bash
bash scripts/run_all.sh
```

## 结构

| 路径 | 内容 |
| --- | --- |
| `src/cleaning/cleaning.py` | 5 个清洗函数 + 问题代码 |
| `src/cleaning/batch.py` | 批次级清洗与未知枚举值汇总 |
| `src/cleaning/__init__.py` | 公开接口 |
| `config/synonyms/status.yaml` | 会员状态同义词表（YAML，每字段一张表） |
| `tests/` | 参数化测试（见下） |
| `scripts/mutation_check.py` | 变异自证（3 项） |
| `scripts/verify_no_float.py` | 代码检索：src/ 不出现 float 相关代码 |
| `scripts/run_all.sh` | 一键复跑 |
| `MANIFEST.md` | 交付清单（除 evidence/ 实跑日志外的全部文件附 SHA256） |
| `ACCEPTANCE-EVIDENCE.md` | 验收标准逐条对照与证据 |

## 支持格式与问题代码

### 日期 clean_date

支持「年-月-日」「年/月/日」「年.月.日」「X年X月X日」、8 位紧凑数字、
Excel 1900 日期序列号（含 1900-02-29 历史缺陷处理：序列号 60 记无效）。
只有年月时取当月 1 日并标 `precision=month`；两位年份记 warning
`DATE_AMBIGUOUS`；不存在的日期记 error `DATE_INVALID`；早于 2000 年
或晚于当前日期 5 年记 warning `DATE_OUT_OF_RANGE`；含时间的按
Asia/Shanghai 时区解析。

### 金额 clean_amount_fen

支持带「¥」「元」「万元」「万」单位、千分位逗号、全角数字、括号表示
负数的文本，一律用 Decimal 计算并按四舍五入转为整数分，代码中不出现
float 相关代码（`scripts/verify_no_float.py` 检索 + 测试断言）。
区间写法记 error `AMOUNT_RANGE`；空白返回 None（与 0 区分）。

### 枚举 clean_enum

每个字段一张同义词表（YAML 配置，例如会员状态的多种写法统一到
active / suspended / churned），未知值记 warning `ENUM_UNKNOWN`，
并在批次级汇总中带出现次数。

### 布尔 clean_bool

支持 是/否、Y/N、√/×、有/无、1/0。

### 文本 clean_text

去零宽字符、不间断空格、BOM；单行字段去换行；超长截断并记 warning
`TEXT_TRUNCATED`。

## 对接点

- 本样品不依赖任何其他工单的接口；落库时按核心团队指定分支提交 PR，
  映射器共用的清洗器以本模块为准。
- 生产落库须用 PostgreSQL 16 实测；本样品验证在本地跑，不连真实库。
- 同义词表按字段拆文件放在 `config/synonyms/`，新增字段加一个 YAML
  文件即可，不改代码。

## 测试

参数化测试覆盖 5 个清洗函数（`tests/`），含：Excel 序列号与 Excel
显示日期一致的样例（序列号 1、59、61、44927、45658、45988，含
1900-03-01 之后的值）、带「万」单位与千分位逗号的金额文本、未知枚举
值批次汇总带出现次数、src/ 无 float 相关代码的检索断言。
