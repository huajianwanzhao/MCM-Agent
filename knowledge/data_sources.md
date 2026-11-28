# 数据源目录与取数规范

> 用途：作为 DataAgent 的取数依据和 CriticAgent 的数据审查依据。
> 注入建议：DataAgent 追加第 0-2、5、8 节；接入工具调用后，把第 2-4 节作为工具选择与降级依据。
> 原则：先官方、后开放平台、再网页检索；拿不到就明确降级，绝不编造。

## 0. 使用原则

1. 优先级：题目附件 > 官方统计/官方 API > 开放数据平台 > 网页检索 > 模拟数据。
2. 可追溯：每条数据记录名称、URL、获取方式、字段、时间范围、空间范围、频率、单位、许可、访问日期。
3. 不编造：没有实际获取就不能说"已下载/已获取"；没有来源就不能写"来自某机构"。
4. 守许可：以数据集页面为准；不绕过付费、登录、验证码和访问限制。
5. 会降级：首选源不可用时换备选源；都不可用则标 `simulated` 并说明生成假设。
6. 做缓存：下载到 `data/<run_id>/`，记录文件 hash，避免重复请求和结果漂移。

## 1. 取数流程

1. 明确需求：指标定义、统计口径、时间粒度、空间粒度、频率。
2. 查本目录，选两个候选来源。
3. 验证可访问性：HTTP 状态、content-type、样本行、字段名。
4. 记录 manifest：来源、版本、访问时间、hash、许可。
5. 做质量检查：缺失、异常、单位、口径、时间对齐。
6. 失败降级：换源或标 `simulated`，写清影响。

## 2. 国际通用数据源

| 名称 | 入口 | 获取方式 | 适用场景 | 许可/备注 |
|---|---|---|---|---|
| World Bank Open Data | data.worldbank.org；API: api.worldbank.org/v2 | API/下载 | 宏观经济、人口、发展指标 | 多为 CC BY 4.0 |
| UN Data | data.un.org | 下载/API | 综合国际统计 | 引用联合国 |
| UN Comtrade | comtradeplus.un.org | API/下载 | 双边贸易、商品结构 | 有免费额度，需引用 |
| UN WPP | population.un.org/wpp | 下载 | 人口规模与预测 | 引用 |
| OECD Data | data.oecd.org | 下载/API | 发达国家经济、社会 | 多为 CC BY 4.0 |
| IMF Data | data.imf.org | API/下载 | 国际收支、金融、财政 | 引用 |
| FRED | fred.stlouisfed.org | API | 美国及全球金融经济 | 免费 key，部分序列受限 |
| Eurostat | ec.europa.eu/eurostat | API/下载 | 欧盟统计 | CC BY 4.0 |
| US data.gov | data.gov | 下载/API | 美国政府开放数据 | 公共领域 |
| US Census | api.census.gov/data | API | 美国人口、经济 | 公共领域 |
| BLS | bls.gov/developers | API | 美国就业、通胀 | 公共领域 |
| BEA | apps.bea.gov/API | API | 美国 GDP、收入 | 公共领域 |
| EIA | eia.gov/opendata | API | 能源生产与消费 | 公共领域 |
| NOAA NCEI | ncei.noaa.gov | 下载/API | 气候、海洋 | 公共领域 |
| NASA Earthdata | earthdata.nasa.gov | 下载/API | 遥感、地球科学 | 需注册 |
| USGS | usgs.gov | 下载/API | 地质、地震、水文 | 公共领域 |
| WHO GHO | who.int/data/gho | 下载/API | 公共卫生 | 引用 |
| CDC | data.cdc.gov | 下载/API | 美国健康数据 | 公共领域 |
| Our World in Data | ourworldindata.org | 下载 | 长期全球指标 | CC BY 4.0 |
| FAOSTAT | fao.org/faostat | 下载/API | 农业、粮食 | 引用 |
| UNESCO UIS | uis.unesco.org | 下载/API | 教育、科技 | 引用 |
| WTO Stats | stats.wto.org | 下载/API | 贸易政策与流量 | 引用 |
| Copernicus CDS | cds.climate.copernicus.eu | API/下载 | 气候再分析 | 需注册 |
| IPUMS | ipums.org | 下载 | 人口微观数据 | 需注册 |
| World Values Survey | worldvaluessurvey.org | 下载 | 社会价值观 | 引用 |
| Gapminder | gapminder.org/data | 下载 | 长期发展指标 | CC BY |
| Kaggle | kaggle.com/datasets | API/下载 | 公开数据集、竞赛数据 | 数据集各自许可 |
| HuggingFace Datasets | huggingface.co/datasets | API/下载 | NLP、多模态、表格 | 数据集各自许可 |
| Zenodo | zenodo.org | 下载 | 科研数据与代码 | 各自许可 |
| Figshare | figshare.com | 下载 | 科研数据 | 各自许可 |
| Google Dataset Search | datasetsearch.research.google.com | 检索 | 找数据集入口 | 只做索引 |
| GDELT | gdeltproject.org | 下载/API | 新闻事件、情绪 | 开放 |
| OpenStreetMap | openstreetmap.org；overpass-api.de | API/下载 | 路网、POI、行政区 | ODbL |
| Natural Earth | naturalearthdata.com | 下载 | 国界、地形底图 | 公共领域 |
| GADM | gadm.org | 下载 | 行政区划边界 | 有非商业限制 |
| DBnomics | db.nomics.world | API | 多机构宏观数据聚合 | 引用 |
| IHME | healthdata.org | 下载 | 全球健康负担 | 引用 |
| Pew Research | pewresearch.org | 下载 | 社会调查 | 引用 |

