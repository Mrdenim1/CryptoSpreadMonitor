import requests
import json
import os
from datetime import datetime, timedelta
from typing import Dict, Optional, Any

class TelegramNotifier:
    """Enhanced Telegram notification service for P2P arbitrage alerts with smart duplicate detection"""

    def __init__(self, bot_token: Optional[str] = None, chat_id: Optional[str] = None):
        self.bot_token = bot_token or os.getenv('TELEGRAM_BOT_TOKEN', '')
        self.chat_id = chat_id or os.getenv('TELEGRAM_CHAT_ID', '')
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"
        self.configured = bool(self.bot_token and self.chat_id)
        self.last_alert_times = {}  # Track last alert times for cooldown
        self.sent_offers = {}  # Track sent offers to prevent duplicates

    def configure(self, bot_token: str, chat_id: str) -> Dict[str, Any]:
        """Configure Telegram credentials"""
        try:
            self.bot_token = bot_token
            self.chat_id = chat_id
            self.base_url = f"https://api.telegram.org/bot{self.bot_token}"

            # Test the configuration
            test_result = self.test_connection()
            if test_result['success']:
                self.configured = True
                return {'success': True, 'message': 'Telegram configured successfully'}
            else:
                self.configured = False
                return {'success': False, 'error': test_result['error']}

        except Exception as e:
            self.configured = False
            return {'success': False, 'error': f'Configuration error: {str(e)}'}

    def test_connection(self) -> Dict[str, Any]:
        """Test Telegram bot connection"""
        try:
            if not self.bot_token or not self.chat_id:
                return {'success': False, 'error': 'Bot token or chat ID not configured'}

            # Test by getting bot info
            response = requests.get(f"{self.base_url}/getMe", timeout=10)

            if response.status_code == 200:
                bot_data = response.json()
                if bot_data.get('ok'):
                    # Send test message
                    test_message = "🧪 P2P Arbitrage Bot - Enhanced Test Connection Successful! ✅\n\nBot is ready to send smart alerts!"
                    message_result = self.send_message(test_message)
                    return message_result
                else:
                    return {'success': False, 'error': 'Invalid bot token'}
            else:
                return {'success': False, 'error': f'HTTP {response.status_code}: {response.text}'}

        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f'Network error: {str(e)}'}
        except Exception as e:
            return {'success': False, 'error': f'Connection test failed: {str(e)}'}

    def send_message(self, message: str, parse_mode: str = 'HTML') -> Dict[str, Any]:
        """Send a message to Telegram"""
        try:
            if not self.configured:
                return {'success': False, 'error': 'Telegram not configured'}

            url = f"{self.base_url}/sendMessage"
            payload = {
                'chat_id': self.chat_id,
                'text': message,
                'parse_mode': parse_mode,
                'disable_web_page_preview': True
            }

            response = requests.post(url, json=payload, timeout=10)

            if response.status_code == 200:
                result = response.json()
                if result.get('ok'):
                    return {'success': True, 'message_id': result.get('result', {}).get('message_id')}
                else:
                    return {'success': False, 'error': result.get('description', 'Unknown error')}
            else:
                return {'success': False, 'error': f'HTTP {response.status_code}: {response.text}'}

        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f'Network error: {str(e)}'}
        except Exception as e:
            return {'success': False, 'error': f'Failed to send message: {str(e)}'}

    def create_offer_signature(self, alert_data: Dict) -> str:
        """Create a unique signature for an offer combination to detect duplicates"""
        buy_trader = alert_data.get('buy_trader', '')
        sell_trader = alert_data.get('sell_trader', '')
        buy_price = alert_data.get('buy_price', 0)
        sell_price = alert_data.get('sell_price', 0)
        market = alert_data.get('market', '')
        asset = alert_data.get('asset', '')
        fiat = alert_data.get('fiat', '')
        
        # Create signature based on trader combination and prices
        signature = f"{market}_{asset}_{fiat}_{buy_trader}_{sell_trader}_{buy_price:.4f}_{sell_price:.4f}"
        return signature

    def is_duplicate_offer(self, signature: str, threshold_minutes: int = 30) -> bool:
        """Check if this offer combination was already sent recently"""
        if signature not in self.sent_offers:
            return False
        
        last_sent = self.sent_offers[signature]
        time_diff = datetime.now() - last_sent
        
        return time_diff < timedelta(minutes=threshold_minutes)

    def record_sent_offer(self, signature: str):
        """Record that this offer combination was sent"""
        self.sent_offers[signature] = datetime.now()
        
        # Clean old records (older than 2 hours)
        cutoff_time = datetime.now() - timedelta(hours=2)
        self.sent_offers = {
            sig: time for sig, time in self.sent_offers.items() 
            if time > cutoff_time
        }

    def send_smart_alert(self, alert_data: Dict) -> Dict[str, Any]:
        """Send alert with smart duplicate detection"""
        try:
            if not self.configured:
                return {'success': False, 'error': 'Telegram not configured'}

            # Create offer signature for duplicate detection
            offer_signature = self.create_offer_signature(alert_data)
            
            # Check if this is a duplicate offer
            if self.is_duplicate_offer(offer_signature):
                return {'success': False, 'error': 'Duplicate offer - alert skipped'}

            spread_percentage = alert_data.get('spread_percentage', 0)
            asset = alert_data.get('asset', 'USDT')
            fiat = alert_data.get('fiat', 'PEN')
            market = alert_data.get('market', 'Unknown')
            buy_price = alert_data.get('buy_price', 0)
            sell_price = alert_data.get('sell_price', 0)
            buy_trader = alert_data.get('buy_trader', 'Unknown')[:15] + "..." if len(alert_data.get('buy_trader', '')) > 15 else alert_data.get('buy_trader', 'Unknown')
            sell_trader = alert_data.get('sell_trader', 'Unknown')[:15] + "..." if len(alert_data.get('sell_trader', '')) > 15 else alert_data.get('sell_trader', 'Unknown')

            # Determine alert emoji and urgency based on spread magnitude
            if abs(spread_percentage) >= 3.0:
                alert_emoji = "🔥🚨🔥"
                urgency = "URGENT"
            elif abs(spread_percentage) >= 2.0:
                alert_emoji = "⚡🚨⚡"
                urgency = "HIGH"
            elif abs(spread_percentage) >= 1.0:
                alert_emoji = "📈🔔📈"
                urgency = "MEDIUM"
            else:
                alert_emoji = "📊💡📊"
                urgency = "LOW"

            # Create enhanced alert message with URLs
            buy_url = alert_data.get('buy_url', '')
            sell_url = alert_data.get('sell_url', '')
            
            message = f"""{alert_emoji} <b>{urgency} PRIORITY P2P ALERT!</b> {alert_emoji}

💰 <b>Market:</b> {market}
🪙 <b>Pair:</b> {asset}/{fiat}
📈 <b>Spread:</b> {spread_percentage:.3f}%
🎯 <b>Priority:</b> {urgency}

🔵 <b>BEST BUY OFFER:</b>
💵 Price: {fiat} {buy_price:.4f}
👤 Trader: {buy_trader}
{f'🔗 <a href="{buy_url}">Buy Link</a>' if buy_url else ''}

🔴 <b>BEST SELL OFFER:</b>
💵 Price: {fiat} {sell_price:.4f}
👤 Trader: {sell_trader}
{f'🔗 <a href="{sell_url}">Sell Link</a>' if sell_url else ''}

💎 <b>Opportunity Analysis:</b>
• Immediate Profit: {fiat} {sell_price - buy_price:.4f}
• Spread Margin: {spread_percentage:.3f}%
• Efficiency Rating: {self._get_efficiency_rating(abs(spread_percentage))}

⏰ <b>Detected:</b> {datetime.now().strftime('%H:%M:%S')}

🚀 <i>NEW OPPORTUNITY - Different from previous offers!</i>

💡 <i>Remember to verify payment methods and trader reputation.</i>"""

            # Send the message
            result = self.send_message(message)

            # Record this offer as sent if successful
            if result['success']:
                self.record_sent_offer(offer_signature)

            return result

        except Exception as e:
            return {'success': False, 'error': f'Failed to send smart alert: {str(e)}'}

    def _get_efficiency_rating(self, spread: float) -> str:
        """Get efficiency rating based on spread percentage"""
        if spread >= 3.0:
            return "⭐⭐⭐⭐⭐ Excellent"
        elif spread >= 2.0:
            return "⭐⭐⭐⭐ Very Good"
        elif spread >= 1.0:
            return "⭐⭐⭐ Good"
        elif spread >= 0.5:
            return "⭐⭐ Fair"
        else:
            return "⭐ Low"

    def send_cross_market_alert(self, cross_market_data: Dict) -> Dict[str, Any]:
        """Send cross-market arbitrage alert"""
        try:
            if not self.configured:
                return {'success': False, 'error': 'Telegram not configured'}

            spread_percentage = cross_market_data.get('profit_percentage', 0)
            asset = cross_market_data.get('asset', 'USDT')
            fiat = cross_market_data.get('fiat', 'PEN')
            buy_price = cross_market_data.get('buy_price', 0)
            sell_price = cross_market_data.get('sell_price', 0)
            buy_platform = cross_market_data.get('buy_platform', 'Unknown')
            sell_platform = cross_market_data.get('sell_platform', 'Unknown')

            # Determine alert level
            if abs(spread_percentage) >= 3.0:
                alert_emoji = "🔥🚨🔥"
                urgency = "URGENT"
            elif abs(spread_percentage) >= 2.0:
                alert_emoji = "⚡🚨⚡"
                urgency = "HIGH"
            else:
                alert_emoji = "📈🔔📈"
                urgency = "MEDIUM"

            message = f"""{alert_emoji} <b>{urgency} CROSS-MARKET ALERT!</b> {alert_emoji}

💰 <b>Pair:</b> {asset}/{fiat}
📊 <b>Profit Margin:</b> {spread_percentage:.3f}%
🎯 <b>Urgency Level:</b> {urgency}

🔵 <b>BUY from {buy_platform}:</b>
💵 Price: {fiat} {buy_price:.4f}

🔴 <b>SELL on {sell_platform}:</b>
💵 Price: {fiat} {sell_price:.4f}

💎 <b>Profit Analysis:</b>
• Per Unit Profit: {fiat} {sell_price - buy_price:.4f}
• ROI: {spread_percentage:.3f}%
• Market Gap: {((sell_price - buy_price) / buy_price * 100):.3f}%

⏰ <b>Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

⚡ <i>Cross-market arbitrage requires quick action and sufficient capital on both platforms!</i>

🔍 <i>Always verify liquidity and trading limits before proceeding.</i>"""

            return self.send_message(message)

        except Exception as e:
            return {'success': False, 'error': f'Failed to send cross-market alert: {str(e)}'}

    def send_status_update(self, status_data: Dict) -> Dict[str, Any]:
        """Send system status update"""
        try:
            scanning_status = "🟢 ACTIVE" if status_data.get('scanning_active', False) else "🔴 INACTIVE"
            alerts_status = "🔔 ON" if status_data.get('alerts_active', False) else "🔕 OFF"
            
            message = f"""📊 <b>P2P MONITOR STATUS UPDATE</b> 📊

🔍 <b>Scanning:</b> {scanning_status}
🚨 <b>Alerts:</b> {alerts_status}
⏱️ <b>Last Scan:</b> {status_data.get('last_scan', 'Never')}
📈 <b>Current Pair:</b> {status_data.get('asset', 'USDT')}/{status_data.get('fiat', 'PEN')}

📊 <b>Recent Activity:</b>
• Total Scans Today: {status_data.get('total_scans', 0)}
• Alerts Sent: {status_data.get('alerts_sent', 0)}
• Best Spread: {status_data.get('best_spread', 0):.3f}%

🤖 <i>Automated monitoring system running...</i>"""

            return self.send_message(message)

        except Exception as e:
            return {'success': False, 'error': f'Failed to send status update: {str(e)}'}
