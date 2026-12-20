# 加油核验

用于核对加油票据、加油流水、可能重复的登记及里程异常。

1. 用 `query_vehicles` 确认车辆，收集票据上的发生时间、实付金额、升数、站点及里程信息。金额统一为元，油量用升，里程用公里。票据显示折扣或超出可核对范围时，说明金额口径。
2. 用 `query_car_records`，指定 `record_type: refuel`、完整车牌和与票据相关的日期范围。`plate_keyword` 是模糊匹配，逐条核对返回的完整 `plate_number`。分页结果只覆盖已取回的记录。先以同车同日同金额筛候选，再核对站点、时间、票据及已有单号。用返回的 `fuel_liters` 核算升数，用 `odometer_km` 核对仪表里程。字段缺失时查票据或后台台账。`receipt_code` 是企管车单号，商户票据号以原始票据为准。
3. 用实付金额除以有效升数计算单价。与票据金额不一致时先核对优惠、折扣或组合支付。比较里程时按发生时间排序，拟登记记录应在前后两条可信里程之间。先排查时间填错、里程抄录错误或里程表更换，超出企业配置的阈值时按企业规则复核。同日只有日期的记录不能判断先后。
4. 给出已核实信息、疑似重复记录的匹配依据、缺项和下一步。没有候选只能说明已查询范围内没有匹配。只核验的请求到此为止。确需登记时，通过 `create_car_record` 传 `record_type: refuel` 预检。附票据时可通过 `image_urls` 提供最多 3 个可访问的 HTTP(S) JPG 或 PNG 链接。展示车辆、发生时间、金额、油量、里程、票据及未消除的疑点，等用户明确确认再提交。

## 检查脚本

运行 `python3 -B scripts/check-fuel-record.py` 并从 stdin 提供 JSON。`record` 是待核验对象，`history` 是取得的候选历史数组。使用 `plate_number`、`occur_time`、`amount`，有证据时添加 `fuel_liters`、`odometer_km`、`site_or_org`。历史记录可携带 `id`、`receipt_code` 定位。发生时间统一为企业当地时间，格式 `YYYY-MM-DD HH:MM:SS` 或 `YYYY-MM-DD`。根据 `unit_price`、`duplicate_candidates` 和 `issues` 判断核查范围，保留缺失字段为未知。
