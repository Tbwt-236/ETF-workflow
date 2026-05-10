"""
技术指标计算模块

支持的技术指标:
- MA (移动平均线)
- MACD (指数平滑异同移动平均线)
- KDJ (随机指标)
- BOLL (布林带)
- RSI (相对强弱指标)
- BIAS (乖离率)
"""

from __future__ import annotations


def ma(closes: list[float], period: int) -> float | None:
    """计算简单移动平均线（SMA）。

    Args:
        closes: 收盘价序列（按时间正序，最旧在前）。
        period: 均线周期。

    Returns:
        最近一期的MA值，数据不足返回None。
    """
    if len(closes) < period:
        return None
    return sum(closes[-period:]) / period


def ema(closes: list[float], period: int) -> list[float]:
    """计算指数移动平均线（EMA）序列。"""
    if not closes:
        return []
    k = 2 / (period + 1)
    result = [closes[0]]
    for price in closes[1:]:
        result.append(price * k + result[-1] * (1 - k))
    return result


def macd(
    closes: list[float],
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> dict[str, float | None]:
    """计算MACD指标。

    Returns:
        {"DIF": ..., "DEA": ..., "MACD": ...}
        MACD柱 = (DIF - DEA) * 2
    """
    if len(closes) < slow:
        return {"DIF": None, "DEA": None, "MACD": None}

    ema_fast = ema(closes, fast)
    ema_slow = ema(closes, slow)

    dif_series = [f - s for f, s in zip(ema_fast, ema_slow)]
    dea_series = ema(dif_series, signal)

    dif = dif_series[-1]
    dea = dea_series[-1]
    macd_val = (dif - dea) * 2

    return {
        "DIF": round(dif, 4),
        "DEA": round(dea, 4),
        "MACD": round(macd_val, 4),
    }


def kdj(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    n: int = 9,
    m1: int = 3,
    m2: int = 3,
) -> dict[str, float | None]:
    """计算KDJ指标。

    Args:
        highs: 最高价序列。
        lows: 最低价序列。
        closes: 收盘价序列。
        n: RSV周期，默认9。
        m1: K值平滑周期，默认3。
        m2: D值平滑周期，默认3。

    Returns:
        {"K": ..., "D": ..., "J": ...}
    """
    length = len(closes)
    if length < n:
        return {"K": None, "D": None, "J": None}

    rsv_list = []
    for i in range(n - 1, length):
        window_high = max(highs[i - n + 1 : i + 1])
        window_low = min(lows[i - n + 1 : i + 1])
        if window_high == window_low:
            rsv_list.append(50.0)
        else:
            rsv_list.append((closes[i] - window_low) / (window_high - window_low) * 100)

    k_val = 50.0
    d_val = 50.0
    for rsv in rsv_list:
        k_val = (m1 - 1) / m1 * k_val + 1 / m1 * rsv
        d_val = (m2 - 1) / m2 * d_val + 1 / m2 * k_val

    j_val = 3 * k_val - 2 * d_val

    return {
        "K": round(k_val, 4),
        "D": round(d_val, 4),
        "J": round(j_val, 4),
    }


def boll(
    closes: list[float],
    period: int = 20,
    num_std: float = 2.0,
) -> dict[str, float | None]:
    """计算布林带指标。

    Returns:
        {"UPPER": 上轨, "MID": 中轨, "LOWER": 下轨}
    """
    if len(closes) < period:
        return {"UPPER": None, "MID": None, "LOWER": None}

    window = closes[-period:]
    mid = sum(window) / period
    variance = sum((x - mid) ** 2 for x in window) / period
    std = variance ** 0.5

    return {
        "UPPER": round(mid + num_std * std, 4),
        "MID": round(mid, 4),
        "LOWER": round(mid - num_std * std, 4),
    }


def rsi(closes: list[float], period: int = 14) -> float | None:
    """计算RSI指标。

    使用平滑移动平均（SMA/Wilder方法）。
    """
    if len(closes) < period + 1:
        return None

    gains = []
    losses = []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    return round(100 - 100 / (1 + rs), 4)


def bias(closes: list[float], period: int) -> float | None:
    """计算乖离率（BIAS）。

    BIAS = (当前价 - MA) / MA * 100
    """
    ma_val = ma(closes, period)
    if ma_val is None or ma_val == 0:
        return None
    return round((closes[-1] - ma_val) / ma_val * 100, 4)


# ---- 辅助函数 ----

def consecutive_up_days(closes: list[float]) -> int:
    """从最近一天向前统计连涨天数。"""
    count = 0
    for i in range(len(closes) - 1, 0, -1):
        if closes[i] > closes[i - 1]:
            count += 1
        else:
            break
    return count


def consecutive_down_days(closes: list[float]) -> int:
    """从最近一天向前统计连跌天数。"""
    count = 0
    for i in range(len(closes) - 1, 0, -1):
        if closes[i] < closes[i - 1]:
            count += 1
        else:
            break
    return count


def max_drawdown(prices: list[float]) -> float:
    """计算最大回撤。

    Returns:
        最大回撤比例（正数，如0.2表示20%回撤）。
    """
    if len(prices) < 2:
        return 0.0
    peak = prices[0]
    mdd = 0.0
    for price in prices[1:]:
        if price > peak:
            peak = price
        dd = (peak - price) / peak
        if dd > mdd:
            mdd = dd
    return round(mdd, 6)


def new_high_count(closes: list[float], n: int) -> int:
    """统计最近n天内创新高的次数。"""
    if len(closes) < 2:
        return 0
    window = closes[-n:] if len(closes) >= n else closes
    count = 0
    running_max = window[0]
    for i in range(1, len(window)):
        if window[i] > running_max:
            count += 1
            running_max = window[i]
    return count


INDICATOR_REGISTRY: dict[str, callable] = {
    "MACD": macd,
    "KDJ": kdj,
    "BOLL": boll,
    "RSI": rsi,
    "MA": ma,
    "BIAS": bias,
}
