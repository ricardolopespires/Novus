from datetime import datetime, timedelta
import pandas as pd
import pytz
import logging
from .services import MT5Connector
from .models import Asset

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SignalRecommendationSystem:
    def __init__(self, account=None, password=None, server=None):
        """Initialize the recommendation system with MT5 credentials."""
        self.mt5_connector = MT5Connector(
            account=account,
            password=password,
            server=server
        )
        self.timeframes = ['1wk', '1d']  # Updated to use daily timeframe
        self.utc = pytz.UTC
        self.current_date = datetime.now(self.utc)

    def get_assets(self, asset_type=None):
        """Fetch assets from Django models, optionally filtered by asset type."""
        try:
            asset_map = {
                'stock': [(stock, 'stock') for stock in Asset.objects.filter(asset_type='Stock')],
                'currency': [(currency, 'currency') for currency in Asset.objects.filter(asset_type='Currency')],
                'commodity': [(commodity, 'commodity') for commodity in Asset.objects.filter(asset_type='Commoditie')],
                'index': [(index, 'index') for index in Asset.objects.filter(asset_type='Index')]
            }
            
            if asset_type in asset_map:
                return asset_map[asset_type]
            
            # Return all assets if no type specified
            return (
                asset_map['stock'] +
                asset_map['currency'] +
                asset_map['commodity'] +
                asset_map['index']
            )
        except Exception as e:
            logger.error(f"Failed to fetch assets: {str(e)}")
            return []

    def fetch_signals(self, symbol, asset_type):
        """Fetch signals for a given symbol and asset type across timeframes."""
        try:
            signals_df = self.mt5_connector.get_last_signal_by_timeframes(symbol, self.timeframes, asset_type)
            logger.info(f"Fetched {len(signals_df)} signals for {symbol} ({asset_type})")
            return signals_df
        except Exception as e:
            logger.error(f"Failed to fetch signals for {symbol}: {str(e)}")
            return pd.DataFrame()

    def filter_recent_signals(self, signals_df):
        """Filter signals within the last 2 days."""
        if signals_df.empty:
            logger.info("No signals to filter")
            return signals_df

        try:
            two_days_ago = self.current_date - timedelta(days=7)
            signals_df['time'] = pd.to_datetime(signals_df['time'], utc=True)
            recent_signals = signals_df[signals_df['time'] >= two_days_ago]
            logger.info(f"Filtered {len(recent_signals)} recent signals within the last 2 days")
            return recent_signals
        except Exception as e:
            logger.error(f"Error filtering signals: {str(e)}")
            return pd.DataFrame()

    def validate_signal(self, signal_1d, signals_df):
        """Validate 1d signal against 1wk signal."""
        try:
            # Get 1wk signals
            signals_1wk = signals_df[signals_df['timeframe'] == '1wk']
            if signals_1wk.empty:
                logger.warning(f"No 1wk signal found for validation")
                return False
                
            # Get most recent 1wk signal
            latest_1wk_signal = signals_1wk.sort_values(by='time', ascending=False).iloc[0]
            
            # Compare 1d signal with 1wk signal
            is_valid = signal_1d['signal'] == latest_1wk_signal['signal']
            logger.debug(f"Validating 1d signal {signal_1d['signal']} against 1wk signal {latest_1wk_signal['signal']}: {'Valid' if is_valid else 'Invalid'}")
            return is_valid
        except Exception as e:
            logger.error(f"Error validating signal: {str(e)}")
            return False

    def generate_recommendations(self, asset_type=None):
        """Generate recommendations based on recent signals, validated against 1wk timeframe."""
        if not self.mt5_connector.initialize_mt5() or not self.mt5_connector.login():
            logger.error("Failed to connect to MT5")
            return pd.DataFrame({"error": ["Failed to connect to MT5"]})

        assets = self.get_assets(asset_type)
        recommendations = []

        for asset, asset_type in assets:
            symbol = asset.symbol
            logger.info(f"Processing signals for {symbol} ({asset_type})")
            
            signals_df = self.fetch_signals(symbol, asset_type)
            if signals_df.empty:
                continue
                
            recent_signals = self.filter_recent_signals(signals_df)
            if recent_signals.empty:
                continue

            # Process only 1d signals and validate against 1wk
            signals_1d = recent_signals[recent_signals['timeframe'] == '1d']
            if signals_1d.empty:
                logger.info(f"No 1d signals for {symbol}")
                continue

            for _, signal_1d in signals_1d.iterrows():
                if self.validate_signal(signal_1d, signals_df):
                    recommendations.append({
                        'symbol': symbol,
                        'asset_type': asset_type,
                        'name': asset.name,
                        'timeframe': signal_1d['timeframe'],
                        'signal': signal_1d['signal'],
                        'signal_time': signal_1d['time'],
                        'price': signal_1d['price'],
                        'recommendation': 'Buy' if signal_1d['signal'] == 'buy' else 'Sell' if signal_1d['signal'] == 'sell' else 'None',
                        'img_url': asset.img.url if hasattr(asset, 'img') and asset.img else None
                    })

        recommendations_df = pd.DataFrame(recommendations)
        if recommendations_df.empty:
            logger.info(f"No valid recommendations for {asset_type or 'all assets'}")
            return pd.DataFrame({"message": [f"No valid signals within the last 2 days for {asset_type or 'all assets'}"]})

        recommendations_df.sort_values(by='signal_time', ascending=False, inplace=True)
        logger.info(f"Generated {len(recommendations_df)} recommendations for {asset_type or 'all assets'}")
        return recommendations_df

    def shutdown(self):
        """Shutdown MT5 connection."""
        try:
            self.mt5_connector.shutdown()
            logger.info("MT5 connection closed successfully")
        except Exception as e:
            logger.error(f"Failed to shutdown MT5: {str(e)}")