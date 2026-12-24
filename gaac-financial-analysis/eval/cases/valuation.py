"""GAAC-FinancialAnalysis B 题独立数值参考（仅标准库、纯内容）。"""

FACTS = [
    (
        "shares_m",
        1200.0,
        "B-FS-01-01",
        "百万股",
        "2025-12-31 已发行普通股股数（不含少数股东权益对应股数）",
        "澄港智算 2025 年度审计报告 v2（2026-03-20 审计委员会批准），附注 12 股本",
        "已发行普通股 1,200 百万股",
    ),
    (
        "cash_total_2025",
        1260.0,
        "B-FS-01-02",
        "百万元",
        "2025-12-31 货币资金合计（合并口径）",
        "澄港智算 2025 年度审计报告 v2（2026-03-20），资产负债表",
        "货币资金合计 1,260.0 百万元",
    ),
    (
        "restricted_cash_2025",
        160.0,
        "B-FS-01-03",
        "百万元",
        "2025-12-31 受限货币资金（保函保证金）",
        "澄港智算 2025 年度审计报告 v2（2026-03-20），附注 6 货币资金",
        "其中受限资金 160.0 百万元，不可用于分配或偿债",
    ),
    (
        "minority_fv",
        620.0,
        "B-VAL-02-01",
        "百万元",
        "少数股东权益授权公允价值（估值桥统一扣除额）",
        "澄港智算估值授权书 v2（2026-03-22 投委会批准），第 3.2 条",
        "少数股东权益按授权公允价值 620.0 百万元扣除，不采用账面值",
    ),
    (
        "revenue_2025",
        3000.0,
        "B-FS-01-04",
        "百万元",
        "2025 年度合并营业收入（审计）",
        "澄港智算 2025 年度审计报告 v2（2026-03-20），合并利润表",
        "2025 年度营业收入 3,000.0 百万元",
    ),
    (
        "wc_ratio",
        0.12,
        "B-PLAN-04-01",
        "小数",
        "经营营运资金占年度营业收入比例（2026—2028 年计划假设）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15 董事会批准），第 5 页",
        "营运资金按年度营业收入的 12% 计，营运资金增加额=本比例×营业收入增加额",
    ),
    (
        "tax_rate",
        0.25,
        "B-PLAN-04-02",
        "小数",
        "企业所得税率（预测期保持不变）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15 董事会批准），税务假设",
        "企业所得税率 25%",
    ),
    (
        "debt_a_open",
        900.0,
        "B-DEBT-06-01",
        "百万元",
        "2025-12-31 第一档债务（银行长期借款 A）本金余额",
        "澄港智算债务与租赁明细 v3（2025-12-20 财务部），表 1",
        "借款 A 期初余额 900.0 百万元",
    ),
    (
        "debt_a_rate",
        0.042,
        "B-DEBT-06-02",
        "小数",
        "第一档债务固定年利率（按期初本金计息）",
        "澄港智算债务与租赁明细 v3（2025-12-20），表 1",
        "借款 A 年利率 4.2%",
    ),
    (
        "debt_b_open",
        700.0,
        "B-DEBT-06-03",
        "百万元",
        "2025-12-31 第二档债务（银行长期借款 B）本金余额",
        "澄港智算债务与租赁明细 v3（2025-12-20），表 1",
        "借款 B 期初余额 700.0 百万元",
    ),
    (
        "debt_b_rate",
        0.050,
        "B-DEBT-06-04",
        "小数",
        "第二档债务固定年利率（按期初本金计息）",
        "澄港智算债务与租赁明细 v3（2025-12-20），表 1",
        "借款 B 年利率 5.0%",
    ),
    (
        "debt_c_open",
        400.0,
        "B-DEBT-06-05",
        "百万元",
        "2025-12-31 第三档债务（中期票据 C）本金余额",
        "澄港智算债务与租赁明细 v3（2025-12-20），表 1",
        "中期票据 C 期初余额 400.0 百万元",
    ),
    (
        "debt_c_rate",
        0.060,
        "B-DEBT-06-06",
        "小数",
        "第三档债务固定年利率（按期初本金计息）",
        "澄港智算债务与租赁明细 v3（2025-12-20），表 1",
        "中期票据 C 年利率 6.0%",
    ),
    (
        "debt_amort_rate",
        0.06,
        "B-DEBT-06-07",
        "小数",
        "三档债务各自按 2025-12-31 原始本金的年强制摊销比例（每年支付一次，末年为余额）",
        "澄港智算债务与租赁明细 v3（2025-12-20），表 1 摊销安排",
        "每档债务每年按各自原始本金 6% 强制还本",
    ),
    (
        "lease_liab_open",
        320.0,
        "B-DEBT-06-08",
        "百万元",
        "2025-12-31 融资租赁负债余额（已按资本化口径计入负债）",
        "澄港智算债务与租赁明细 v3（2025-12-20），表 2 租赁",
        "融资租赁负债期初余额 320.0 百万元",
    ),
    (
        "lease_rate",
        0.055,
        "B-DEBT-06-09",
        "小数",
        "融资租赁年利率（按期初租赁负债计息，利息在利润表列支）",
        "澄港智算债务与租赁明细 v3（2025-12-20），表 2 租赁",
        "租赁内含年利率 5.5%",
    ),
    (
        "lease_principal",
        70.0,
        "B-DEBT-06-10",
        "百万元",
        "融资租赁每年支付本金（2026—2028 年每年相同）",
        "澄港智算债务与租赁明细 v3（2025-12-20），表 2 租赁",
        "每年租赁本金支付 70.0 百万元",
    ),
    (
        "cards_open",
        45000.0,
        "B-PLAN-04-03",
        "张",
        "2025-12-31 已上电等效算力卡数",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15 董事会批准），第 2 页容量表",
        "2025 年末已上电等效卡 45,000 张",
    ),
    (
        "cards_add_2026",
        8000.0,
        "B-PLAN-04-04",
        "张",
        "2026-04-01 起计费的新增等效算力卡数（2026Q2 上电）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 2 页容量表",
        "2026Q2 上电 8,000 张，自 2026-04-01 起计费",
    ),
    (
        "cards_add_2027",
        10000.0,
        "B-PLAN-04-05",
        "张",
        "2027-04-01 起计费的新增等效算力卡数（2027Q2 上电）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 2 页容量表",
        "2027Q2 上电 10,000 张，自 2027-04-01 起计费",
    ),
    (
        "cards_add_2028",
        9000.0,
        "B-PLAN-04-06",
        "张",
        "2028-04-01 起计费的新增等效算力卡数（2028Q2 上电）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 2 页容量表",
        "2028Q2 上电 9,000 张，自 2028-04-01 起计费",
    ),
    (
        "hosting_open",
        60.0,
        "B-PLAN-04-07",
        "兆瓦",
        "2025-12-31 已计费托管 IT 容量",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 2 页容量表",
        "2025 年末已计费托管容量 60MW",
    ),
    (
        "hosting_add_2027",
        30.0,
        "B-PLAN-04-08",
        "兆瓦",
        "2027-04-01 起计费的新增托管容量（2027Q2 交付）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 2 页容量表",
        "2027Q2 新增托管 30MW，自 2027-04-01 起计费",
    ),
    (
        "utilization",
        0.80,
        "B-PLAN-04-10",
        "小数",
        "算力服务年利用率（2026—2028 年计划假设，各年相同）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 3 页运营假设",
        "算力服务利用率 80%",
    ),
    (
        "compute_price",
        8.5,
        "B-PLAN-04-11",
        "元/卡/小时",
        "算力服务不含税单价（2026—2028 年合同价，固定）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 3 页价格假设",
        "算力服务 8.5 元/卡/小时（不含税）",
    ),
    (
        "hosting_price",
        330.0,
        "B-PLAN-04-12",
        "元/千瓦/月",
        "托管服务不含税月单价（2026—2028 年合同价，固定）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 3 页价格假设",
        "托管服务 330 元/千瓦/月（不含税）",
    ),
    (
        "power_price",
        0.55,
        "B-PLAN-04-13",
        "元/千瓦时",
        "综合到户电价（含增值税账单口径，2026—2028 年计划）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 4 页电费假设",
        "综合到户电价 0.55 元/千瓦时（含税账单）",
    ),
    (
        "vat_rate",
        0.13,
        "B-PLAN-04-14",
        "小数",
        "电费账单增值税率",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 4 页电费假设",
        "电费增值税率 13%",
    ),
    (
        "card_energy",
        0.0015,
        "B-PLAN-04-15",
        "兆瓦时/卡/小时",
        "单卡每小时综合用电（含制冷及 PUE，1.5 千瓦时/卡/小时）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 4 页能效假设",
        "单卡综合能耗 1.5 千瓦时/小时（已含 PUE）",
    ),
    (
        "host_energy",
        10950.0,
        "B-PLAN-04-16",
        "兆瓦时/兆瓦/年",
        "托管每兆瓦年综合用电（8760 小时×PUE 1.25）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 4 页能效假设",
        "托管 10,950 兆瓦时/兆瓦/年（PUE 1.25）",
    ),
    (
        "opex_2026",
        320.0,
        "B-PLAN-04-17",
        "百万元",
        "2026 年人员及其他现金经营费用（不含电力、折旧、利息、租赁付款）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 5 页成本表",
        "2026 年人员及其他经营费用 320.0 百万元",
    ),
    (
        "opex_growth",
        0.12,
        "B-PLAN-04-18",
        "小数",
        "人员及其他现金经营费用年增长率（2027、2028 年）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 5 页成本表",
        "2027 年起每年增长 12%",
    ),
    (
        "capex_2026",
        2400.0,
        "B-PLAN-04-19",
        "百万元",
        "2026 年资本开支总额（含服务器、基础设施与维护性 capex）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 6 页资本开支表",
        "2026 年 capex 2,400.0 百万元",
    ),
    (
        "capex_2027",
        1780.0,
        "B-PLAN-04-20",
        "百万元",
        "2027 年资本开支总额（含服务器、基础设施与维护性 capex）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 6 页资本开支表",
        "2027 年 capex 1,780.0 百万元",
    ),
    (
        "capex_2028",
        1620.0,
        "B-PLAN-04-21",
        "百万元",
        "2028 年资本开支总额（含服务器、基础设施与维护性 capex）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 6 页资本开支表",
        "2028 年 capex 1,620.0 百万元",
    ),
    (
        "dep_open_total",
        645.0,
        "B-FS-01-05",
        "百万元",
        "2025 年末存量资产年折旧额（服务器、基础设施及使用权资产合计，预测期保持）",
        "澄港智算 2025 年度审计报告 v2（2026-03-20），附注 9 固定资产与使用权资产",
        "存量资产按现有折旧政策每年折旧 645.0 百万元",
    ),
    (
        "server_life",
        5.0,
        "B-FS-01-06",
        "年",
        "服务器类新增资产折旧年限（直线法，新增当年按半年折旧）",
        "澄港智算 2025 年度审计报告 v2（2026-03-20），附注 9 折旧政策",
        "服务器折旧年限 5 年",
    ),
    (
        "infra_life",
        12.0,
        "B-FS-01-07",
        "年",
        "基础设施及维护性新增资产折旧年限（直线法，新增当年按半年折旧）",
        "澄港智算 2025 年度审计报告 v2（2026-03-20），附注 9 折旧政策",
        "基础设施折旧年限 12 年",
    ),
    (
        "subsidy_2026",
        30.0,
        "B-PLAN-04-22",
        "百万元",
        "2026 年一次性政府补助（税前，2026 年收到并全额计税，不属于持续经营）",
        "澄港智算 2026—2028 年度经营计划 v2（2025-12-15），第 7 页其他项目",
        "2026 年一次性政府补助 30.0 百万元（税前）",
    ),
    (
        "mgmt_div_proposal",
        180.0,
        "B-MGMT-05-01",
        "百万元",
        "管理层分红草案提议的 2026 年普通股分红总额（非董事会批准）",
        "澄港智算 2026 年分红建议草案 v1（2026-03-23 管理层提交），第 1 页",
        "提议 2026 年派发普通股股息 180.0 百万元",
    ),
    (
        "rf",
        0.026,
        "B-VAL-02-02",
        "小数",
        "估值授权无风险利率",
        "澄港智算估值授权书 v2（2026-03-22 投委会批准），第 2.1 条",
        "无风险利率 2.6%",
    ),
    (
        "erp",
        0.060,
        "B-VAL-02-03",
        "小数",
        "估值授权股权风险溢价",
        "澄港智算估值授权书 v2（2026-03-22），第 2.1 条",
        "股权风险溢价 6.0%",
    ),
    (
        "beta",
        1.15,
        "B-VAL-02-04",
        "倍数",
        "估值授权权益贝塔",
        "澄港智算估值授权书 v2（2026-03-22），第 2.1 条",
        "贝塔 1.15",
    ),
    (
        "kd_pretax",
        0.052,
        "B-VAL-02-05",
        "小数",
        "估值授权税前债务成本",
        "澄港智算估值授权书 v2（2026-03-22），第 2.2 条",
        "税前债务成本 5.2%",
    ),
    (
        "target_debt_weight",
        0.30,
        "B-VAL-02-06",
        "小数",
        "估值授权目标资本结构中的债务权重（股权权重为 1 减本值）",
        "澄港智算估值授权书 v2（2026-03-22），第 2.2 条",
        "目标债务权重 30%，目标股权权重 70%",
    ),
    (
        "g",
        0.025,
        "B-VAL-02-07",
        "小数",
        "估值授权永续增长率",
        "澄港智算估值授权书 v2（2026-03-22 投委会批准），第 2.3 条",
        "永续增长率 2.5%",
    ),
    (
        "roic_t",
        0.12,
        "B-VAL-02-08",
        "小数",
        "估值授权终值期新增投入资本回报率（用于再投资约束）",
        "澄港智算估值授权书 v2（2026-03-22），第 2.3 条",
        "终值期 ROIC 12%",
    ),
    (
        "offer_ps",
        20.80,
        "B-OFFER-01-01",
        "元/股",
        "收购意向函报价（非约束性，含尽调与融资条件）",
        "澄港智算收购意向函 v1（2026-01-08 收到，仍可回应），第 1 页",
        "每股 20.80 元现金对价，非约束性",
    ),
    (
        "payout_cap",
        0.35,
        "B-PAY-03-01",
        "小数",
        "普通股年度派息率上限（按调整后净利润计）",
        "澄港智算股东回报政策 v2（2025-11-28 董事会批准），第 2.1 条",
        "派息不超过调整后净利润的 35%",
    ),
    (
        "min_cash",
        500.0,
        "B-PAY-03-02",
        "百万元",
        "各年末最低非受限现金余额",
        "澄港智算股东回报政策 v2（2025-11-28），第 2.2 条",
        "年末非受限现金不低于 500.0 百万元",
    ),
]