## 3. 中国数据源

| 名称 | 入口 | 获取方式 | 适用场景 | 许可/备注 |
|---|---|---|---|---|
| 国家统计局（国家数据） | data.stats.gov.cn | 网页/下载 | 中国宏观、人口、价格、行业 | 引用，注意口径调整 |
| 海关总署 | customs.gov.cn | 网页/下载 | 进出口贸易 | 引用 |
| 中国人民银行 | pbc.gov.cn | 网页/下载 | 货币、信贷、汇率 | 引用 |
| 国家外汇管理局 | safe.gov.cn | 网页/下载 | 外汇、国际收支 | 引用 |
| 财政部 | mof.gov.cn | 网页/下载 | 财政收支 | 引用 |
| 国家能源局 | nea.gov.cn | 网页/下载 | 能源统计 | 引用 |
| 中国气象数据网 | data.cma.cn | 注册/下载 | 气象观测 | 需注册 |
| 交通运输部 | mot.gov.cn | 网页/下载 | 交通运量 | 引用 |
| 国家卫健委 | nhc.gov.cn | 网页/下载 | 卫生统计 | 引用 |
| 商务部 | mofcom.gov.cn | 网页/下载 | 商务数据 | 引用 |
| 天池 | tianchi.aliyun.com | 下载 | 竞赛与公开数据集 | 各自许可 |
| 和鲸 | heywhale.com | 下载 | 竞赛与公开数据集 | 各自许可 |
| 北京大学开放研究数据平台 | opendata.pku.edu.cn | 下载 | 社会科学数据 | 各自许可 |
| CFPS | isss.pku.edu.cn/cfps | 申请下载 | 家庭追踪调查 | 需申请 |
| CHARLS | charls.pku.edu.cn | 申请下载 | 健康与养老追踪 | 需申请 |

## 4. Python 客户端

