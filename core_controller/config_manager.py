"""ConfigManager — Quan ly tham so cau hinh cho bot strategy"""

from config import Config
from utils.logger import logger


class ConfigManager:
    """Quan ly viec lay va cap nhat tham so cau hinh cho bot.

    Chuc nang:
      - Lay tham so strategy tu Config
      - Cap nhat va luu cai dat
      - Tao lai strategy voi tham so moi
    """

    @staticmethod
    def get_strategy_params_dict():
        """Lay tham so Enhanced Strategy tu Config duoi dang dict"""
        return {
            'ma_short': Config.ENHANCED_MA_SHORT,
            'ma_long': Config.ENHANCED_MA_LONG,
            'ma_trend': Config.ENHANCED_MA_TREND,
            'rsi_period': Config.ENHANCED_RSI_PERIOD,
            'rsi_overbought': Config.ENHANCED_RSI_OVERBOUGHT,
            'rsi_oversold': Config.ENHANCED_RSI_OVERSOLD,
            'macd_fast': Config.ENHANCED_MACD_FAST,
            'macd_slow': Config.ENHANCED_MACD_SLOW,
            'macd_signal': Config.ENHANCED_MACD_SIGNAL,
            'bb_period': Config.ENHANCED_BB_PERIOD,
            'bb_std': Config.ENHANCED_BB_STD,
            'min_confirmation': Config.ENHANCED_MIN_CONFIRMATION,
            'min_volatility': Config.ENHANCED_MIN_VOLATILITY,
        }

    @staticmethod
    def get_multi_timeframe_params():
        """Lay tham so multi-timeframe tu Config"""
        return {
            'multi_timeframe_enabled': Config.MULTI_TIMEFRAME_ENABLED,
            'multi_timeframe_frames': Config.MULTI_TIMEFRAME_FRAMES,
            'multi_timeframe_weights': Config.MULTI_TIMEFRAME_WEIGHTS,
            'multi_timeframe_consensus_threshold': Config.MULTI_TIMEFRAME_CONSENSUS_THRESHOLD,
            'multi_timeframe_conflict_tolerance': Config.MULTI_TIMEFRAME_CONFLICT_TOLERANCE,
        }

    @staticmethod
    def update_and_save(key, value):
        """Cap nhat Config va luu vao file user_settings.json"""
        Config.update_config(key, value)

    @staticmethod
    def reinitialize_strategy(bot_controller):
        """Khoi tao lai strategy voi tham so moi tu Config

        Args:
            bot_controller: BotController instance (can .strategy, .market_controller, .trade_controller)
        """
        try:
            from strategies.strategy_factory import StrategyFactory

            with bot_controller.state.lock:
                strategy_name = Config.STRATEGY_NAME
                new_strategy = StrategyFactory.create_strategy(
                    strategy_name,
                    bot_controller.market_controller.market_data_obj,
                    bot_controller.trade_controller.trade_executor,
                    **ConfigManager.get_strategy_params_dict()
                )

                bot_controller.strategy = new_strategy

                if hasattr(new_strategy, 'on_params_updated'):
                    new_strategy.on_params_updated()

                logger.info(f'Da khoi tao lai chien luoc {strategy_name} voi tham so moi tu Config')
                return True
        except Exception as e:
            logger.error(f'Loi khi khoi tao lai chien luoc: {e}')
            return False

    @staticmethod
    def get_advanced_analysis_params():
        """Lay tham so cho AdvancedAnalyzer"""
        return {
            'volatility_timeframe': Config.VOLATILITY_TIMEFRAME,
            'min_volatility': Config.MIN_VOLATILITY,
            'adaptive_enabled': Config.ADAPTIVE_PARAMETERS_ENABLED,
        }
