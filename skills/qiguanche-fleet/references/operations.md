# 企管车业务操作

- 查询车辆档案、设备状态和告警分别使用 `query_vehicles`、`query_vehicle_realtime_status` 和 `query_vehicle_alarms`。说明状态的最后上报时间。司机或部门候选不唯一时，先向用户确认。
- 用车申请用 `create_use_car_order`。提交后依据工具回执说明编号、实际状态和下一步审批。遇到 `OLD_FLOW_APPROVER_REQUIRED` 或 `APPROVER_NOT_FOUND`，先请用户确认审批人再预检。车辆信息变化时重新预检。遇到功能关闭、额度限制或其他业务错误时按返回提示处理。
- 撤回用车单用 `revoke_use_car_order`。只有符合企业规则的本人申请可撤回，例如审批中或待派车。遇到 `REVOKED_DENIED`，报告当前状态并引导用户到企管车 App 核对。
- 车务登记用 `create_car_record`，新增车辆用 `create_vehicle`。保险及年检登记时确认到期日。更正使用 `correct_car_record`，核对原单号、操作者和可更正时限，预检时展示新旧差异。车辆变更需按后台流程核对。提交后按回执告知新单号及原单据处理结果。
- 加油以外的车务登记或更正可以附最多 3 个工具支持的 HTTP(S) JPG/PNG 图片链接。缺少可用链接时先说明当前输入方式。
- 查到期、费用、利用率和异常用对应的 `analyze_*` 聚合工具。保留统计范围和工具返回的口径。
