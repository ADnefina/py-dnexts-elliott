from datetime import datetime
import pytz

tz = pytz.timezone("Asia/Shanghai")
dt_object = datetime.strptime("2021-11-15 00:00:00", "%Y-%m-%d %H:%M:%S")
dt_with_tz = tz.localize(dt_object)
print(dt_with_tz)  # 2021-11-15 00:00:00+08:00

timestamp_with_tz = int(dt_with_tz.timestamp())  # 1636905600
print(timestamp_with_tz)

str1 = datetime.utcfromtimestamp(timestamp_with_tz)  # 2021-11-14 16:00:00 (UTC)
print(str1)

str2 = datetime.fromtimestamp(timestamp_with_tz, pytz.timezone("Asia/Shanghai"))
print(str2)
