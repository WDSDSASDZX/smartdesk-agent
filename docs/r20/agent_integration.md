# R20 Robot Agent Integration

This project treats the TARKBOT R20 as a ROS robot controlled by the Agent layer.

## Confirmed From The R20 Documents

- The package name is `tarkbot_robot`.
- The chassis launch file is `tarkbot_robot/launch/robot.launch`.
- The R20 chassis driver subscribes to `/cmd_vel`.
- `/cmd_vel` uses `geometry_msgs/Twist`.
- The chassis driver publishes robot feedback such as `/odom`, `/imu`, and `/bat_vol`.
- The robot also subscribes to `/beep` using `std_msgs/Int8`.
- RGB light control is exposed as the `/Light_Server` service with `tarkbot_robot/Light_Set`.
- Navigation can be built on top of `move_base`; RViz-style goals are published to `/move_base_simple/goal`.

## Agent Architecture

```text
User natural language
  -> IntentRouter
  -> TaskPlanner
  -> RobotTool
  -> R20 adapter
  -> ROS /cmd_vel or /move_base_simple/goal
  -> R20 chassis driver
```

## Demo Commands

```text
机器人前进1秒
机器人后退1秒
机器人左转0.8秒
机器人右转0.8秒
机器人左移0.8秒
机器人右移0.8秒
停止机器人
读取机器人状态和电量
导航到 1.0 0.5
机器人蜂鸣器响一下
机器人打开红色警示灯
```

## Local Mock Test

```powershell
python -B scripts\r20_smoke.py FORWARD --backend mock
python -B scripts\r20_smoke.py STOP --backend mock
python -B scripts\r20_smoke.py STRAFE_LEFT --backend mock
python -B scripts\r20_smoke.py BEEP --backend mock
python -B scripts\r20_smoke.py LIGHT_RED --backend mock
```

Mock mode writes command events to `data/robot_events.json`.

## Real R20 Test Through Rosbridge

On the R20 robot computer, start the robot bringup and rosbridge:

```bash
roslaunch tarkbot_robot robot.launch
roslaunch rosbridge_server rosbridge_websocket.launch
```

On this Windows project:

```powershell
$env:R20_ROBOT_BACKEND="rosbridge"
$env:R20_ROSBRIDGE_URL="ws://192.168.101.144:9090"
python -B scripts\r20_smoke.py STOP
python -B scripts\r20_smoke.py FORWARD
python -B scripts\r20_smoke.py BEEP
python -B scripts\r20_smoke.py LIGHT_RED
```

The launch file in `docs/tarkbot_robot/launch/robot.launch` defaults to:

- `robot_type`: `r20_mec`
- `robot_port`: `/dev/tarkbot_base`
- `robot_port_baud`: `230400`
- `cmd_vel_topic`: `cmd_vel`
- `odom_topic`: `odom`
- `imu_topic`: `imu`
- `battery_topic`: `bat_vol`

The implementation clamps speed and duration using the `R20_MAX_*` settings in
`app/utils/config.py` so demo commands do not run forever.
