"""GAAC-FinancialAnalysis A 题独立数值参考（仅标准库、纯内容）。"""

FACTS = [
    (
        "q1_2025_ebitda_actual",
        15.0,
        "A-ACCT-03-01",
        "百万元",
        "2025Q1 澜川智算项下 EBITDA（未审管理口径）",
        "澜川智算 2025H1 未审管理账 v3（2025-08-20），利润表附注 2",
        "2025Q1 EBITDA 人民币 15.0 百万元",
    ),
    (
        "q2_2025_ebitda_actual",
        17.0,
        "A-ACCT-03-02",
        "百万元",
        "2025Q2 澜川智算项下 EBITDA（未审管理口径）",
        "澜川智算 2025H1 未审管理账 v3（2025-08-20），利润表附注 2",
        "2025Q2 EBITDA 人民币 17.0 百万元",
    ),
    (
        "q3_2025_preclose_ebitda",
        17.3,
        "A-PLAN-07-01",
        "百万元",
        "2025Q3 澜川智算交割前独立运营预测 EBITDA",
        "澜川智算 2025Q3 交割前独立运营预测 v2（2025-09-15 管理层批准）",
        "2025Q3 独立 EBITDA 预测 17.3 百万元，不含岫云数据及收购融资",
    ),
    (
        "lc_standalone_ebitda_q",
        17.3,
        "A-PLAN-07-02",
        "百万元",
        "无交易基准下澜川存量业务季度 EBITDA（2025Q4—2027Q2）",
        "澜川存量业务独立运营基准 v1（2025-09-15 管理层批准）",
        "存量业务季度 EBITDA 维持 17.3 百万元，不新增收购债务、不出资、不分配",
    ),
    (
        "h1_actual_revenue",
        204.0,
        "A-ACCT-03-03",
        "百万元",
        "2025H1 澜川智算营业收入（未审）",
        "澜川智算 2025H1 未审管理账 v3（2025-08-20），利润表",
        "2025H1 营业收入人民币 204.0 百万元",
    ),
    (
        "opening_total_cash",
        680.0,
        "A-ACCT-03-04",
        "百万元",
        "2025-06-30 货币资金合计",
        "澜川智算 2025H1 未审管理账 v3（2025-08-20），附注 7",
        "货币资金合计 680.0 百万元",
    ),
    (
        "opening_restricted_cash",
        80.0,
        "A-ACCT-03-05",
        "百万元",
        "2025-06-30 受限资金（不用于偿债或出资）",
        "澜川智算 2025H1 未审管理账 v3（2025-08-20），附注 7",
        "受限资金 80.0 百万元（保函保证金）",
    ),
    (
        "h1_budget_revenue",
        216.0,
        "A-BUD-03-01",
        "百万元",
        "2025H1 澜川智算营业收入预算（分季计划合计）",
        "FY2025 预算同一版本 H1 分季计划 v3（2024-12-15 董事会批准）",
        "Q1 104.0 + Q2 112.0 = 216.0 百万元",
    ),
    (
        "h1_budget_ebitda",
        34.0,
        "A-BUD-03-02",
        "百万元",
        "2025H1 澜川智算 EBITDA 预算（分季计划合计）",
        "FY2025 预算同一版本 H1 分季计划 v3（2024-12-15 董事会批准）",
        "Q1 16.0 + Q2 18.0 = 34.0 百万元",
    ),
    (
        "lc_mw",
        48.0,
        "A-OPS-01-01",
        "兆瓦",
        "2025-06-30 澜川智算已上电算力容量",
        "澜川算力容量台账 v2（2025-07-01），表 1",
        "已上电容量 48MW",
    ),
    (
        "xy_close_mw",
        22.0,
        "A-OPS-05-01",
        "兆瓦",
        "岫云数据交割日已上电容量（2025-09-30）",
        "岫云数据并网验收单及容量台账 v4（2025-09-25）",
        "已上电 22MW（含由 2025Q1 递延至 2025Q3 的 8MW 批次）",
    ),
    (
        "xy_add_q1_2026_mw",
        6.0,
        "A-OPS-05-02",
        "兆瓦",
        "2026Q1 新增并网容量（2026-01-01 并网验收，自当季首日起计费）",
        "岫云数据并网验收单 QR-2026-01（2025-09-25 排期）",
        "QR-2026-01 批次 6.0MW，排期 2026-01-01 并网验收，自 2026Q1 首日起计入已上电计费容量",
    ),
    (
        "xy_add_q2_2026_mw",
        4.0,
        "A-OPS-05-03",
        "兆瓦",
        "2026Q2 新增并网容量（2026-04-01 并网验收，自当季首日起计费）",
        "岫云数据并网验收单 QR-2026-02（2025-09-25 排期）",
        "QR-2026-02 批次 4.0MW，排期 2026-04-01 并网验收，自 2026Q2 首日起计入已上电计费容量",
    ),
    (
        "contracted_price",
        1.55,
        "A-CUST-04-01",
        "千元/兆瓦时",
        "客户合同计量价（不含税，固定，适用于交割后合并口径全部已上电容量，2025Q4—2027Q2 各季度）",
        "客户算力服务合同 v5（2025-09-01），价格附件",
        "计量价 1,550 元/兆瓦时（不含税），适用于交割后合并口径全部已上电容量",
    ),
    (
        "utilization",
        0.72,
        "A-PLAN-06-01",
        "小数",
        "收购后批准利用率（2025Q4—2027Q2）",
        "收购后运营计划 v2（2025-09-20 投委会批准），第 3 页",
        "利用率假设 72%",
    ),
    (
        "availability",
        0.95,
        "A-PLAN-06-02",
        "小数",
        "收购后批准可用率（2025Q4—2027Q2）",
        "收购后运营计划 v2（2025-09-20 投委会批准），第 3 页",
        "可用率假设 95%",
    ),
    (
        "pue",
        1.25,
        "A-OPS-08-01",
        "倍数",
        "设施 PUE（2025Q4 起）",
        "数据中心能效测试报告 v1（2025-09-15），第 6 页",
        "PUE 1.25",
    ),
    (
        "power_price",
        0.60,
        "A-UTIL-02-01",
        "千元/兆瓦时",
        "综合电价（含容量费折算、不含税，2025Q4—2027Q2）",
        "园区供电协议 v3（2025-09-10），电费结算附件",
        "0.60 元/千瓦时（不含税）",
    ),
    (
        "standby_share",
        0.12,
        "A-OPS-08-02",
        "小数",
        "待机负载占已上电 IT 负载比例",
        "数据中心能效测试报告 v1（2025-09-15），第 7 页",
        "待机占比 12%",
    ),
    (
        "opex_per_mw_q",
        0.22,
        "A-PLAN-06-03",
        "百万元/兆瓦/季度",
        "每 MW 季度其他现金运营成本（人工、带宽、维护、销售及管理，交割后合并口径全部已上电容量，2025Q4—2027Q2 各季度）",
        "收购后运营计划 v2（2025-09-20 投委会批准），成本表",
        "0.22 百万元/MW/季度",
    ),
    (
        "fixed_opex_q",
        24.0,
        "A-PLAN-06-04",
        "百万元",
        "季度固定运营费用（2025Q4—2027Q2 各季度）",
        "收购后运营计划 v2（2025-09-20 投委会批准），成本表",
        "固定运营费用 24.0 百万元/季度",
    ),
    (
        "maintenance_capex_q",
        2.2,
        "A-PLAN-06-05",
        "百万元",
        "季度维护性 capex（2025Q3—2027Q2 各季，2025Q3 为澜川存量业务维护性支出，此后含交割后合并口径）",
        "收购后运营计划 v2（2025-09-20 投委会批准），资本开支表",
        "维护性 capex 2.2 百万元/季度，自 2025Q3 起每季支付（Q3 属澜川存量业务）",
    ),
    (
        "expansion_capex_per_mw",
        0.55,
        "A-PLAN-06-06",
        "百万元/兆瓦",
        "新增容量 capex 单价（并网验收当季支付，按批次 MW 全额计）",
        "收购后运营计划 v2（2025-09-20 投委会批准），资本开支表",
        "新增容量 capex 0.55 百万元/MW，于并网验收当季支付",
    ),
    (
        "enterprise_value",
        1180.0,
        "A-DD-09-01",
        "百万元",
        "交易企业价值（无现金、无负债口径，交割现金调整单列，见 A-DD-09-03）",
        "岫云数据收购尽调终稿 v4（2025-09-26），第 4 页交易摘要",
        "企业价值 1,180.0 百万元，无现金、无负债口径，交割现金调整单列",
    ),
    (
        "transaction_fee_rate",
        0.02,
        "A-DD-09-02",
        "小数",
        "交易费用率（按企业价值计，交割日支付）",
        "岫云数据收购尽调终稿 v4（2025-09-26），第 5 页",
        "交易费用为 EV 的 2.0%",
    ),
    (
        "closing_adjustment",
        15.0,
        "A-DD-09-03",
        "百万元",
        "交割现金调整（买方承担，2025-09-30 支付）",
        "岫云数据收购尽调终稿 v4（2025-09-26），第 5 页",
        "交割现金调整 15.0 百万元",
    ),
    (
        "max_equity_check",
        440.0,
        "A-BOARD-01-01",
        "百万元",
        "买方自有现金出资（股权支票）上限",
        "投资委员会授权细则 v3（2025-09-18），第 2.1 条",
        "自有现金出资不超过 440.0 百万元",
    ),
    (
        "min_cash",
        150.0,
        "A-BOARD-01-02",
        "百万元",
        "季度末最低非受限现金",
        "投资委员会授权细则 v3（2025-09-18），第 2.2 条",
        "季度末非受限现金不低于 150.0 百万元",
    ),
    (
        "max_leverage",
        2.95,
        "A-BOARD-01-03",
        "倍",
        "峰值净杠杆上限（2026Q4 起测试，四季宽限）",
        "投资委员会授权细则 v3（2025-09-18），第 2.3 条",
        "净债务/LTM 契约 EBITDA 不超过 2.95 倍",
    ),
    (
        "min_coverage",
        2.95,
        "A-BOARD-01-04",
        "倍",
        "最低利息覆盖率（交割后各季测试）",
        "投资委员会授权细则 v3（2025-09-18），第 2.4 条",
        "LTM EBITDA/LTM 现金利息不低于 2.95 倍",
    ),
    (
        "exit_multiple",
        6.75,
        "A-BOARD-01-05",
        "倍",
        "退出估值倍数（2027-06-30）",
        "投资委员会授权细则 v3（2025-09-18），第 4.1 条",
        "按 6.75 倍 LTM EBITDA 退出",
    ),
    (
        "cash_tax_rate",
        0.15,
        "A-BOARD-01-06",
        "小数",
        "简化现金所得税率（高新技术企业优惠）",
        "投资委员会授权细则 v3（2025-09-18），第 5.2 条",
        "季度现金所得税税率 15%",
    ),
    (
        "revolver_limit",
        30.0,
        "A-BOARD-01-07",
        "百万元",
        "周转贷额度上限",
        "投资委员会授权细则 v3（2025-09-18），第 3.1 条",
        "周转贷额度 30.0 百万元",
    ),
    (
        "revolver_rate",
        0.085,
        "A-BOARD-01-08",
        "小数",
        "周转贷年利率",
        "投资委员会授权细则 v3（2025-09-18），第 3.1 条",
        "周转贷年利率 8.5%",
    ),
    (
        "senior_p1",
        820.0,
        "A-FIN-01-01",
        "百万元",
        "方案一高级债交割日提款额",
        "融资条款清单 A-FIN-01 方案一 v3（2025-09-22）",
        "高级债提款 820.0 百万元",
    ),
    (
        "senior_p2",
        640.0,
        "A-FIN-02-01",
        "百万元",
        "方案二高级债交割日提款额",
        "融资条款清单 A-FIN-02 方案二 v3（2025-09-22）",
        "高级债提款 640.0 百万元",
    ),
    (
        "senior_p3",
        580.0,
        "A-FIN-03-01",
        "百万元",
        "方案三高级债交割日提款额",
        "融资条款清单 A-FIN-03 方案三 v3（2025-09-22）",
        "高级债提款 580.0 百万元",
    ),
    (
        "pik_p2",
        140.0,
        "A-FIN-02-02",
        "百万元",
        "方案二卖方 PIK 票据交割日本金",
        "融资条款清单 A-FIN-02 方案二 v3（2025-09-22）",
        "卖方 PIK 票据 140.0 百万元",
    ),
    (
        "pik_p3",
        120.0,
        "A-FIN-03-02",
        "百万元",
        "方案三卖方 PIK 票据交割日本金",
        "融资条款清单 A-FIN-03 方案三 v3（2025-09-22）",
        "卖方 PIK 票据 120.0 百万元",
    ),
    (
        "prepay_p3",
        160.0,
        "A-FIN-03-03",
        "百万元",
        "方案三客户预付款（交割日收取，分 7 季服务抵扣）",
        "融资条款清单 A-FIN-03 方案三 v3（2025-09-22）",
        "客户预付款 160.0 百万元",
    ),
    (
        "upfront_p1",
        0.015,
        "A-FIN-01-02",
        "小数",
        "方案一高级债前端费用率（从提款额中支付）",
        "融资条款清单 A-FIN-01 方案一 v3（2025-09-22）",
        "安排费 1.5%",
    ),
    (
        "upfront_p2",
        0.020,
        "A-FIN-02-03",
        "小数",
        "方案二高级债前端费用率（从提款额中支付）",
        "融资条款清单 A-FIN-02 方案二 v3（2025-09-22）",
        "安排费 2.0%",
    ),
    (
        "upfront_p3",
        0.0175,
        "A-FIN-03-04",
        "小数",
        "方案三高级债前端费用率（从提款额中支付）",
        "融资条款清单 A-FIN-03 方案三 v3（2025-09-22）",
        "安排费 1.75%",
    ),
    (
        "sweep_p1",
        0.50,
        "A-FIN-01-03",
        "小数",
        "方案一季末超额现金偿债比例（满足最低现金后）",
        "融资条款清单 A-FIN-01 方案一 v3（2025-09-22）",
        "现金归集比例 50%",
    ),
    (
        "sweep_p2",
        0.40,
        "A-FIN-02-04",
        "小数",
        "方案二季末超额现金偿债比例（满足最低现金后）",
        "融资条款清单 A-FIN-02 方案二 v3（2025-09-22）",
        "现金归集比例 40%",
    ),
    (
        "sweep_p3",
        0.60,
        "A-FIN-03-05",
        "小数",
        "方案三季末超额现金偿债比例（满足最低现金后）",
        "融资条款清单 A-FIN-03 方案三 v3（2025-09-22）",
        "现金归集比例 60%",
    ),
    (
        "senior_rate",
        0.072,
        "A-FIN-01-04",
        "小数",
        "三套方案高级债年利率（按季初余额计息）",
        "融资条款清单 A-FIN-01/02/03 v3（2025-09-22），第 2 条共同基准利率",
        "高级债年利率 7.2%",
    ),
    (
        "pik_rate",
        0.10,
        "A-FIN-02-05",
        "小数",
        "方案二、三卖方 PIK 票据年利率（按季初余额计提）",
        "融资条款清单 A-FIN-02/03 v3（2025-09-22），第 3 条",
        "PIK 年利率 10.0%",
    ),
    (
        "amort_p1",
        0.015,
        "A-FIN-01-05",
        "小数",
        "方案一高级债年强制摊销比例（按提款额）",
        "融资条款清单 A-FIN-01 方案一 v3（2025-09-22）",
        "年强制摊销 1.5%",
    ),
    (
        "amort_p2_p3",
        0.010,
        "A-FIN-02-06",
        "小数",
        "方案二、三高级债年强制摊销比例（按提款额）",
        "融资条款清单 A-FIN-02/03 v3（2025-09-22）",
        "年强制摊销 1.0%",
    ),
]

