# ray start --head --port=6380 --node-ip-address=192.168.5.100
# ray start --head --port=6380 --node-ip-address=192.168.5.104 --dashboard-host=0.0.0.0
RAY_ENABLE_WINDOWS_OR_OSX_CLUSTER=1
ray start --head --port=6380 --node-ip-address=192.168.5.100 --dashboard-host=0.0.0.0
