import os
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import requests
from telegram_notifications import TelegramNotifier

class TelegramBot:
    """Telegram bot for P2P monitoring with command handling"""
    
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"
        self.notifier = TelegramNotifier(bot_token, chat_id)
        self.last_update_id = 0
        
        self.commands = {
            '/start': self.cmd_start,
            '/help': self.cmd_help,
            '/status': self.cmd_status,
            '/scan': self.cmd_scan,
            '/best': self.cmd_best,
            '/settings': self.cmd_settings,
            '/alerts_on': self.cmd_alerts_on,
            '/alerts_off': self.cmd_alerts_off,
            '/stats': self.cmd_stats,
            '/pair': self.cmd_pair
        }
        
    def cmd_start(self, message: Dict) -> str:
        """Start command handler"""
        return """🚀 <b>Welcome to P2P Arbitrage Monitor Bot!</b>

🤖 I'm your intelligent assistant for monitoring P2P arbitrage opportunities across Binance and OKX.

<b>🔥 Key Features:</b>
• Real-time spread monitoring
• Smart duplicate detection
• Cross-market arbitrage alerts
• Performance tracking

<b>📋 Quick Commands:</b>
/help - Show all commands
/status - Current system status
/scan - Trigger immediate scan
/best - Show best spreads

🎯 <i>Ready to help you find profitable opportunities!</i>"""

    def cmd_help(self, message: Dict) -> str:
        """Help command handler"""
        return """📚 <b>Available Commands:</b>

🔍 <b>Monitoring Commands:</b>
/status - Get current system status
/scan - Trigger immediate market scan
/best - Show current best spreads
/stats - Performance statistics

⚙️ <b>Settings Commands:</b>
/settings - View current settings
/alerts_on - Enable Telegram alerts
/alerts_off - Disable Telegram alerts
/pair [ASSET] [FIAT] - Change trading pair

📊 <b>Information Commands:</b>
/help - Show this help message
/start - Bot introduction

💡 <b>Usage Examples:</b>
• <code>/pair USDT PEN</code> - Monitor USDT/PEN
• <code>/scan</code> - Scan all markets now

🔔 <i>Alerts will be sent automatically when new opportunities are detected!</i>"""

    def cmd_status(self, message: Dict) -> str:
        """Status command handler - returns intent for main thread to process"""
        return {
            'command': 'get_status',
            'response_template': """📊 <b>P2P MONITOR STATUS</b>

🔍 <b>Scanning:</b> {scanning_status} (every {scan_interval}s)
🚨 <b>Alerts:</b> {alerts_status}
📈 <b>Current Pair:</b> {current_pair}
⏱️ <b>Last Scan:</b> {last_scan_text}

🎯 <b>System Health:</b> ✅ All systems operational

💡 Use /scan to trigger immediate scan or /best to see current opportunities."""
        }

    def cmd_scan(self, message: Dict) -> str:
        """Scan command handler that returns scan request (processed by main thread)"""
        # This now returns a command intent instead of directly modifying session_state
        return {
            'command': 'trigger_scan',
            'response': """🔍 <b>Market Scan Initiated!</b>

⚡ Scanning Binance P2P...
⚡ Scanning OKX P2P...
⚡ Analyzing cross-market opportunities...

✅ <b>Scan triggered successfully!</b>

📊 Check dashboard for updated results or use /best to see opportunities.

🔔 Any significant spreads will trigger automatic alerts."""
        }

    def cmd_best(self, message: Dict) -> str:
        """Best spreads command handler - returns intent for main thread to process"""
        return {
            'command': 'get_best_spreads',
            'response_template': """🏆 <b>CURRENT BEST SPREADS</b>

{spreads_data}

⏰ <i>Last updated: {timestamp}</i>
🔍 Use /scan to refresh data"""
        }

    def cmd_settings(self, message: Dict) -> str:
        """Settings command handler - returns intent for main thread to process"""
        return {
            'command': 'get_settings',
            'response_template': """⚙️ <b>CURRENT SETTINGS</b>

🎯 <b>Monitoring:</b>
• Pair: {current_pair}
• Scan Interval: {scan_interval} seconds
• Auto-scanning: {scanning_status}

🚨 <b>Alerts:</b>
• Telegram Alerts: {telegram_status}
• Min Spread: {min_threshold}%
• Max Spread: {max_threshold}%
• Alert Cooldown: 5 minutes

🔔 <b>Smart Features:</b>
• Duplicate Detection: ✅ Active
• Cross-market Analysis: ✅ Active

💡 Use dashboard to modify these settings."""
        }

    def cmd_alerts_on(self, message: Dict) -> str:
        """Enable alerts command handler - returns intent for main thread"""
        return {
            'command': 'enable_alerts',
            'response': """🔔 <b>TELEGRAM ALERTS ENABLED!</b>

✅ You will now receive alerts for:
• New spread opportunities above 1.0%
• Cross-market arbitrage chances
• System status updates

🎯 Smart features active:
• Duplicate detection prevents spam
• Only new opportunities trigger alerts

🔕 Use /alerts_off to disable notifications"""
        }

    def cmd_alerts_off(self, message: Dict) -> str:
        """Disable alerts command handler - returns intent for main thread"""
        return {
            'command': 'disable_alerts',
            'response': """🔕 <b>TELEGRAM ALERTS DISABLED!</b>

⏸️ Alert notifications are now OFF
🔍 Monitoring continues in background
📊 Dashboard remains active

🔔 Use /alerts_on to re-enable notifications
📱 You can still use commands to check status"""
        }

    def cmd_stats(self, message: Dict) -> str:
        """Statistics command handler - returns intent for main thread to process"""
        return {
            'command': 'get_statistics',
            'response_template': """📊 <b>PERFORMANCE STATISTICS</b>

📈 <b>Session Data:</b>
• Total Scans: {total_scans}
• Average Spread: {avg_spread}%
• Maximum Spread: {max_spread}%
• Alerts Sent: {alert_count}

🎯 <b>Quality Breakdown:</b>
• 🔥 Excellent (>2%): Available on dashboard
• ⭐ Good (1-2%): Available on dashboard  
• ✅ Fair (0.5-1%): Available on dashboard

⚡ <b>System Performance:</b>
• Scanning: {scanning_status}
• Last Scan: {last_scan_text}
• Alert System: {alert_system_status}

🚀 <i>Keep monitoring for more opportunities!</i>"""
        }

    def cmd_pair(self, message: Dict) -> str:
        """Change pair command handler - returns intent for main thread"""
        # Parse message for new pair
        text = message.get('text', '').strip()
        parts = text.split()
        
        if len(parts) != 3:
            return """❌ <b>Invalid pair format!</b>

📝 <b>Correct usage:</b>
<code>/pair ASSET FIAT</code>

📋 <b>Examples:</b>
• <code>/pair USDT PEN</code>
• <code>/pair BTC USD</code>
• <code>/pair ETH EUR</code>

💡 Use supported assets and fiat currencies only."""
        
        asset = parts[1].upper()
        fiat = parts[2].upper()
        
        return {
            'command': 'change_pair',
            'asset': asset,
            'fiat': fiat,
            'response': f"""✅ <b>Trading pair updated!</b>

🎯 <b>New monitoring pair:</b> {asset}/{fiat}

🔍 Starting fresh scans for new pair...
🔔 Alerts will now focus on {asset}/{fiat} opportunities

📊 Use /scan to get immediate data for the new pair."""
        }

    def process_message(self, message: Dict) -> Optional[str]:
        """Process incoming message and return response"""
        try:
            text = message.get('text', '').strip()
            command = text.split()[0] if text else ''
            
            if command in self.commands:
                return self.commands[command](message)
            else:
                return """❓ <b>Unknown command!</b>

📚 Use /help to see all available commands
🚀 Use /start for bot introduction

💡 <i>I'm here to help with P2P arbitrage monitoring!</i>"""
                
        except Exception as e:
            return f"❌ Error processing command: {str(e)}"

    def get_updates(self) -> Dict[str, Any]:
        """Get updates from Telegram"""
        try:
            url = f"{self.base_url}/getUpdates"
            params = {
                'offset': self.last_update_id + 1,
                'timeout': 10
            }
            
            response = requests.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                return response.json()
            else:
                return {'ok': False, 'error': f'HTTP {response.status_code}'}
                
        except Exception as e:
            return {'ok': False, 'error': str(e)}

    def send_response(self, chat_id: str, text: str) -> bool:
        """Send response message"""
        try:
            result = self.notifier.send_message(text)
            return result.get('success', False)
        except Exception as e:
            print(f"Error sending response: {e}")
            return False

    def run_bot(self):
        """Main bot loop (would run in separate thread)"""
        print("🤖 Telegram bot started...")
        
        while True:
            try:
                updates = self.get_updates()
                
                if updates.get('ok') and updates.get('result'):
                    for update in updates['result']:
                        self.last_update_id = update['update_id']
                        
                        if 'message' in update:
                            message = update['message']
                            chat_id = str(message['chat']['id'])
                            
                            # Only respond to configured chat
                            if chat_id == self.chat_id:
                                response = self.process_message(message)
                                if response:
                                    self.send_response(chat_id, response)
                
            except Exception as e:
                print(f"Bot error: {e}")
                
            # Sleep to avoid hitting rate limits
            import time
            time.sleep(1)