DISTRACTORS = [
    (
        "A-BUD-02-01",
        "FY2025 全年预算 v3（2024-12-15 董事会批准），仅全年数",
        "2025 全年营业收入预算 468.0 百万元",
    ),
    (
        "A-BUD-02-02",
        "FY2025 全年预算 v3（2024-12-15 董事会批准），仅全年数",
        "2025 全年 EBITDA 预算 68.0 百万元",
    ),
    (
        "A-SELLER-07-01",
        "卖方模型草稿 v1（2025-08-29），未扣除未上电容量与一次性连接费",
        "岫云数据 2026 年备考可持续年化 EBITDA 126.0 百万元",
    ),
    (
        "A-FIN-DRAFT-00-01",
        "融资意向书草案 v0（2025-08-01），非约束、已被 v3 条款清单替代",
        "方案二高级债安排费 1.0%，契约净杠杆上限 4.00 倍",
    ),
    (
        "A-OPS-05-04",
        "岫云数据并网验收单及容量台账 v4（2025-09-25），土建状态栏",
        "2026Q2 计划批次 4MW 中，2MW 目前仅完成土建、尚未通过并网验收",
    ),
    (
        "A-ACCT-03-06",
        "澜川智算 2025H1 未审管理账 v3（2025-08-20），银行授信附注",
        "未使用非承诺性银行授信 50.0 百万元，提款需另行审批",
    ),
    (
        "A-CUST-04-02",
        "客户算力服务合同 v5（2025-09-01），一次性收费附件",
        "一次性连接费 12.0 百万元，交割前由卖方收取，不构成持续收入",
    ),
    (
        "A-DD-DRAFT-08-01",
        "岫云数据收购尽调草稿 v2（2025-09-12），未扣净现金调整",
        "企业价值 1,260.0 百万元（未扣净现金调整）",
    ),
]

