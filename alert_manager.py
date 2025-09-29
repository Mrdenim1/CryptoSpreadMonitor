from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import json
import os
from telegram_notifications import TelegramNotifier

class AlertManager:
    """Enhanced alert management with smart controls and tracking"""
    
    def __init__(self, telegram_notifier: Optional[TelegramNotifier] = None):
        self.telegram_notifier = telegram_notifier
        self.alert_history_file = "alert_history.json"
        self.settings_file = "alert_settings.json"
        self.load_settings()
        self.load_alert_history()
        
    def load_settings(self):
        """Load alert settings from file"""
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r') as f:
                    self.settings = json.load(f)
            else:
                self.settings = {
                    'telegram_enabled': False,
                    'min_spread_threshold': 1.0,
                    'max_spread_threshold': 10.0,
                    'cooldown_minutes': 5,
                    'duplicate_prevention': True,
                    'cross_market_alerts': True
                }
                self.save_settings()
        except Exception as e:
            print(f"Error loading alert settings: {e}")
            self.settings = {}
    
    def save_settings(self):
        """Save alert settings to file"""
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings, f, indent=2)
        except Exception as e:
            print(f"Error saving alert settings: {e}")
    
    def load_alert_history(self):
        """Load alert history from file"""
        try:
            if os.path.exists(self.alert_history_file):
                with open(self.alert_history_file, 'r') as f:
                    data = json.load(f)
                    self.alert_history = data.get('alerts', [])
                    self.sent_signatures = data.get('sent_signatures', {})
            else:
                self.alert_history = []
                self.sent_signatures = {}
        except Exception as e:
            print(f"Error loading alert history: {e}")
            self.alert_history = []
            self.sent_signatures = {}
    
    def save_alert_history(self):
        """Save alert history to file"""
        try:
            data = {
                'alerts': self.alert_history[-100:],  # Keep last 100 alerts
                'sent_signatures': self.sent_signatures,
                'last_updated': datetime.now().isoformat()
            }
            with open(self.alert_history_file, 'w') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            print(f"Error saving alert history: {e}")
    
    def start_telegram_alerts(self) -> Dict[str, Any]:
        """Start sending Telegram alerts"""
        try:
            if not self.telegram_notifier or not self.telegram_notifier.configured:
                return {'success': False, 'error': 'Telegram not configured'}
            
            self.settings['telegram_enabled'] = True
            self.save_settings()
            
            # Send activation message
            activation_message = """🟢 <b>TELEGRAM ALERTS ACTIVATED!</b>

✅ Smart monitoring is now active:
• Duplicate detection enabled
• Alert cooldown: 5 minutes
• Minimum spread threshold: 1.0%

🚀 You'll receive alerts for:
• New P2P spread opportunities
• Cross-market arbitrage chances
• System status updates

🔔 <i>Ready to catch profitable opportunities!</i>"""
            
            result = self.telegram_notifier.send_message(activation_message)
            
            if result['success']:
                return {'success': True, 'message': 'Telegram alerts started successfully'}
            else:
                return {'success': False, 'error': f'Failed to send activation message: {result["error"]}'}
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def stop_telegram_alerts(self) -> Dict[str, Any]:
        """Stop sending Telegram alerts"""
        try:
            self.settings['telegram_enabled'] = False
            self.save_settings()
            
            if self.telegram_notifier and self.telegram_notifier.configured:
                deactivation_message = """🔴 <b>TELEGRAM ALERTS DEACTIVATED!</b>

⏸️ Alert notifications are now OFF
🔍 Background monitoring continues
📊 Dashboard remains fully functional

🔔 Use alert controls to reactivate when needed
📱 Bot commands remain available

💡 <i>Monitoring never stops, just notifications!</i>"""
                
                self.telegram_notifier.send_message(deactivation_message)
            
            return {'success': True, 'message': 'Telegram alerts stopped successfully'}
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def send_telegram_alert(self, alert_data: Dict) -> Dict[str, Any]:
        """Send Telegram alert with smart duplicate detection"""
        try:
            if not self.settings.get('telegram_enabled', False):
                return {'success': False, 'error': 'Telegram alerts disabled'}
            
            if not self.telegram_notifier or not self.telegram_notifier.configured:
                return {'success': False, 'error': 'Telegram not configured'}
            
            # Check spread threshold
            spread_percentage = abs(alert_data.get('spread_percentage', 0))
            min_threshold = self.settings.get('min_spread_threshold', 1.0)
            max_threshold = self.settings.get('max_spread_threshold', 10.0)
            
            if not (min_threshold <= spread_percentage <= max_threshold):
                return {'success': False, 'error': f'Spread {spread_percentage:.2f}% outside threshold range'}
            
            # Use the smart alert function from TelegramNotifier
            result = self.telegram_notifier.send_smart_alert(alert_data)
            
            # Record alert if successful
            if result['success']:
                alert_record = {
                    'timestamp': datetime.now().isoformat(),
                    'spread_percentage': spread_percentage,
                    'market': alert_data.get('market', 'Unknown'),
                    'asset': alert_data.get('asset', ''),
                    'fiat': alert_data.get('fiat', ''),
                    'type': alert_data.get('type', 'spread_alert'),
                    'sent': True
                }
                
                self.alert_history.append(alert_record)
                self.save_alert_history()
            
            return result
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def send_cross_market_alert(self, cross_market_data: Dict) -> Dict[str, Any]:
        """Send cross-market arbitrage alert"""
        try:
            if not self.settings.get('telegram_enabled', False):
                return {'success': False, 'error': 'Telegram alerts disabled'}
            
            if not self.settings.get('cross_market_alerts', True):
                return {'success': False, 'error': 'Cross-market alerts disabled'}
            
            if not self.telegram_notifier or not self.telegram_notifier.configured:
                return {'success': False, 'error': 'Telegram not configured'}
            
            result = self.telegram_notifier.send_cross_market_alert(cross_market_data)
            
            # Record alert if successful
            if result['success']:
                alert_record = {
                    'timestamp': datetime.now().isoformat(),
                    'profit_percentage': cross_market_data.get('profit_percentage', 0),
                    'type': 'cross_market_alert',
                    'buy_platform': cross_market_data.get('buy_platform', ''),
                    'sell_platform': cross_market_data.get('sell_platform', ''),
                    'sent': True
                }
                
                self.alert_history.append(alert_record)
                self.save_alert_history()
            
            return result
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_alert_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """Get alert statistics for specified time period"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            recent_alerts = [
                alert for alert in self.alert_history
                if datetime.fromisoformat(alert.get('timestamp', '')) > cutoff_time
            ]
            
            total_alerts = len(recent_alerts)
            successful_alerts = len([a for a in recent_alerts if a.get('sent', False)])
            
            # Group by type
            alert_types = {}
            for alert in recent_alerts:
                alert_type = alert.get('type', 'unknown')
                alert_types[alert_type] = alert_types.get(alert_type, 0) + 1
            
            # Calculate average spread
            spread_alerts = [a for a in recent_alerts if 'spread_percentage' in a]
            avg_spread = 0
            if spread_alerts:
                avg_spread = sum(a['spread_percentage'] for a in spread_alerts) / len(spread_alerts)
            
            return {
                'timeframe_hours': hours,
                'total_alerts': total_alerts,
                'successful_alerts': successful_alerts,
                'success_rate': (successful_alerts / total_alerts * 100) if total_alerts > 0 else 0,
                'alert_types': alert_types,
                'average_spread': avg_spread,
                'alerts_per_hour': total_alerts / hours if hours > 0 else 0
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def update_settings(self, new_settings: Dict) -> Dict[str, Any]:
        """Update alert settings"""
        try:
            # Validate settings
            if 'min_spread_threshold' in new_settings:
                if not (0.1 <= new_settings['min_spread_threshold'] <= 10.0):
                    return {'success': False, 'error': 'Invalid min_spread_threshold range'}
            
            if 'max_spread_threshold' in new_settings:
                if not (1.0 <= new_settings['max_spread_threshold'] <= 50.0):
                    return {'success': False, 'error': 'Invalid max_spread_threshold range'}
            
            if 'cooldown_minutes' in new_settings:
                if not (1 <= new_settings['cooldown_minutes'] <= 60):
                    return {'success': False, 'error': 'Invalid cooldown_minutes range'}
            
            # Update settings
            self.settings.update(new_settings)
            self.save_settings()
            
            return {'success': True, 'message': 'Settings updated successfully'}
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_settings(self) -> Dict[str, Any]:
        """Get current alert settings"""
        return self.settings.copy()
    
    def cleanup_old_alerts(self, days: int = 7) -> Dict[str, Any]:
        """Clean up old alerts from history"""
        try:
            cutoff_time = datetime.now() - timedelta(days=days)
            original_count = len(self.alert_history)
            
            self.alert_history = [
                alert for alert in self.alert_history
                if datetime.fromisoformat(alert.get('timestamp', '')) > cutoff_time
            ]
            
            cleaned_count = original_count - len(self.alert_history)
            self.save_alert_history()
            
            return {
                'success': True,
                'cleaned_alerts': cleaned_count,
                'remaining_alerts': len(self.alert_history)
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