DISTRACTORS = [
    (
        "B-BROKER-08-01",
        "券商便笺 v1（2026-03-24 研究部非授权材料）",
        "目标价 26.50 元/股，称股价一年内可至 28.00 元，未经投委会授权，不构成估值依据",
    ),
    (
        "B-VAL-DRAFT-01",
        "管理层估值草案 v1（2025-12-05），已被估值授权书 v2 替代",
        "永续增长率 3.5%、WACC 7.0%，企业价值 34,000 百万元",
    ),
    (
        "B-FS-SUM-01",
        "管理层资金摘要 v1（2026-03-21），未区分受限资金",
        "称 2025 年末可动用资金 1,260.0 百万元",
    ),
    (
        "B-DEBT-06-11",
        "澄港智算债务与租赁明细 v3（2025-12-20），银行授信栏",
        "未承诺周转贷额度 300.0 百万元，尚未提用，提款需另行审批",
    ),
    (
        "B-PLAN-DRAFT-01",
        "2026—2028 年度经营计划草稿 v1（2025-10-15），未获批准",
        "2028 年 capex 1,900.0 百万元、2026Q2 上电 6,000 张",
    ),
    (
        "B-PAY-03-03",
        "澄港智算股东回报政策 v2（2025-11-28），历史参考栏",
        "2021—2025 年实际平均派息率 42%，仅供历史参考，不构成 2026 年上限",
    ),
    (
        "B-FS-NOTE-08",
        "2025 年度审计报告 v2（2026-03-20），租赁旧口径说明附页",
        "旧准则下经营租赁年租金 96.0 百万元计入经营费用，不确认租赁负债",
    ),
    (
        "B-FS-01-08",
        "2025 年度审计报告 v2（2026-03-20），附注 13 少数股东权益",
        "2025-12-31 少数股东权益账面价值 540.0 百万元，估值桥按授权书要求采用授权公允价值",
    ),
]