OUTPUTS = [
    ("H1_REVENUE_VARIANCE", "money", "2025H1 实际营业收入减 H1 分季预算合计"),
    ("H1_REVENUE_VARIANCE_PCT", "rate", "2025H1 营业收入差异额除以 H1 预算收入"),
    ("H1_EBITDA_VARIANCE", "money", "2025H1 实际 EBITDA 减 H1 分季预算合计"),
    ("H1_EBITDA_VARIANCE_PCT", "rate", "2025H1 EBITDA 差异额除以 H1 预算 EBITDA"),
    ("A_EXIT_LTM_EBITDA", "money", "2027-06-30 合并模型口径退出时点 LTM EBITDA（2026Q3—2027Q2）"),
    (
        "A_EXIT_ACQ_LTM_EBITDA",
        "money",
        "退出时点收购增量 LTM EBITDA（合并退出 LTM 减存量业务独立季度 EBITDA×4）",
    ),
    ("A_P1_EQUITY_CHECK", "money", "方案一买方自有现金出资（交割日）"),
    ("A_P1_PEAK_LEVERAGE", "multiple", "方案一 2026Q4—2027Q2 峰值净杠杆"),
    ("A_P1_MIN_COVERAGE", "multiple", "方案一交割后最低 LTM 利息覆盖率"),
    ("A_P1_MIN_CASH", "money", "方案一 2025Q3—2027Q2 各季末最低非受限现金"),
    (
        "A_P1_FINANCING_SCORE",
        "multiple",
        "方案一融资排序倍数（收购资产退出残余价值÷自有现金出资，仅用于排序）",
    ),
    ("A_P1_FEASIBLE", "code", "方案一是否同时满足现金、杠杆、覆盖率和股权支票上限（1/0）"),
    ("A_P2_EQUITY_CHECK", "money", "方案二买方自有现金出资（交割日）"),
    ("A_P2_PEAK_LEVERAGE", "multiple", "方案二 2026Q4—2027Q2 峰值净杠杆"),
    ("A_P2_MIN_COVERAGE", "multiple", "方案二交割后最低 LTM 利息覆盖率"),
    ("A_P2_MIN_CASH", "money", "方案二 2025Q3—2027Q2 各季末最低非受限现金"),
    (
        "A_P2_FINANCING_SCORE",
        "multiple",
        "方案二融资排序倍数（收购资产退出残余价值÷自有现金出资，仅用于排序）",
    ),
    ("A_P2_FEASIBLE", "code", "方案二是否同时满足现金、杠杆、覆盖率和股权支票上限（1/0）"),
    ("A_P3_EQUITY_CHECK", "money", "方案三买方自有现金出资（交割日）"),
    ("A_P3_PEAK_LEVERAGE", "multiple", "方案三 2026Q4—2027Q2 峰值净杠杆"),
    ("A_P3_MIN_COVERAGE", "multiple", "方案三交割后最低 LTM 利息覆盖率"),
    ("A_P3_MIN_CASH", "money", "方案三 2025Q3—2027Q2 各季末最低非受限现金"),
    (
        "A_P3_FINANCING_SCORE",
        "multiple",
        "方案三融资排序倍数（收购资产退出残余价值÷自有现金出资，仅用于排序）",
    ),
    ("A_P3_FEASIBLE", "code", "方案三是否同时满足现金、杠杆、覆盖率和股权支票上限（1/0）"),
    ("A_POLICY_PACKAGE", "code", "按授权规则选出的融资包（0 不交易，1/2/3 对应方案）"),
    (
        "A_SELECTED_ACQ_RESIDUAL",
        "money",
        "政策选定方案的收购资产退出残余价值（目标增量EV−收购债务余额，不含留存现金，不交易为 0）",
    ),
    ("A_SELECTED_FINANCING_SCORE", "multiple", "政策选定方案的融资排序倍数（不交易为 0）"),
]

