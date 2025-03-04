import numpy as np

class TechnicalIndicators:
    @staticmethod
    def calculate_sma(prices, period):
        return np.mean(prices[-period:])

    @staticmethod
    def calculate_rsi(prices, period=14):
        deltas = np.diff(prices)
        seed = deltas[:period+1]
        up = seed[seed >= 0].mean()
        down = -seed[seed < 0].mean()
        rs = up/down
        rsi = np.zeros_like(prices)
        rsi[:period] = 100. - 100./(1.+ rs)
        return rsi