| 库 | 用途 | 备注 |
|---|---|---|
| pandas-datareader | FRED、World Bank 等 | 轻量封装 |
| wbdata | World Bank | API 封装 |
| akshare | 中国宏观、金融、行业 | 接口可能变动 |
| tushare | 中国金融数据 | 需 token/积分 |
| yfinance | 美股、指数、汇率 | 非官方接口 |
| fredapi | FRED | 需 API key |
| comtradeapicall | UN Comtrade | 需 API key |
| dbnomics | DBnomics | 无需 key |
| datasets | HuggingFace | 大数据集 |
| kaggle | Kaggle | 需 API token |
| geopandas | 空间数据 | 配合 shapefile/GeoJSON |
| openpyxl | Excel 附件 | 读写 xlsx |
| requests/httpx | 通用 HTTP | 设置超时和重试 |
| BeautifulSoup/lxml | 网页解析 | 遵守 robots 和网站条款 |

## 5. 按主题的优先来源

| 主题 | 首选 | 备选 |
|---|---|---|
| 宏观经济、人口 | World Bank、IMF、OECD、UN、国家统计局 | FRED、OWID |
| 贸易、供应链 | UN Comtrade、WTO、海关总署 | OWID |
| 金融、能源 | FRED、EIA、IEA、yfinance、央行 | World Bank |
| 气候、环境 | NOAA、NASA、Copernicus、气象局 | OWID |
| 农业、粮食 | FAOSTAT、USDA、国家统计局 | World Bank |
| 健康、公共卫生 | WHO、CDC、IHME、卫健委 | World Bank |
| 教育、社会 | UNESCO UIS、国家统计局、CFPS、CHARLS、WVS | OECD |
| 交通、城市 | OpenStreetMap、交通运输部、国家统计局 | GADM |
| 地理、遥感 | Natural Earth、GADM、USGS、Copernicus | OpenStreetMap |
| 竞赛附件 | 题目附件 | 先读附件，再找外部数据补充 |

## 6. 数据质量检查

- 口径：指标定义是否一致，是否同名不同义。
- 单位：百分比、百分点、元、万美元、吨标准煤等是否统一。
- 频率：日/月/季/年是否对齐，是否用插值。
- 时间：时区、统计期、发布日期、修订版本。
- 空间：行政区划变更、边界版本、城市口径。
- 缺失：缺失比例、缺失机制、插值方法。
- 异常：离群点、断点、政策突变。
- 重复：同一来源多次抓取是否去重。
- 交叉验证：至少两个独立来源比对关键指标。
- 因果：相关性不能直接写成因果。

## 7. 常见坑

1. 指标同名不同义（如"城镇化率"口径差异）。
2. 存量与流量混用。
3. 名义值与实际值混用，未说明价格基期。
4. 总量与人均混用。
5. 汇率换算未说明汇率类型和日期。
6. 时间戳时区不一致。
7. 行政区划调整导致长序列断点。
8. 数据修订后旧版本不可复现。
9. API 限流或分页未处理，只取到前几页。
10. 网页改版导致抓取失败，却继续使用旧数据。
11. 忽略许可，把受限数据写进报告或再分发。
12. 把模拟数据说成真实数据。

## 8. DataPlan 模板

```yaml
datasets:
  - name: ""
    purpose: ""
    source: ""
    url: ""
    access: api | download | manual | attachment
    fields: []
    time_range: ""
    spatial_range: ""
    frequency: ""
    unit: ""
    license: ""
    status: available | unavailable | simulated
    fallback: ""
    notes: ""
```

状态含义：

- `available`：已实际获取并验证。
- `unavailable`：尝试过但不可用，需换源。
- `simulated`：为演示模型而生成，必须写明生成方式和假设。

## 9. 引用格式

数据集：

> 机构/作者. 数据集名[DB/OL]. 版本, 年份. URL (访问日期).

竞赛附件：

> 文件名. 题目提供.

正文中每个关键数字都要能对应到引用或附件。

## 10. 禁止事项

- 编造 URL、数值、来源或访问日期。
- 声称下载成功但本地没有文件。
- 绕过付费、登录、验证码或 robots 限制。
- 把模拟数据写成真实数据。
- 忽略许可进行商用或再分发。
- 把相关性直接解释为因果关系。
- 只取 API 第一页就当成全量数据。
