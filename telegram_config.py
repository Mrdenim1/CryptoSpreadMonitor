import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

class TelegramFilterManager:
    """Advanced Telegram notification filter and configuration manager"""
    
    def __init__(self):
        self.config_file = "telegram_filter_config.json"
        self.alert_history_file = "telegram_alert_history.json"
        self.config = self.load_config()
        self.alert_history = self.load_alert_history()
    
    def load_config(self) -> Dict[str, Any]:
        """Load filter configuration from file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            else:
                return self.get_default_config()
        except Exception as e:
            print(f"Error loading Telegram config: {e}")
            return self.get_default_config()
    
    def get_default_config(self) -> Dict[str, Any]:
        """Get default filter configuration"""
        return {
            'global_settings': {
                'alerts_enabled': True,
                'alert_cooldown_minutes': 5,
                'max_alerts_per_hour': 12,
                'min_spread_threshold': 1.0,
                'max_spread_threshold': 10.0
            },
            'cryptocurrency_filters': {
                'USDT': {
                    'enabled': True,
                    'fiat_currencies': ['PEN', 'USD', 'EUR', 'ARS'],
                    'min_spread': 0.8,
                    'max_spread': 8.0,
                    'priority': 'high'
                },
                'BTC': {
                    'enabled': True,
                    'fiat_currencies': ['PEN', 'USD', 'EUR'],
                    'min_spread': 1.0,
                    'max_spread': 10.0,
                    'priority': 'high'
                },
                'ETH': {
                    'enabled': False,
                    'fiat_currencies': ['PEN', 'USD'],
                    'min_spread': 1.2,
                    'max_spread': 8.0,
                    'priority': 'medium'
                }
            },
            'market_filters': {
                'binance_p2p': {
                    'enabled': True,
                    'alert_types': ['spread_alert', 'cross_market'],
                    'min_spread': 1.0
                },
                'okx_p2p': {
                    'enabled': True,
                    'alert_types': ['spread_alert', 'cross_market'],
                    'min_spread': 1.0
                }
            },
            'time_filters': {
                'active_hours': {
                    'start': '08:00',
                    'end': '22:00',
                    'timezone': 'UTC-5'
                },
                'weekend_alerts': True,
                'holiday_alerts': True
            },
            'advanced_filters': {
                'duplicate_prevention': True,
                'smart_prioritization': True,
                'adaptive_thresholds': False,
                'ml_filtering': False
            }
        }
    
    def save_config(self):
        """Save filter configuration to file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2, default=str)
        except Exception as e:
            print(f"Error saving Telegram config: {e}")
    
    def load_alert_history(self) -> List[Dict]:
        """Load alert history from file"""
        try:
            if os.path.exists(self.alert_history_file):
                with open(self.alert_history_file, 'r') as f:
                    data = json.load(f)
                    return data.get('alerts', [])
            return []
        except Exception as e:
            print(f"Error loading alert history: {e}")
            return []
    
    def save_alert_history(self):
        """Save alert history to file"""
        try:
            data = {
                'alerts': self.alert_history[-500:],  # Keep last 500 alerts
                'last_updated': datetime.now().isoformat()
            }
            with open(self.alert_history_file, 'w') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            print(f"Error saving alert history: {e}")
    
    def should_send_alert(self, crypto: str, fiat: str, market: str, 
                         spread_percentage: float, alert_type: str) -> bool:
        """Determine if an alert should be sent based on filters"""
        try:
            # Check global settings
            if not self.config['global_settings'].get('alerts_enabled', True):
                return False
            
            # Check spread thresholds
            global_min = self.config['global_settings'].get('min_spread_threshold', 1.0)
            global_max = self.config['global_settings'].get('max_spread_threshold', 10.0)
            
            if not (global_min <= abs(spread_percentage) <= global_max):
                return False
            
            # Check cryptocurrency filters
            crypto_filter = self.config['cryptocurrency_filters'].get(crypto, {})
            if not crypto_filter.get('enabled', False):
                return False
            
            # Check fiat currency allowlist
            allowed_fiats = crypto_filter.get('fiat_currencies', [])
            if fiat not in allowed_fiats:
                return False
            
            # Check crypto-specific spread range
            crypto_min = crypto_filter.get('min_spread', global_min)
            crypto_max = crypto_filter.get('max_spread', global_max)
            
            if not (crypto_min <= abs(spread_percentage) <= crypto_max):
                return False
            
            # Check market filters
            market_key = market.lower().replace(' ', '_').replace('-', '_')
            market_filter = self.config['market_filters'].get(market_key, {})
            
            if not market_filter.get('enabled', True):
                return False
            
            # Check alert type allowlist
            allowed_types = market_filter.get('alert_types', ['spread_alert'])
            if alert_type not in allowed_types:
                return False
            
            # Check rate limiting
            if not self._check_rate_limits():
                return False
            
            # Check time filters
            if not self._check_time_filters():
                return False
            
            return True
            
        except Exception as e:
            print(f"Error checking alert filters: {e}")
            return True  # Default to allowing alerts on error
    
    def _check_rate_limits(self) -> bool:
        """Check if rate limits allow sending alert"""
        try:
            max_per_hour = self.config['global_settings'].get('max_alerts_per_hour', 12)
            cooldown_minutes = self.config['global_settings'].get('alert_cooldown_minutes', 5)
            
            now = datetime.now()
            
            # Check hourly limit
            hour_ago = now - timedelta(hours=1)
            recent_alerts = [
                alert for alert in self.alert_history
                if datetime.fromisoformat(alert.get('timestamp', '')) > hour_ago
            ]
            
            if len(recent_alerts) >= max_per_hour:
                return False
            
            # Check cooldown
            if self.alert_history:
                last_alert_time = datetime.fromisoformat(self.alert_history[-1].get('timestamp', ''))
                if (now - last_alert_time).total_seconds() < cooldown_minutes * 60:
                    return False
            
            return True
            
        except Exception as e:
            print(f"Error checking rate limits: {e}")
            return True
    
    def _check_time_filters(self) -> bool:
        """Check if current time allows alerts"""
        try:
            time_filters = self.config.get('time_filters', {})
            
            if not time_filters:
                return True
            
            now = datetime.now()
            
            # Check active hours
            active_hours = time_filters.get('active_hours', {})
            if active_hours:
                start_time = active_hours.get('start', '00:00')
                end_time = active_hours.get('end', '23:59')
                
                current_time = now.strftime('%H:%M')
                
                if not (start_time <= current_time <= end_time):
                    return False
            
            # Check weekend alerts
            if not time_filters.get('weekend_alerts', True):
                if now.weekday() >= 5:  # Saturday = 5, Sunday = 6
                    return False
            
            return True
            
        except Exception as e:
            print(f"Error checking time filters: {e}")
            return True
    
    def add_alert_to_history(self, alert_data: Dict):
        """Add an alert to the history"""
        try:
            alert_record = {
                'timestamp': datetime.now().isoformat(),
                'crypto': alert_data.get('crypto', ''),
                'fiat': alert_data.get('fiat', ''),
                'market': alert_data.get('market', ''),
                'spread_percentage': alert_data.get('spread_percentage', 0),
                'alert_type': alert_data.get('alert_type', 'unknown'),
                'sent': True
            }
            
            self.alert_history.append(alert_record)
            self.save_alert_history()
            
        except Exception as e:
            print(f"Error adding alert to history: {e}")
    
    def update_cryptocurrency_filter(self, crypto: str, settings: Dict) -> bool:
        """Update filter settings for a specific cryptocurrency"""
        try:
            if crypto not in self.config['cryptocurrency_filters']:
                self.config['cryptocurrency_filters'][crypto] = {}
            
            self.config['cryptocurrency_filters'][crypto].update(settings)
            self.save_config()
            return True
            
        except Exception as e:
            print(f"Error updating crypto filter: {e}")
            return False
    
    def update_global_settings(self, settings: Dict) -> bool:
        """Update global filter settings"""
        try:
            self.config['global_settings'].update(settings)
            self.save_config()
            return True
            
        except Exception as e:
            print(f"Error updating global settings: {e}")
            return False
    
    def get_filter_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """Get statistics about filter performance"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            recent_alerts = [
                alert for alert in self.alert_history
                if datetime.fromisoformat(alert.get('timestamp', '')) > cutoff_time
            ]
            
            if not recent_alerts:
                return {'message': 'No recent alerts to analyze'}
            
            # Group by crypto
            crypto_stats = {}
            market_stats = {}
            type_stats = {}
            
            for alert in recent_alerts:
                crypto = alert.get('crypto', 'Unknown')
                market = alert.get('market', 'Unknown')
                alert_type = alert.get('alert_type', 'Unknown')
                
                crypto_stats[crypto] = crypto_stats.get(crypto, 0) + 1
                market_stats[market] = market_stats.get(market, 0) + 1
                type_stats[alert_type] = type_stats.get(alert_type, 0) + 1
            
            spread_values = [alert.get('spread_percentage', 0) for alert in recent_alerts]
            
            return {
                'timeframe_hours': hours,
                'total_alerts_sent': len(recent_alerts),
                'alerts_per_hour': len(recent_alerts) / hours,
                'crypto_distribution': crypto_stats,
                'market_distribution': market_stats,
                'type_distribution': type_stats,
                'average_spread': sum(spread_values) / len(spread_values) if spread_values else 0,
                'max_spread': max(spread_values) if spread_values else 0,
                'filter_efficiency': self._calculate_filter_efficiency(recent_alerts)
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def _calculate_filter_efficiency(self, alerts: List[Dict]) -> Dict[str, Any]:
        """Calculate filter efficiency metrics"""
        try:
            if not alerts:
                return {'efficiency_score': 0, 'message': 'No data'}
            
            # Calculate quality metrics
            high_quality = len([a for a in alerts if a.get('spread_percentage', 0) >= 2.0])
            medium_quality = len([a for a in alerts if 1.0 <= a.get('spread_percentage', 0) < 2.0])
            low_quality = len([a for a in alerts if a.get('spread_percentage', 0) < 1.0])
            
            total_alerts = len(alerts)
            
            # Calculate efficiency score (0-100)
            efficiency_score = ((high_quality * 3 + medium_quality * 2 + low_quality * 1) / (total_alerts * 3)) * 100
            
            return {
                'efficiency_score': round(efficiency_score, 2),
                'high_quality_alerts': high_quality,
                'medium_quality_alerts': medium_quality,
                'low_quality_alerts': low_quality,
                'quality_ratio': round((high_quality + medium_quality) / total_alerts * 100, 2) if total_alerts > 0 else 0
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def reset_filters(self) -> bool:
        """Reset all filters to default configuration"""
        try:
            self.config = self.get_default_config()
            self.save_config()
            return True
        except Exception as e:
            print(f"Error resetting filters: {e}")
            return False
    
    def export_configuration(self) -> Dict[str, Any]:
        """Export current configuration for backup or sharing"""
        return {
            'config': self.config.copy(),
            'export_timestamp': datetime.now().isoformat(),
            'version': '2.0'
        }
    
    def import_configuration(self, config_data: Dict) -> bool:
        """Import configuration from backup or external source"""
        try:
            if 'config' in config_data:
                self.config = config_data['config']
                self.save_config()
                return True
            return False
        except Exception as e:
            print(f"Error importing configuration: {e}")
            return False