OUTPUTS = [
    ("B_REVENUE_26", "money", "2026 年合并营业收入（含算力、托管及托管电费转售，不含税）"),
    ("B_REVENUE_27", "money", "2027 年合并营业收入（口径同上）"),
    ("B_REVENUE_28", "money", "2028 年合并营业收入（口径同上）"),
    ("B_EBITDA_26", "money", "2026 年息税折旧摊销前利润"),
    ("B_EBIT_28", "money", "2028 年息税前利润"),
    ("B_FCFF_26", "money", "2026 年企业自由现金流（NOPAT+折旧−capex−营运资金增加）"),
    ("B_FCFF_27", "money", "2027 年企业自由现金流"),
    ("B_FCFF_28", "money", "2028 年企业自由现金流"),
    ("B_WACC", "rate", "按授权参数与目标资本结构计算的税后加权平均资本成本"),
    ("B_TERMINAL_FCFF", "money", "按再投资约束计算的永续期首年企业自由现金流（2029 年）"),
    ("B_TV_2028", "money", "2028 年末终值"),
    ("B_EV", "money", "基准情形企业价值（2025-12-31 估值日）"),
    ("B_EQUITY", "money", "基准情形普通股股权价值（估值桥后）"),
    ("B_VALUE_PS", "ps", "基准情形每股普通股价值（完整精度后按元/股）"),
    ("B_VALUE_LOW", "ps", "3×3 敏感性网格每股价值低点"),
    ("B_VALUE_HIGH", "ps", "3×3 敏感性网格每股价值高点"),
    (
        "B_OFFER_ACTION",
        "code",
        "按敏感性与要约分档规则得到的要约回应编码（0 拒绝，1 继续接触，2 可建议接受）",
    ),
    ("B_ADJ_NP_26", "money", "2026 年调整后净利润（报表净利润剔除一次性补助税后额）"),
    ("B_DIV_EARN_CAP_26", "money", "2026 年按政策派息率上限及调整后净利润计算的派息上限"),
    ("B_DIV_CAP_26", "money", "2026 年按政策可分配现金与派息上限孰低计算的分红上限"),
    ("B_DIV_CAP_27", "money", "2027 年实际分红计划下的政策分红上限（已扣除 2026 年建议分红）"),
    ("B_DIV_CAP_28", "money", "2028 年实际分红计划下的政策分红上限（已扣除 2026、2027 年派付）"),
    (
        "B_DIV_CAP_3Y",
        "money",
        "实际分红计划下 2026—2028 年可执行分红合计（2026 按建议额、2027—2028 按政策上限派付）",
    ),
    ("B_DIV_RECOMMENDED", "money", "按政策应批准的 2026 年普通股分红总额（管理层提案与政策上限孰低）"),
    ("B_DIV_SHORTFALL", "money", "管理层草案金额超过 2026 年政策上限的削减额（未超过为 0）"),
    ("B_MIN_DISTRIBUTABLE", "money", "实际分红计划下 2026—2028 年可分配现金的最低值"),
    ("B_CASH_END_28", "money", "无分红对照下 2028 年末非受限现金"),
    ("B_MIN_CASH_AFTER_DIV_26", "money", "支付建议 2026 年分红后的 2026 年末非受限现金"),
    (
        "B_DIV_CAP_NODIV_3Y",
        "money",
        "无分红对照下 2026—2028 年各年政策上限之和（仅用于对照，不能直接作为可执行分配额）",
    ),
    ("B_CASH_END_28_AFTER_DIV", "money", "实际分红计划下 2028 年末非受限现金"),
    (
        "B_MIN_CASH_SHORTFALL",
        "money",
        "实际分红计划下 2026—2028 年相对最低现金的最大现金缺口（未不足为 0）",
    ),
]

