import logging
import pytz
import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime
from scipy.signal import find_peaks

logger = logging.getLogger(__name__)

class MT5DataAnalyzer:
    def __init__(self, account, password, server):
        self.account = account
        self.password = password
        self.server = server
        self._initialize_mt5()

    def _initialize_mt5(self):
        """Initialize MT5 connection with error handling"""
        try:
            if not mt5.initialize():
                error = mt5.last_error()
                logger.error(f"MT5 Initialization failed: {error}")
                raise RuntimeError(f"MT5 Initialization failed: {error}")
            
            if not mt5.login(self.account, password=self.password, server=self.server):
                error = mt5.last_error()
                logger.error(f"Failed to connect to account #{self.account}: {error}")
                raise RuntimeError(f"Failed to connect to MT5 account: {error}")
        except Exception as e:
            logger.error(f"MT5 initialization error: {str(e)}")
            raise

    def get_symbol_info(self, symbol):
        """Retrieve symbol information"""
        try:
            asset = mt5.symbol_info(symbol)
            if not asset:
                logger.error(f"Failed to retrieve symbol info for {symbol}")
                raise RuntimeError(f"Failed to retrieve symbol info for {symbol}")
            return asset.description
        except Exception as e:
            logger.error(f"Error retrieving symbol info for {symbol}: {str(e)}")
            return None

    def get_available_symbols(self):
        """Retrieve list of available symbols"""
        try:
            symbols = mt5.symbols_get()
            if not symbols:
                logger.error("Failed to retrieve available symbols")
                raise RuntimeError("Failed to retrieve available symbols")
            return [symbol.name for symbol in symbols if symbol.visible]
        except Exception as e:
            logger.error(f"Error retrieving symbols: {str(e)}")
            return []

    def compute_smoothed_data(self, df, period=14):
        """Compute smoothed ATR and close price."""
        try:
            df['atr'] = df['high'] - df['low']  # Simplified ATR calculation
            df['atr_smooth'] = df['atr'].rolling(window=period).mean()
            df['close_smooth'] = df['close'].rolling(window=period).mean()
            return df.dropna()
        except Exception as e:
            logger.error(f"Error computing smoothed data: {str(e)}")
            raise

    def get_download_data(self, symbol, timeframe, start_date, num_bars):
        """Download historical data for a symbol"""
        try:
            valid_timeframes = [
                mt5.TIMEFRAME_M1, mt5.TIMEFRAME_M5, mt5.TIMEFRAME_H1, mt5.TIMEFRAME_H4,
                mt5.TIMEFRAME_D1, mt5.TIMEFRAME_W1, mt5.TIMEFRAME_MN1
            ]
            if timeframe not in valid_timeframes:
                logger.error(f"Invalid timeframe: {timeframe}")
                raise ValueError(f"Invalid timeframe: {timeframe}")

            if not mt5.symbol_select(symbol, True):
                logger.error(f"Failed to select symbol {symbol}")
                raise RuntimeError(f"Failed to select symbol {symbol}")
            
            timezone = pytz.timezone("Etc/UTC")
            try:
                utc_from = datetime.strptime(start_date, '%Y-%m-%d').replace(tzinfo=timezone)
            except ValueError as e:
                logger.error(f"Invalid date format: {e}")
                raise ValueError(f"Invalid date format: {e}")

            rates = mt5.copy_rates_from(symbol, timeframe, utc_from, num_bars)
            
            if rates is None or len(rates) == 0:
                logger.error(f"No data available for {symbol}")
                raise RuntimeError(f"No data available for {symbol}")
            
            df = pd.DataFrame(rates)
            df['time'] = pd.to_datetime(df['time'], unit='s')
            df.columns = df.columns.str.lower()
            
            for col in ['open', 'high', 'low', 'close']:
                df[col] = df[col].astype(float)
            
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                logger.error(f"Failed to get symbol info for {symbol}")
                raise RuntimeError(f"Failed to get symbol info for {symbol}")
            
            df = df.round(symbol_info.digits)
            df = self.compute_smoothed_data(df)
            return df

        except Exception as e:
            logger.error(f"Error downloading data for {symbol}: {str(e)}")
            raise

    def get_signals(self, df):
        """Generate trading signals based on smoothed data"""
        try:
            if 'atr_smooth' not in df.columns or 'close_smooth' not in df.columns:
                logger.error("Required columns (atr_smooth, close_smooth) not found in DataFrame")
                raise ValueError("Required columns not found in DataFrame")
            if len(df) < 15:
                logger.warning("Insufficient data points for signal generation")
                return pd.DataFrame()

            atr = df['atr_smooth'].iloc[-1]
            peaks_idx, _ = find_peaks(df['close_smooth'], distance=15, width=3, prominence=atr)
            troughs_idx, _ = find_peaks(-df['close_smooth'], distance=15, width=3, prominence=atr)
            
            signals = []
            for idx in peaks_idx:
                signals.append({
                    'time': df['time'].iloc[idx],
                    'type': 'Sell',
                    'price': df['close_smooth'].iloc[idx]
                })
            for idx in troughs_idx:
                signals.append({
                    'time': df['time'].iloc[idx],
                    'type': 'Buy',
                    'price': df['close_smooth'].iloc[idx]
                })
            
            return pd.DataFrame(signals)

        except Exception as e:
            logger.error(f"Error generating signals: {str(e)}")
            return pd.DataFrame()

    def shutdown(self):
        """Shutdown MT5 connection"""
        try:
            if mt5.initialize():  # Check if MT5 is active
                mt5.shutdown()
                logger.info("MT5 shutdown successfully")
        except Exception as e:
            logger.error(f"Error during MT5 shutdown: {str(e)}")