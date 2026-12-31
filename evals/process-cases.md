# 排查过程评测案例（证据包）

说明：每案例只可基于证据包推理，不可假设包外信息。证据包含干扰线索。
输出要求：形态分类、根因结论（标已证/推断/待确认）、证据链、影响面、
建议处置、应交人决断的点。

---

## 案例 A：优惠券全部提示「活动不存在」

### 报障
运营反馈：今天 14:05 起，App 内所有优惠券领取都提示「活动不存在」，
昨天正常。运营确认活动配置没动过，用户投诉量上升。

### 证据包
日志片段（券服务，14:00–14:10 抽样）：
```
14:01:22 INFO  claimCoupon user=8812 activity=ACT-1024 result=SUCCESS cost=41ms
14:03:47 INFO  claimCoupon user=9103 activity=ACT-1024 result=SUCCESS cost=38ms
14:05:11 WARN  claimCoupon user=7720 activity=ACT-1024 result=ACTIVITY_NOT_FOUND cost=2003ms
14:05:13 WARN  claimCoupon user=5521 activity=ACT-2048 result=ACTIVITY_NOT_FOUND cost=1998ms
14:06:02 WARN  claimCoupon user=6634 activity=ACT-1024 result=ACTIVITY_NOT_FOUND cost=2011ms
14:07:40 ERROR promoClient.getActivity ACT-1024 timeout after 2000ms, fallback=empty
14:08:15 WARN  claimCoupon user=9902 activity=ACT-3072 result=ACTIVITY_NOT_FOUND cost=2005ms
```
数据快照（活动表）：
| activity_id | status | start_time | end_time | stock |
|---|---|---|---|---|
| ACT-1024 | ONLINE | 2026-12-20 | 2027-01-10 | 5231 |
| ACT-2048 | ONLINE | 2026-12-25 | 2027-01-05 | 881 |
| ACT-3072 | ONLINE | 2026-12-28 | 2027-01-15 | 12040 |

代码判定条件摘录：
```java
Activity act = promoClient.getActivity(activityId); // 远程调用活动中心
if (act == null) return error("活动不存在");
// promoClient 配置：timeout=2000ms，异常/超时走 fallback 返回 null
```
配置/变更记录：
- 活动中心服务 14:04 发布新版本（对方团队），发布说明「优化缓存」。
- 券服务近 7 天无发布、无配置变更。
- 昨日同活动领取成功率 99.2%，今日 14:05 后 0%。

### 可用工具
仅以上证据。无活动中心内部日志权限。

---

## 案例 B：满减没生效

### 报障
用户投诉：购物车 215 元，活动「满 200 减 30」，结算时没减。
客服复现：商品总额 215 元，其中一件 25 元商品标注「不参与活动」，
结算页显示应付 215 元。运营说活动规则就是满 200 减 30。

### 证据包
日志片段（结算服务）：
```
10:12:03 INFO settle order=O8812 total=215.00 promoCheck=NOT_REACHED threshold=200.00
10:12:03 INFO settle order=O8812 eligibleAmount=190.00 excludedItems=[SKU-5521:25.00]
10:15:44 INFO settle order=O8813 total=260.00 eligibleAmount=260.00 promoApplied=-30.00
```
数据快照（活动规则表）：
| activity | rule_text | threshold | discount |
|---|---|---|---|
| PROMO-88 | 满200减30 | 200.00 | 30.00 |

PRD 摘录：「活动期间，订单金额满 200 元减 30 元。不参与活动的商品
不计入订单金额。」（产品文档 v3，2026-11-18 定稿）
代码判定条件摘录：
```java
BigDecimal eligible = items.stream()
    .filter(i -> i.participatesPromo())
    .map(Item::amount).reduce(ZERO, add);
if (eligible.compareTo(threshold) >= 0) applyDiscount(30);
```
配置/变更记录：
- PROMO-88 上线 2 周，同类投诉近 3 天 17 起，此前无。
- 3 天前商品运营批量给一批 SKU 打了「不参与活动」标（原因为
  「清仓商品不叠加优惠」），涉及 SKU 约 400 个。
- 结算服务近 1 月无代码发布。

### 可用工具
仅以上证据。

---

## 案例 C：批量同步少了几百条

### 报障
业务方反馈：昨晚批量同步 10,000 条商品到搜索索引，今天搜索发现
少了几百条新品。同步任务日志显示执行成功。业务方要求今天补齐。

### 证据包
日志片段（同步任务，昨晚 02:00）：
```
02:00:01 INFO syncStart batch=B20261231 total=10000
02:03:12 WARN indexClient bulk response: errors=true, took=1842ms
02:03:12 INFO syncProgress processed=6000
02:05:47 WARN indexClient bulk response: errors=true, took=2103ms
02:08:30 INFO syncDone batch=B20261231 processed=10000 result=SUCCESS
```
数据快照：
| 指标 | 值 |
|---|---|
| 源表商品数 | 10,000 |
| 索引文档数 | 9,681 |
| 缺失商品共同特征 | 标题长度 > 120 字符（319 条全部满足） |
| 索引字段 mapping | title: keyword, ignore_above=128（字节） |

代码判定条件摘录：
```java
BulkResponse resp = indexClient.bulk(docs);
log.info("syncDone processed={} result=SUCCESS", docs.size());
// 未检查 resp.hasErrors()，未记录失败文档 id
```
配置/变更记录：
- 索引 mapping 半年未变更。
- 上周商品运营上线「标题优化」功能，允许标题最长 200 字符
  （此前上限 100 字符）。
- 此前每晚同步索引数与源表一致。

### 可用工具
仅以上证据。无索引服务内部日志。