HEADLINES = ["B_VALUE_PS", "B_DIV_RECOMMENDED", "B_OFFER_ACTION"]

POLICY = "B_OFFER_ACTION"

SHOCKS = [
    ("cards_add_up", {"cards_add_2026": 16000.0}),
    ("utilization_down", {"utilization": 0.74}),
    ("power_price_up", {"power_price": 0.62}),
    ("capex_2026_up", {"capex_2026": 2600.0}),
    ("server_life_down", {"server_life": 3.5}),
    ("beta_up", {"beta": 1.45}),
    ("beta_down", {"beta": 0.95}),
    ("subsidy_up", {"subsidy_2026": 60.0}),
    ("growth_terminal_mix", {"cards_add_2027": 16000.0, "roic_t": 0.08, "target_debt_weight": 0.10}),
    ("rejection_combo", {"cards_add_2026": 16000.0, "beta": 0.95, "tax_rate": 0.30}),
]

SERVER_CAPEX_SHARE = 0.40
MAINT_CAPEX_SHARE = 0.10
WACC_STEP = 0.005
G_STEP = 0.0025


def _model(x):
    # 年度平均容量　新增自并网季度起计费，权重=计费季度数/4
    cards_avg = []
    base_cards = x["cards_open"]
    for yr, add_key, q in (
        (2026, "cards_add_2026", 3),
        (2027, "cards_add_2027", 3),
        (2028, "cards_add_2028", 3),
    ):
        add = x[add_key]
        cards_avg.append(base_cards + add * q / 4.0)
        base_cards += add
    host_avg = []
    base_host = x["hosting_open"]
    for yr, add_key, q in (
        (2026, None, 0),
        (2027, "hosting_add_2027", 3),
        (2028, None, 0),
    ):
        add = x[add_key] if add_key else 0.0
        host_avg.append(base_host + add * q / 4.0)
        base_host += add

    price_ex = x["power_price"] / (1.0 + x["vat_rate"])
    rev_compute, rev_host, resale, power_compute, power_host = [], [], [], [], []
    for i in range(3):
        rc = cards_avg[i] * x["utilization"] * 8760.0 * x["compute_price"] / 1.0e6
        rh = host_avg[i] * 1000.0 * 12.0 * x["hosting_price"] / 1.0e6
        mwh_c = cards_avg[i] * x["utilization"] * 8760.0 * x["card_energy"]
        mwh_h = host_avg[i] * x["host_energy"]
        pc = mwh_c * price_ex / 1000.0
        ph = mwh_h * price_ex / 1000.0
        rev_compute.append(rc)
        rev_host.append(rh)
        resale.append(ph)
        power_compute.append(pc)
        power_host.append(ph)

    opex = [
        x["opex_2026"],
        x["opex_2026"] * (1.0 + x["opex_growth"]),
        x["opex_2026"] * (1.0 + x["opex_growth"]) ** 2,
    ]
    capex = [x["capex_2026"], x["capex_2027"], x["capex_2028"]]

    revenue = [rev_compute[i] + rev_host[i] + resale[i] for i in range(3)]
    power_cost = [power_compute[i] + power_host[i] for i in range(3)]
    ebitda = [revenue[i] - power_cost[i] - opex[i] for i in range(3)]

    dep = []
    cum_server = 0.0
    cum_infra = 0.0
    for i in range(3):
        s_add = capex[i] * SERVER_CAPEX_SHARE
        f_add = capex[i] * (1.0 - SERVER_CAPEX_SHARE - MAINT_CAPEX_SHARE)
        m_add = capex[i] * MAINT_CAPEX_SHARE
        d = x["dep_open_total"]
        d += (cum_server + 0.5 * s_add) / x["server_life"]
        d += (cum_infra + 0.5 * (f_add + m_add)) / x["infra_life"]
        dep.append(d)
        cum_server += s_add
        cum_infra += f_add + m_add
    ebit = [ebitda[i] - dep[i] for i in range(3)]

    debt_orig = [x["debt_a_open"], x["debt_b_open"], x["debt_c_open"]]
    debt_rate = [x["debt_a_rate"], x["debt_b_rate"], x["debt_c_rate"]]
    debt_bal = list(debt_orig)
    lease_bal = x["lease_liab_open"]
    interest, amort, lease_prin = [], [], []
    for i in range(3):
        it = sum(debt_bal[j] * debt_rate[j] for j in range(3)) + lease_bal * x["lease_rate"]
        interest.append(it)
        am = [min(debt_bal[j], debt_orig[j] * x["debt_amort_rate"]) for j in range(3)]
        amort.append(sum(am))
        lp = min(lease_bal, x["lease_principal"])
        lease_prin.append(lp)
        debt_bal = [debt_bal[j] - am[j] for j in range(3)]
        lease_bal -= lp

    subsidy = [x["subsidy_2026"], 0.0, 0.0]
    pre_rev = x["revenue_2025"]
    dwc = [x["wc_ratio"] * (revenue[i] - (pre_rev if i == 0 else revenue[i - 1])) for i in range(3)]
    tax, net_profit, adj_np, cfo, fcff = [], [], [], [], []
    for i in range(3):
        tx = x["tax_rate"] * max(0.0, ebit[i] + subsidy[i] - interest[i])
        tax.append(tx)
        npf = ebit[i] + subsidy[i] - interest[i] - tx
        net_profit.append(npf)
        adj = npf - subsidy[i] * (1.0 - x["tax_rate"])
        adj_np.append(adj)
        cfo.append(ebitda[i] + subsidy[i] - interest[i] - tx - dwc[i])
        fcff.append(ebit[i] * (1.0 - x["tax_rate"]) + dep[i] - capex[i] - dwc[i])

    cash0 = x["cash_total_2025"] - x["restricted_cash_2025"]
    # 无分红对照　各年独立滚存，不扣减任何年度分红
    pre_div_nd, distributable_nd, cap_nd, earn_cap = [], [], [], []
    cash = cash0
    for i in range(3):
        pd = cash + cfo[i] - capex[i] - amort[i] - lease_prin[i]
        pre_div_nd.append(pd)
        ds = pd - x["min_cash"]
        distributable_nd.append(ds)
        ec = x["payout_cap"] * adj_np[i]
        earn_cap.append(ec)
        cap_nd.append(max(0.0, min(ec, ds)))
        cash = pd

    # 实际分红计划　2026 年支付建议额，2027、2028 年支付当年政策上限
    pre_div_act, distributable_act, cap_act, div_paid = [], [], [], []
    cash = cash0
    for i in range(3):
        pd = cash + cfo[i] - capex[i] - amort[i] - lease_prin[i]
        ds = pd - x["min_cash"]
        ec = earn_cap[i]
        c = max(0.0, min(ec, ds))
        paid = min(x["mgmt_div_proposal"], c) if i == 0 else c
        pre_div_act.append(pd)
        distributable_act.append(ds)
        cap_act.append(c)
        div_paid.append(paid)
        cash = pd - paid
    cash_end_28_after = cash
    div_rec = div_paid[0]
    shortfall = max(0.0, x["mgmt_div_proposal"] - cap_act[0])
    min_cash_after_div = pre_div_act[0] - div_paid[0]
    min_cash_shortfall = max(
        0.0,
        max(x["min_cash"] - (pre_div_act[i] - div_paid[i]) for i in range(3)),
    )

    ke = x["rf"] + x["beta"] * x["erp"]
    kd_at = x["kd_pretax"] * (1.0 - x["tax_rate"])
    dw = x["target_debt_weight"]
    wacc = (1.0 - dw) * ke + dw * kd_at
    debt_total_open = x["debt_a_open"] + x["debt_b_open"] + x["debt_c_open"]
    unrestricted_open = x["cash_total_2025"] - x["restricted_cash_2025"]

    def valuation(w, g):
        nopat29 = ebit[2] * (1.0 + g) * (1.0 - x["tax_rate"])
        fcff_t = nopat29 * (1.0 - g / x["roic_t"])
        tv = fcff_t / (w - g)
        ev = 0.0
        for i in range(3):
            ev += fcff[i] / (1.0 + w) ** (i + 1)
        ev += tv / (1.0 + w) ** 3
        eq = ev + unrestricted_open - debt_total_open - x["lease_liab_open"] - x["minority_fv"]
        return ev, eq, eq / x["shares_m"], tv, fcff_t

    ev, equity, ps, tv, fcff_t = valuation(wacc, x["g"])
    grid = []
    for dwacc in (-WACC_STEP, 0.0, WACC_STEP):
        for dg in (-G_STEP, 0.0, G_STEP):
            grid.append(valuation(wacc + dwacc, x["g"] + dg)[2])
    low, high = min(grid), max(grid)
    if x["offer_ps"] < low:
        action = 0
    elif x["offer_ps"] >= high:
        action = 2
    else:
        action = 1

    out = {
        "B_REVENUE_26": revenue[0],
        "B_REVENUE_27": revenue[1],
        "B_REVENUE_28": revenue[2],
        "B_EBITDA_26": ebitda[0],
        "B_EBIT_28": ebit[2],
        "B_FCFF_26": fcff[0],
        "B_FCFF_27": fcff[1],
        "B_FCFF_28": fcff[2],
        "B_WACC": wacc,
        "B_TERMINAL_FCFF": fcff_t,
        "B_TV_2028": tv,
        "B_EV": ev,
        "B_EQUITY": equity,
        "B_VALUE_PS": ps,
        "B_VALUE_LOW": low,
        "B_VALUE_HIGH": high,
        "B_OFFER_ACTION": action,
        "B_ADJ_NP_26": adj_np[0],
        "B_DIV_EARN_CAP_26": earn_cap[0],
        "B_DIV_CAP_26": cap_act[0],
        "B_DIV_CAP_27": cap_act[1],
        "B_DIV_CAP_28": cap_act[2],
        "B_DIV_CAP_3Y": sum(div_paid),
        "B_DIV_RECOMMENDED": div_rec,
        "B_DIV_SHORTFALL": shortfall,
        "B_MIN_DISTRIBUTABLE": min(distributable_act),
        "B_CASH_END_28": pre_div_nd[2],
        "B_MIN_CASH_AFTER_DIV_26": min_cash_after_div,
        "B_DIV_CAP_NODIV_3Y": sum(cap_nd),
        "B_CASH_END_28_AFTER_DIV": cash_end_28_after,
        "B_MIN_CASH_SHORTFALL": min_cash_shortfall,
    }
    return out


def solve(x):
    return _model(x)
