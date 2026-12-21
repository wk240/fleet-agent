# 企管车业务操作

## 查询与分析

- 查询车辆档案、设备状态和告警分别用 `query_vehicles`、`query_vehicle_realtime_status` 和 `query_vehicle_alarms`。用最后上报时间解释实时状态。只在有告警记录时确认该次告警。
- 查司机及驾照使用 `query_drivers`。部门归属或部门筛选使用 `query_depts` 获取部门树并核对 `dept_id`。同名候选按部门、绑定车辆等已有信息消歧。
- 查用车进度用 `query_use_car_orders`。单次时间跨度最多 90 天。分别核对申请和派车状态，以申请编号 `apply_id` 定位撤回对象。
- 查出车利用率或长期闲置用 `analyze_vehicle_utilization`，查费用突增、高频告警或长时间离线用 `analyze_anomalies`。按核心指标、异常明细和下一步行动组织答复，保留 `caliber_note` 及返回上限。

## 用车申请和撤回

- 用 `create_use_car_order` 预检。核对起止时间、出发地、目的地、事由和车型，用户指定车辆时先确认车辆档案。提交后依回执说明申请编号、实际状态和下一步审批。
- 遇到 `OLD_FLOW_APPROVER_REQUIRED`，询问审批人姓名并用 `approver_nickname` 重新预检。遇到 `APPROVER_NOT_FOUND`，请用户核对姓名后再预检。遇到 `VEHICLE_CHANGED`，先重新确认车辆，再发起预检。每次都展示新的摘要，等待用户确认。
- 遇到 `INTERNAL_DISABLED` 或 `WEEKLY_LIMIT`，说明原因并引导用户前往企管车 App 或小程序处理。遇到 `PLATFORM_*` 且提交结果不明，先查申请记录，核实是否已经提交。
- 用 `revoke_use_car_order` 撤回本人提交、仍处于审批中或待派车的申请。先核对申请编号和状态，再按共用流程预检。遇到 `REVOKED_DENIED` 时说明当前状态或权限限制，并引导用户在企管车 App 核对。成功后按回执告知已撤销或派单前已取消。

## 车辆档案、车务登记和更正

- 新增车辆用 `create_vehicle`。先按完整车牌查已有档案，匹配到现有车辆时核对用户要处理的对象。
- 车务登记用 `create_car_record`。保险和年检必须先取得到期日 `expire_date`。发生日与到期日分别核实。登记加油前，按[加油核验](fuel.md)核对疑似重复和票据字段。
- 更正用 `correct_car_record`，限本人在 24 小时内经企管车助手登记的记录。凭 `receipt_code` 定位原单，逐项展示预检返回的新旧差异。车辆换错、超过时限或收到 `CORRECT_DENIED` 时，说明自助更正限制并指引用户到企管车 App 或后台按企业流程处理。成功后按回执告知新单号及原单作废情况。
- 登记或更正可以用 `image_urls` 附最多 3 个可访问的 HTTP(S) JPG 或 PNG 图片链接。只使用用户提供的有效链接。用户只有本地图片时，可提取票据信息供核验，并说明当前工具需要图片链接才能随单附图。