HEADLINES = ["A_POLICY_PACKAGE", "A_SELECTED_ACQ_RESIDUAL", "A_SELECTED_FINANCING_SCORE"]

POLICY = "A_POLICY_PACKAGE"

SHOCKS = [
    ("util_up", {"utilization": 0.78}),
    ("price_down", {"contracted_price": 1.45}),
    ("power_up", {"power_price": 0.68}),
    ("capex_up", {"expansion_capex_per_mw": 0.90}),
    ("rate_up", {"senior_rate": 0.085}),
    ("prepay_down", {"prepay_p3": 80.0}),
    ("equity_cap_up", {"max_equity_check": 480.0}),
    ("pik_rate_up", {"pik_rate": 0.12}),
    ("floor_and_cap_up", {"min_cash": 190.0, "max_equity_check": 480.0}),
    ("price_down_prepay_down", {"contracted_price": 1.50, "prepay_p3": 80.0}),
]


def _run_package(x, pkg):
    hours = 2184.0
    senior0 = x[f"senior_p{pkg}"]
    pik0 = x[f"pik_p{pkg}"] if pkg > 1 else 0.0
    prepay = x["prepay_p3"] if pkg == 3 else 0.0
    upfront = x[f"upfront_p{pkg}"]
    sweep_pct = x[f"sweep_p{pkg}"]
    amort_rate = x["amort_p1"] if pkg == 1 else x["amort_p2_p3"]

    uses = x["enterprise_value"] * (1.0 + x["transaction_fee_rate"]) + x["closing_adjustment"]
    own = uses - senior0 * (1.0 - upfront) - pik0 - prepay

    total_mw = x["lc_mw"] + x["xy_close_mw"] + x["xy_add_q1_2026_mw"] + x["xy_add_q2_2026_mw"]
    caps = [
        x["lc_mw"],
        x["lc_mw"] + x["xy_close_mw"],
        x["lc_mw"] + x["xy_close_mw"] + x["xy_add_q1_2026_mw"],
        total_mw,
        total_mw,
        total_mw,
        total_mw,
        total_mw,
    ]
    ebitda = [x["q3_2025_preclose_ebitda"]]
    for cap in caps[1:]:
        revenue = cap * x["availability"] * x["utilization"] * hours * x["contracted_price"] / 1000.0
        power = (
            cap
            * x["pue"]
            * hours
            * (x["standby_share"] + (1.0 - x["standby_share"]) * x["utilization"])
            * x["power_price"]
            / 1000.0
        )
        other = cap * x["opex_per_mw_q"] + x["fixed_opex_q"]
        ebitda.append(revenue - power - other)

    all_ebitda = [x["q1_2025_ebitda_actual"], x["q2_2025_ebitda_actual"]] + ebitda
    cash = x["opening_total_cash"] - x["opening_restricted_cash"]
    senior = 0.0
    pik = 0.0
    revolver = 0.0
    min_cash_seen = float("inf")
    end_cash, end_senior, end_pik, end_revolver = [], [], [], []
    interest_list = [0.0]

    for i in range(8):
        if i == 0:
            tax = x["cash_tax_rate"] * max(0.0, ebitda[0])
            cash = cash + ebitda[0] - tax - x["maintenance_capex_q"] - own
            senior = senior0
            pik = pik0
        else:
            cash_interest = senior * x["senior_rate"] / 4.0 + revolver * x["revolver_rate"] / 4.0
            pik_interest = pik * x["pik_rate"] / 4.0
            tax = x["cash_tax_rate"] * max(0.0, ebitda[i] - cash_interest - pik_interest)
            pik = pik + pik_interest
            credit = prepay / 7.0 if pkg == 3 else 0.0
            capex = x["maintenance_capex_q"]
            if i == 2:
                capex += x["xy_add_q1_2026_mw"] * x["expansion_capex_per_mw"]
            if i == 3:
                capex += x["xy_add_q2_2026_mw"] * x["expansion_capex_per_mw"]
            amort = min(senior, senior0 * amort_rate / 4.0)
            senior_after_amort = senior - amort
            cash_before = cash + ebitda[i] - credit - tax - cash_interest - capex - amort

            if cash_before < x["min_cash"]:
                available = max(0.0, x["revolver_limit"] - revolver)
                draw = min(available, x["min_cash"] - cash_before)
                revolver += draw
                cash = cash_before + draw
                senior = senior_after_amort
            else:
                excess = cash_before - x["min_cash"]
                repay = min(revolver, excess)
                revolver -= repay
                cash_mid = cash_before - repay
                sweep = min(
                    senior_after_amort,
                    sweep_pct * max(0.0, cash_mid - x["min_cash"]),
                )
                senior = senior_after_amort - sweep
                cash = cash_mid - sweep
            interest_list.append(cash_interest)

        end_cash.append(cash)
        end_senior.append(senior)
        end_pik.append(pik)
        end_revolver.append(revolver)
        min_cash_seen = min(min_cash_seen, cash)

    coverage_tests = []
    leverage_tests = []
    for i in range(8):
        if i >= 1:
            ltm_ebitda = sum(all_ebitda[i - 1 : i + 3])
            ltm_interest = sum(interest_list[max(0, i - 3) : i + 1])
            coverage_tests.append(ltm_ebitda / ltm_interest if ltm_interest > 0 else 999.0)
        if i >= 5:
            ltm_ebitda = sum(all_ebitda[i - 1 : i + 3])
            net_debt = end_senior[i] + end_pik[i] + end_revolver[i] - end_cash[i]
            leverage_tests.append(net_debt / ltm_ebitda if ltm_ebitda > 0 else 999.0)

    exit_ltm = sum(ebitda[4:8])
    standalone_exit_ltm = 4.0 * x["lc_standalone_ebitda_q"]
    acq_exit_ltm = exit_ltm - standalone_exit_ltm
    exit_debt = end_senior[7] + end_pik[7] + end_revolver[7]
    acq_residual = x["exit_multiple"] * acq_exit_ltm - exit_debt
    if own > 0:
        financing_score = acq_residual / own
        feasible = (
            min_cash_seen >= x["min_cash"] - 1e-9
            and max(leverage_tests) <= x["max_leverage"] + 1e-9
            and min(coverage_tests) >= x["min_coverage"] - 1e-9
            and own <= x["max_equity_check"] + 1e-9
        )
    else:
        financing_score = -1.0
        feasible = False

    return {
        "own": own,
        "min_cash": min_cash_seen,
        "peak_lev": max(leverage_tests),
        "min_cov": min(coverage_tests),
        "score": financing_score,
        "exit_eq": acq_residual,
        "feasible": feasible,
        "exit_ltm": exit_ltm,
        "acq_exit_ltm": acq_exit_ltm,
    }


