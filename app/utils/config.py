"""Central configuration values used by ingestion and vector search."""

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"

# Number of overlapping characters kept between neighboring chunks.
chunk_overlap = 10

# Target character length for each text chunk.
chunk_size = 50

# Separator priority for RecursiveCharacterTextSplitter.
separators = ["\n\n", "\n", "\u3002", "\uff01", "\uff1f", ";", "\uff1b", ",", "\uff0c", " ", ""]

# JSON registry path that stores hashes for already-ingested files.
md5_path = str(DATA_DIR / "registry" / "registry.json")

# JSON document store path.
doc_store_path = str(DATA_DIR / "doc_store")

# Embedding model name passed to DashScopeEmbeddings.
embedding_model_name = "text-embedding-v1"
chat_model_name = "qwen-turbo"
collection_name = "smartdesk_knowledge_base"
persist_directory = str(DATA_DIR / "vectorstore")
similarity_threshold = 2

# Default embedded-device channel.
# Use "serial" for the STM32 board connected through USB-UART; switch to
# "mock" if you want to demo without hardware.
device_default_id = "stm32f767-apollo"
device_adapter = "serial"
device_serial_port = "COM3"
device_serial_baudrate = 115200
device_serial_timeout = 1.5

# R20 robot control channel.
# Keep "mock" for demos without the physical robot. Use "rosbridge" after
# starting rosbridge_server on the robot computer.
r20_robot_id = "tarkbot-r20"
r20_backend = "mock"
r20_rosbridge_url = "ws://192.168.101.144:9090"
r20_cmd_vel_topic = "/cmd_vel"
r20_goal_topic = "/move_base_simple/goal"
r20_beep_topic = "/beep"
r20_light_service = "/Light_Server"
r20_battery_topic = "/bat_vol"
r20_odom_topic = "/odom"
r20_imu_topic = "/imu"
r20_linear_speed = 0.18
r20_angular_speed = 0.55
r20_max_linear_speed = 0.35
r20_max_angular_speed = 1.0
r20_default_duration = 0.8
r20_max_duration = 3.0
