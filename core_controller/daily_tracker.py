"""DailyLossTracker — Theo doi rui ro hang ngay cho scalping."""

from datetime import datetime, timedelta
from utils.logger import logger


class DailyLossTracker:
    """Theo doi P&L hang ngay va gioi han thua lo lien tiep.

    Dung de bao ve tai khoan nho:
      - Max loss/ngay (mac dinh 5%)
      - Max consecutive losses (mac dinh 3)
      - Tu dong tam dung khi vuot nguong
      - Tu reset vao ngay moi
    """

    def __init__(self):
        self.daily_pnl = 0.0
        self.daily_start_balance = 0.0
        self.current_balance = 0.0
        self.consecutive_losses = 0
        self.total_trades_today = 0
        self.winning_trades_today = 0
        self.last_trade_date = None
        self.paused_until = None
        self.pause_reason = ""

    def set_balance(self, balance):
        """Cap nhat balance hien tai. Tu dong reset neu sang ngay moi."""
        today = datetime.now().date()

        if self.last_trade_date != today:
            self._reset_daily(today, balance)

        self.current_balance = balance
        if self.daily_start_balance <= 0:
            self.daily_start_balance = balance

    def _reset_daily(self, today, balance):
        self.daily_pnl = 0.0
        self.daily_start_balance = balance
        self.consecutive_losses = 0
        self.total_trades_today = 0
        self.winning_trades_today = 0
        self.last_trade_date = today
        self.paused_until = None
        self.pause_reason = ""
        logger.info(f"DailyLossTracker: Reset cho ngay moi {today}")

    def record_trade(self, pnl, max_daily_loss_pct=5.0, max_consecutive_losses=3,
                     pause_minutes=30):
        """Ghi nhan ket qua giao dich.

        Args:
            pnl: Loi nhuan/lo cua giao dich (am la lo)
            max_daily_loss_pct: % lo toi da/ngay
            max_consecutive_losses: So lan thua lien tiep toi da
            pause_minutes: Thoi gian tam dung (phut)

        Returns:
            bool: True neu van duoc phep giao dich
        """
        today = datetime.now().date()
        if self.last_trade_date != today:
            self._reset_daily(today, self.current_balance)

        self.total_trades_today += 1
        self.daily_pnl += pnl

        if pnl > 0:
            self.consecutive_losses = 0
            self.winning_trades_today += 1
        else:
            self.consecutive_losses += 1

        # Kiem tra daily loss limit
        if self.daily_start_balance > 0:
            daily_loss_pct = abs(self.daily_pnl) / self.daily_start_balance * 100
            if self.daily_pnl < 0 and daily_loss_pct >= max_daily_loss_pct:
                self.paused_until = datetime.now() + timedelta(minutes=pause_minutes)
                self.pause_reason = f"Lo ngay {daily_loss_pct:.1f}% >= {max_daily_loss_pct}%"
                logger.important(f"DUNG GIAO DICH: {self.pause_reason} — tam dung den {self.paused_until}")
                return False

        # Kiem tra consecutive losses
        if self.consecutive_losses >= max_consecutive_losses:
            self.paused_until = datetime.now() + timedelta(minutes=pause_minutes)
            self.pause_reason = f"Thua lien tiep {self.consecutive_losses} lenh"
            logger.important(f"DUNG GIAO DICH: {self.pause_reason} — tam dung den {self.paused_until}")
            return False

        return True

    def is_trading_allowed(self):
        """Kiem tra xem co duoc phep giao dich khong.

        Returns:
            tuple: (allowed, reason)
        """
        if self.paused_until:
            now = datetime.now()
            if now < self.paused_until:
                remaining = (self.paused_until - now).seconds // 60
                return False, f"{self.pause_reason} — con {remaining} phut"
            else:
                self.paused_until = None
                self.pause_reason = ""
        return True, "OK"

    def get_stats(self):
        """Tra ve thong ke hang ngay."""
        return {
            'daily_pnl': round(self.daily_pnl, 4),
            'daily_start_balance': round(self.daily_start_balance, 2),
            'consecutive_losses': self.consecutive_losses,
            'total_trades_today': self.total_trades_today,
            'winning_trades_today': self.winning_trades_today,
            'win_rate_today': round(self.winning_trades_today / max(1, self.total_trades_today) * 100, 1),
            'paused': self.paused_until is not None,
            'pause_reason': self.pause_reason,
        }