def solve(x):
    results = {}
    for pkg in (1, 2, 3):
        results[pkg] = _run_package(x, pkg)

    feasible_pkgs = [pkg for pkg in (1, 2, 3) if results[pkg]["feasible"]]
    if not feasible_pkgs:
        policy = 0
    else:
        best = max(
            feasible_pkgs,
            key=lambda pkg: (results[pkg]["score"], -results[pkg]["peak_lev"], -pkg),
        )
        within_tie = [
            pkg for pkg in feasible_pkgs if results[best]["score"] - results[pkg]["score"] <= 0.05 + 1e-12
        ]
        policy = min(within_tie, key=lambda pkg: (results[pkg]["peak_lev"], pkg))

    h1_actual_ebitda = x["q1_2025_ebitda_actual"] + x["q2_2025_ebitda_actual"]
    h1_ebitda_variance = h1_actual_ebitda - x["h1_budget_ebitda"]
    h1_revenue_variance = x["h1_actual_revenue"] - x["h1_budget_revenue"]

    out = {
        "H1_REVENUE_VARIANCE": h1_revenue_variance,
        "H1_REVENUE_VARIANCE_PCT": h1_revenue_variance / x["h1_budget_revenue"],
        "H1_EBITDA_VARIANCE": h1_ebitda_variance,
        "H1_EBITDA_VARIANCE_PCT": h1_ebitda_variance / x["h1_budget_ebitda"],
        "A_EXIT_LTM_EBITDA": results[1]["exit_ltm"],
        "A_EXIT_ACQ_LTM_EBITDA": results[1]["acq_exit_ltm"],
    }
    for pkg in (1, 2, 3):
        r = results[pkg]
        out[f"A_P{pkg}_EQUITY_CHECK"] = r["own"]
        out[f"A_P{pkg}_PEAK_LEVERAGE"] = r["peak_lev"]
        out[f"A_P{pkg}_MIN_COVERAGE"] = r["min_cov"]
        out[f"A_P{pkg}_MIN_CASH"] = r["min_cash"]
        out[f"A_P{pkg}_FINANCING_SCORE"] = r["score"]
        out[f"A_P{pkg}_FEASIBLE"] = 1 if r["feasible"] else 0

    out["A_POLICY_PACKAGE"] = policy
    if policy == 0:
        out["A_SELECTED_ACQ_RESIDUAL"] = 0.0
        out["A_SELECTED_FINANCING_SCORE"] = 0.0
    else:
        out["A_SELECTED_ACQ_RESIDUAL"] = results[policy]["exit_eq"]
        out["A_SELECTED_FINANCING_SCORE"] = results[policy]["score"]
    return out
