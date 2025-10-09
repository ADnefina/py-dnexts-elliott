import json
from binance.um_futures import UMFutures


api_key = "ktMb7b6MBZd9lAJIAfbdIfMv6geUsPxx29tnqoBnOXafkeIfb4jYQ9SBybVuVBDC"
api_secret = "Psi6jsupG3ARmgcPsxdTMtg7C3Zwjdkxv3kLWyBOiLT0dzRbrxloBYA17oVoX6rc"

# base_url
# base_url = "https://testnet.binancefuture.com"  # 测试网
base_url = "https://fapi.binance.com"  # U本位永续合约 (UMFutures)


# ======== 2. 创建客户端 ========
client = UMFutures(key=api_key, secret=api_secret, base_url=base_url)

# ======== 3. 查询账户信息 ========
account_info = client.account()
print("account_info:")
print(json.dumps(account_info, indent=4, ensure_ascii=False))

balance_info = client.balance()
print("balance_info:")
print(json.dumps(balance_info, indent=4, ensure_ascii=False))

# 筛选 USDT
usdt_info = next((b for b in balance_info if b["asset"] == "USDT"), None)
print("usdt_info:")
print(json.dumps(usdt_info, indent=4, ensure_ascii=False))

# ======== 4. 查询BTCUSDT的当前价格 ========
price = client.ticker_price(symbol="BTCUSDT")
print("BTCUSDT 当前价格：", price)
