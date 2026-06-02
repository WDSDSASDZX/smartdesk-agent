# TARKBOT R20 Vendor Source Placeholder

Put the local `tarkbot_robot` ROS package here when you need to inspect or
re-align the Agent adapter with the vendor driver.

This repository does not commit the vendor package source by default. The Agent
integration only depends on the public ROS interface used by the package:

- `cmd_vel` / `geometry_msgs/Twist`
- `odom` / `nav_msgs/Odometry`
- `imu` / `sensor_msgs/Imu`
- `bat_vol` / `std_msgs/Float32`
- `beep` / `std_msgs/Int8`
- `Light_Server` / `tarkbot_robot/Light_Set`
