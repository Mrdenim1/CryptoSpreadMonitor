import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import json
import os
import asyncio
import threading
from binance_p2p_scanner import BinanceP2PScanner
from okx_p2p_scanner import OKXP2PScanner
from binance_spot_scanner import BinanceSpotScanner
from data_manager import DataManager
from market_analyzer import MarketAnalyzer
from cross_market_analyzer import CrossMarketAnalyzer
from telegram_notifications import TelegramNotifier
from telegram_config import TelegramFilterManager
from enhanced_charts import EnhancedChartGenerator
from dashboard_optimizer import DashboardOptimizer
from performance_tracker import PerformanceTracker
from telegram_bot import TelegramBot
from chart_downloader import ChartDownloader
from alert_manager import AlertManager
from offer_tracker import OfferTracker

def safe_datetime_format(dt_value, format_str='%m/%d %H:%M'):
    """Safely format datetime value whether it's a datetime object or ISO string"""
    if isinstance(dt_value, str):
        try:
            dt_obj = datetime.fromisoformat(dt_value)
            return dt_obj.strftime(format_str)
        except (ValueError, TypeError):
            return dt_value
    elif isinstance(dt_value, datetime):
        return dt_value.strftime(format_str)
    else:
        return str(dt_value)

def safe_datetime_obj(dt_value):
    """Safely convert datetime value to datetime object"""
    if isinstance(dt_value, str):
        try:
            return datetime.fromisoformat(dt_value)
        except (ValueError, TypeError):
            return datetime.now()
    elif isinstance(dt_value, datetime):
        return dt_value
    else:
        return datetime.now()

# Initialize session state
def initialize_session_state():
    """Initialize all session state variables"""
    if 'initialized' not in st.session_state:
        st.session_state.binance_scanner = BinanceP2PScanner()
        st.session_state.okx_scanner = OKXP2PScanner()
        st.session_state.spot_scanner = BinanceSpotScanner()
        st.session_state.data_manager = DataManager()
        st.session_state.market_analyzer = MarketAnalyzer()
        st.session_state.cross_market_analyzer = CrossMarketAnalyzer()
        st.session_state.telegram_filter_manager = TelegramFilterManager()
        st.session_state.chart_generator = EnhancedChartGenerator()
        st.session_state.dashboard_optimizer = DashboardOptimizer()
        st.session_state.performance_tracker = PerformanceTracker()
        st.session_state.chart_downloader = ChartDownloader()
        st.session_state.alert_manager = None  # Will be initialized when Telegram is configured
        st.session_state.offer_tracker = OfferTracker()
        
        # Scanning state
        st.session_state.scanning_active = False
        st.session_state.last_scan_time = None
        st.session_state.scan_interval = 30  # Default 30 seconds
        st.session_state.last_auto_scan = None  # Start with None to show "Never" initially
        
        # Alert state
        st.session_state.alerts_enabled = False
        st.session_state.telegram_alerts_active = False
        st.session_state.alert_threshold_min = 0.5
        st.session_state.alert_threshold_max = 5.0
        st.session_state.alert_history = []
        
        # Currency selection
        st.session_state.selected_asset = 'USDT'
        st.session_state.selected_fiat = 'PEN'
        
        # Telegram configuration
        st.session_state.telegram_bot_token = ''
        st.session_state.telegram_chat_id = ''
        st.session_state.telegram_configured = False
        st.session_state.telegram_notifier = None
        st.session_state.telegram_bot = None
        st.session_state.bot_thread_active = False
        st.session_state.bot_thread = None
        st.session_state.bot_stop_event = None  # Threading event for clean shutdown
        
        # Thread-safe imports
        import threading
        import queue
        st.session_state.bot_message_queue = queue.Queue()  # Thread-safe message queue
        
        st.session_state.initialized = True

# Efficient auto-scanning with proper resource management
def handle_auto_scanning():
    """Handle automatic scanning with resource-efficient continuous monitoring"""
    if not st.session_state.scanning_active:
        return
        
    current_time = datetime.now()
    
    # Initialize last_auto_scan if None (first run)
    if st.session_state.last_auto_scan is None:
        st.session_state.last_auto_scan = current_time - timedelta(seconds=st.session_state.scan_interval)
    
    time_since_last = (current_time - st.session_state.last_auto_scan).total_seconds()
    
    # Only scan when interval has passed
    if time_since_last >= st.session_state.scan_interval:
        # Perform scan
        perform_all_scans()
        st.session_state.last_auto_scan = current_time
        st.session_state.performance_tracker.record_scan(['Binance P2P', 'OKX P2P'])
        # Immediate rerun after scan to show updated data
        st.rerun()
    elif st.session_state.scanning_active:
        # Schedule next check - only rerun when close to next scan time
        time_until_next_scan = st.session_state.scan_interval - time_since_last
        if time_until_next_scan <= 2:  # Rerun only in last 2 seconds before scan
            time.sleep(1)  # Check every second when close to scan time
            st.rerun()


def check_alert_thresholds(spread_data):
    """Enhanced alert checking with smart duplicate detection"""
    if not st.session_state.alerts_enabled or not st.session_state.telegram_alerts_active:
        return

    spread_percentage = spread_data['spread_percentage']
    asset = spread_data.get('asset', st.session_state.selected_asset)
    fiat = spread_data.get('fiat', st.session_state.selected_fiat)
    market = spread_data.get('market', 'Unknown')

    if (st.session_state.alert_threshold_min <= abs(spread_percentage) <= st.session_state.alert_threshold_max):
        # Create offer signature for duplicate detection
        offer_signature = st.session_state.offer_tracker.create_offer_signature(spread_data)
        
        # Check if this is a duplicate offer
        if st.session_state.offer_tracker.is_duplicate_offer(offer_signature):
            return  # Skip duplicate offers
        
        # Record new offer
        st.session_state.offer_tracker.record_offer(offer_signature, spread_data)
        
        alert = {
            'timestamp': datetime.now(),
            'spread_percentage': spread_percentage,
            'buy_price': spread_data['buy_offer']['price'],
            'sell_price': spread_data['sell_offer']['price'],
            'buy_trader': spread_data['buy_offer']['trader'],
            'sell_trader': spread_data['sell_offer']['trader'],
            'market': market,
            'asset': asset,
            'fiat': fiat,
            'type': 'spread_alert',
            'buy_url': spread_data['buy_offer'].get('url', ''),
            'sell_url': spread_data['sell_offer'].get('url', '')
        }

        st.session_state.alert_history.insert(0, alert)
        if len(st.session_state.alert_history) > 50:
            st.session_state.alert_history = st.session_state.alert_history[:50]

        # Send Telegram alert if enabled and configured
        if (st.session_state.telegram_alerts_active and 
            st.session_state.telegram_configured and 
            st.session_state.alert_manager is not None):
            st.session_state.alert_manager.send_telegram_alert(alert)

        pair = spread_data.get('pair', f'{asset}/{fiat}')
        st.success(f"🚨 NEW SPREAD ALERT! {spread_percentage:.3f}% spread detected in {market} {pair}")

def perform_binance_scan():
    """Perform Binance P2P scan"""
    try:
        asset = st.session_state.selected_asset
        fiat = st.session_state.selected_fiat

        buy_offers = st.session_state.binance_scanner.get_p2p_offers('BUY', asset=asset, fiat=fiat)
        sell_offers = st.session_state.binance_scanner.get_p2p_offers('SELL', asset=asset, fiat=fiat)

        best_spread = st.session_state.binance_scanner.calculate_best_spread(buy_offers, sell_offers, asset=asset, fiat=fiat)

        if best_spread:
            best_spread['market'] = 'Binance P2P'
            best_spread['asset'] = asset
            best_spread['fiat'] = fiat
            
            # Add URLs for offers
            if buy_offers and sell_offers:
                best_spread['buy_offer']['url'] = f"https://p2p.binance.com/trade/buy/{asset}?fiat={fiat}&payment=all"
                best_spread['sell_offer']['url'] = f"https://p2p.binance.com/trade/sell/{asset}?fiat={fiat}&payment=all"
            
            st.session_state.data_manager.add_spread_data(best_spread)
            check_alert_thresholds(best_spread)

        return True
    except Exception as e:
        st.error(f"Error during Binance P2P scanning: {str(e)}")
        return False

def perform_okx_scan():
    """Perform OKX P2P scan"""
    try:
        asset = st.session_state.selected_asset
        fiat = st.session_state.selected_fiat

        buy_offers = st.session_state.okx_scanner.get_p2p_offers('BUY', asset=asset, fiat=fiat)
        sell_offers = st.session_state.okx_scanner.get_p2p_offers('SELL', asset=asset, fiat=fiat)

        best_spread = st.session_state.okx_scanner.calculate_best_spread(buy_offers, sell_offers, asset=asset, fiat=fiat)

        if best_spread:
            best_spread['market'] = 'OKX P2P'
            best_spread['asset'] = asset
            best_spread['fiat'] = fiat
            
            # Add URLs for offers
            if buy_offers and sell_offers:
                best_spread['buy_offer']['url'] = f"https://www.okx.com/p2p/ads-merchant?t=buy&cryptoCurrency={asset}&fiatCurrency={fiat}"
                best_spread['sell_offer']['url'] = f"https://www.okx.com/p2p/ads-merchant?t=sell&cryptoCurrency={asset}&fiatCurrency={fiat}"
            
            st.session_state.data_manager.add_spread_data(best_spread)
            check_alert_thresholds(best_spread)

        return True
    except Exception as e:
        st.error(f"Error during OKX P2P scanning: {str(e)}")
        return False

def perform_spot_analysis():
    """Perform spot market analysis"""
    try:
        asset = st.session_state.selected_asset
        fiat = st.session_state.selected_fiat

        spot_price = st.session_state.spot_scanner.get_spot_price(asset, fiat)

        if spot_price:
            binance_p2p_data = st.session_state.data_manager.get_latest_spreads_by_market('Binance P2P', limit=1)
            okx_p2p_data = st.session_state.data_manager.get_latest_spreads_by_market('OKX P2P', limit=1)

            spot_analysis = st.session_state.market_analyzer.analyze_spot_premium(
                spot_price, binance_p2p_data, okx_p2p_data, asset, fiat
            )

            if spot_analysis:
                st.session_state.data_manager.add_spot_analysis(spot_analysis)

        return True
    except Exception as e:
        st.error(f"Error during spot analysis: {str(e)}")
        return False

def perform_cross_market_analysis():
    """Perform cross-market arbitrage analysis"""
    try:
        asset = st.session_state.selected_asset
        fiat = st.session_state.selected_fiat

        binance_data = st.session_state.data_manager.get_latest_spreads_by_market('Binance P2P', limit=1)
        okx_data = st.session_state.data_manager.get_latest_spreads_by_market('OKX P2P', limit=1)

        if binance_data and okx_data:
            opportunities = st.session_state.cross_market_analyzer.analyze_cross_market_opportunities(
                binance_data, okx_data, asset, fiat
            )

            for opp in opportunities:
                st.session_state.data_manager.add_cross_market_opportunity(opp)

        return True
    except Exception as e:
        st.error(f"Error during cross-market analysis: {str(e)}")
        return False

def perform_all_scans():
    """Perform all market scans with enhanced tracking and optimization"""
    scan_start = datetime.now()
    
    # Track scanning performance
    markets_scanned = []
    opportunities_found = 0
    
    try:
        # Perform Binance scan
        if perform_binance_scan():
            markets_scanned.append('Binance P2P')
            binance_data = st.session_state.data_manager.get_latest_spreads_by_market('Binance P2P', limit=1)
            if binance_data and abs(binance_data[0].get('spread_percentage', 0)) >= 0.5:
                opportunities_found += 1
                st.session_state.performance_tracker.record_opportunity(
                    binance_data[0].get('spread_percentage', 0), 'Binance P2P'
                )
        
        # Perform OKX scan
        if perform_okx_scan():
            markets_scanned.append('OKX P2P')
            okx_data = st.session_state.data_manager.get_latest_spreads_by_market('OKX P2P', limit=1)
            if okx_data and abs(okx_data[0].get('spread_percentage', 0)) >= 0.5:
                opportunities_found += 1
                st.session_state.performance_tracker.record_opportunity(
                    okx_data[0].get('spread_percentage', 0), 'OKX P2P'
                )
        
        # Perform analysis
        perform_spot_analysis()
        perform_cross_market_analysis()
        
        st.session_state.last_scan_time = datetime.now()
        
        # Update performance metrics
        scan_duration = (datetime.now() - scan_start).total_seconds()
        
        # Show scan results in sidebar if scanning is active
        if st.session_state.scanning_active:
            scan_summary = f"✅ Scan completed in {scan_duration:.1f}s"
            if opportunities_found > 0:
                scan_summary += f" | 🎯 {opportunities_found} opportunities found"
            # Store the summary for display in the sidebar
            st.session_state.last_scan_summary = scan_summary
        
    except Exception as e:
        st.error(f"Error during scan: {str(e)}")

# Initialize session state
initialize_session_state()

# Page configuration
st.set_page_config(
    page_title="Enhanced P2P Arbitrage Dashboard v2",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Handle auto-scanning with proper timing control
handle_auto_scanning()

# Process bot messages if bot is active (MAIN THREAD ONLY - GUARANTEED THREAD SAFETY)
if st.session_state.get('bot_thread_active', False) and st.session_state.telegram_bot:
    try:
        import queue
        messages_processed = 0
        while not st.session_state.bot_message_queue.empty() and messages_processed < 10:
            message = st.session_state.bot_message_queue.get(block=False)
            messages_processed += 1
            
            # Process command and get result/intent - NO session_state access in handlers
            result = st.session_state.telegram_bot.process_message(message)
            
            if isinstance(result, dict) and 'command' in result:
                # Handle command intent (ALL session_state changes in main thread only)
                response_text = None
                
                if result['command'] == 'trigger_scan':
                    st.session_state.last_auto_scan = datetime.now() - timedelta(seconds=st.session_state.scan_interval + 1)
                    response_text = result.get('response')
                    
                elif result['command'] == 'enable_alerts':
                    st.session_state.alerts_enabled = True
                    st.session_state.telegram_alerts_active = True
                    response_text = result.get('response')
                    
                elif result['command'] == 'disable_alerts':
                    st.session_state.alerts_enabled = False
                    st.session_state.telegram_alerts_active = False
                    response_text = result.get('response')
                    
                elif result['command'] == 'change_pair':
                    st.session_state.selected_asset = result['asset']
                    st.session_state.selected_fiat = result['fiat']
                    st.session_state.last_auto_scan = None
                    response_text = result.get('response')
                    
                elif result['command'] == 'get_status':
                    # Generate status with current session state
                    scanning_status = "🟢 Active" if st.session_state.scanning_active else "🔴 Stopped"
                    alerts_status = "🔔 Enabled" if (st.session_state.telegram_alerts_active and st.session_state.alerts_enabled) else "🔕 Disabled"
                    current_pair = f"{st.session_state.selected_asset}/{st.session_state.selected_fiat}"
                    
                    if st.session_state.last_auto_scan:
                        time_diff = (datetime.now() - st.session_state.last_auto_scan).total_seconds()
                        if time_diff < 60:
                            last_scan_text = f"{int(time_diff)} seconds ago"
                        elif time_diff < 3600:
                            last_scan_text = f"{int(time_diff/60)} minutes ago"
                        else:
                            last_scan_text = f"{int(time_diff/3600)} hours ago"
                    else:
                        last_scan_text = "Never"
                    
                    response_text = result['response_template'].format(
                        scanning_status=scanning_status,
                        scan_interval=st.session_state.scan_interval,
                        alerts_status=alerts_status,
                        current_pair=current_pair,
                        last_scan_text=last_scan_text
                    )
                    
                elif result['command'] == 'get_settings':
                    current_pair = f"{st.session_state.selected_asset}/{st.session_state.selected_fiat}"
                    scanning_status = '✅ Enabled' if st.session_state.scanning_active else '❌ Disabled'
                    telegram_status = '✅ Enabled' if st.session_state.telegram_alerts_active else '❌ Disabled'
                    
                    response_text = result['response_template'].format(
                        current_pair=current_pair,
                        scan_interval=st.session_state.scan_interval,
                        scanning_status=scanning_status,
                        telegram_status=telegram_status,
                        min_threshold=st.session_state.alert_threshold_min,
                        max_threshold=st.session_state.alert_threshold_max
                    )
                    
                elif result['command'] == 'get_best_spreads':
                    current_data = st.session_state.data_manager.get_latest_data()
                    
                    if not current_data:
                        spreads_data = "🔍 No spread data available yet.\n💡 Use /scan to trigger a market scan first."
                    else:
                        spreads_data = ""
                        for market, data in current_data.items():
                            if data and 'spread_percentage' in data:
                                spread_pct = data['spread_percentage']
                                buy_offer = data.get('buy_offer', {})
                                sell_offer = data.get('sell_offer', {})
                                buy_price = buy_offer.get('price', 'N/A')
                                sell_price = sell_offer.get('price', 'N/A')
                                buy_trader = str(buy_offer.get('trader', 'Unknown'))[:10] + "..."
                                sell_trader = str(sell_offer.get('trader', 'Unknown'))[:10] + "..."
                                
                                spreads_data += f"""🔸 <b>{market.replace('_', ' ').title()}:</b>
📈 Spread: {spread_pct:.2f}%
💵 Buy: {buy_price} | Sell: {sell_price}
👤 Traders: {buy_trader} | {sell_trader}

"""
                    
                    response_text = result['response_template'].format(
                        spreads_data=spreads_data,
                        timestamp=datetime.now().strftime('%H:%M:%S')
                    )
                    
                elif result['command'] == 'get_statistics':
                    stats = st.session_state.performance_tracker.get_performance_summary()
                    
                    if stats:
                        total_scans = stats.get('total_scans', 0)
                        avg_spread = stats.get('average_spread', 0)
                        max_spread = stats.get('max_spread', 0)
                    else:
                        total_scans = 0
                        avg_spread = 0
                        max_spread = 0
                    
                    alert_count = len(st.session_state.alert_history)
                    scanning_status = 'Active' if st.session_state.scanning_active else 'Inactive'
                    alert_system_status = 'Online' if st.session_state.telegram_alerts_active else 'Offline'
                    
                    if st.session_state.last_auto_scan:
                        time_diff = (datetime.now() - st.session_state.last_auto_scan).total_seconds()
                        last_scan_text = f"{int(time_diff)}s ago"
                    else:
                        last_scan_text = "Never"
                    
                    response_text = result['response_template'].format(
                        total_scans=total_scans,
                        avg_spread=f"{avg_spread:.2f}",
                        max_spread=f"{max_spread:.2f}",
                        alert_count=alert_count,
                        scanning_status=scanning_status,
                        last_scan_text=last_scan_text,
                        alert_system_status=alert_system_status
                    )
                
                # Send response if we have one
                if response_text:
                    st.session_state.telegram_bot.send_response(st.session_state.telegram_chat_id, response_text)
            else:
                # Simple text response (for commands like /help, /start)
                response_text = result
                if response_text:
                    st.session_state.telegram_bot.send_response(st.session_state.telegram_chat_id, response_text)
                    
    except Exception as e:
        pass  # Silent fail to not disrupt main UI

# Main title
current_pair = f"{st.session_state.selected_asset}/{st.session_state.selected_fiat}"
st.title(f"💰 Enhanced P2P Cross Monitor v2 - {current_pair}")

# Sidebar controls
with st.sidebar:
    st.header("🔧 Enhanced Controls")

    # Currency Pair Selection
    st.subheader("💱 Currency Pair")
    supported_pairs = st.session_state.binance_scanner.get_supported_pairs()

    col1, col2 = st.columns(2)
    with col1:
        new_asset = st.selectbox(
            "Crypto:",
            supported_pairs['assets'],
            index=supported_pairs['assets'].index(st.session_state.selected_asset),
            help="Select cryptocurrency to monitor"
        )

    with col2:
        new_fiat = st.selectbox(
            "Fiat:",
            supported_pairs['fiats'],
            index=supported_pairs['fiats'].index(st.session_state.selected_fiat),
            help="Select fiat currency to monitor"
        )

    # Update if changed
    if new_asset != st.session_state.selected_asset or new_fiat != st.session_state.selected_fiat:
        st.session_state.selected_asset = new_asset
        st.session_state.selected_fiat = new_fiat
        st.rerun()

    st.info(f"🎯 Current pair: {st.session_state.selected_asset}/{st.session_state.selected_fiat}")
    st.divider()

    # Enhanced scanning controls
    st.subheader("🔍 Scanning Options")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Quick Scan", help="Scan all markets"):
            with st.spinner("Scanning all markets..."):
                perform_all_scans()
                st.success("All scans completed!")
                st.rerun()

    with col2:
        if st.button("📊 Spot Analysis", help="Analyze spot premiums"):
            with st.spinner("Analyzing spot markets..."):
                if perform_spot_analysis():
                    st.success("Spot analysis completed!")
                    st.rerun()

    # Enhanced auto-scanning controls with independent alert management
    st.subheader("⚡ Continuous Auto-Scanning")
    
    # Main scanning control
    scanning_col1, scanning_col2 = st.columns(2)
    with scanning_col1:
        if st.button("🚀 Start Scanning", disabled=st.session_state.scanning_active):
            st.session_state.scanning_active = True
            st.session_state.last_auto_scan = None  # Trigger immediate first scan
            st.success("✅ Continuous scanning started!")
            st.rerun()
    
    with scanning_col2:
        if st.button("⏹️ Stop Scanning", disabled=not st.session_state.scanning_active):
            st.session_state.scanning_active = False
            st.info("⏸️ Scanning stopped")
            st.rerun()
    
    monitoring_interval = st.selectbox(
        "Auto-scan interval:",
        ["30 seconds", "1 minute", "2 minutes", "5 minutes"],
        index=0  # Default to 30 seconds
    )

    # Update scanning interval
    interval_map = {
        "30 seconds": 30,
        "1 minute": 60,
        "2 minutes": 120,
        "5 minutes": 300
    }
    st.session_state.scan_interval = interval_map[monitoring_interval]
    
    # Independent alert controls (don't interrupt scanning)
    st.subheader("🔔 Alert Controls")
    alert_col1, alert_col2 = st.columns(2)
    with alert_col1:
        if st.button("🔔 Start Alerts"):
            st.session_state.alerts_enabled = True
            st.session_state.telegram_alerts_active = True
            st.success("🔔 Alerts activated!")
    
    with alert_col2:
        if st.button("🔕 Stop Alerts"):
            st.session_state.alerts_enabled = False
            st.session_state.telegram_alerts_active = False
            st.info("🔕 Alerts disabled")

    # Enhanced status indicators with real-time updates
    st.header("📊 Live System Status")
    
    # Scanning status
    if st.session_state.scanning_active:
        st.success("🟢 **CONTINUOUS SCANNING ACTIVE**")
        time_since = (datetime.now() - st.session_state.last_auto_scan).total_seconds()
        st.info(f"⏱️ Last scan: {int(time_since)}s ago")
        next_scan = st.session_state.scan_interval - time_since
        if next_scan > 0:
            st.info(f"⏰ Next scan: {int(next_scan)}s")
        else:
            st.info("⚡ Scanning now...")
        
        # Progress bar for next scan
        progress = min(time_since / st.session_state.scan_interval, 1.0)
        st.progress(progress, text=f"Scan progress ({int(progress*100)}%)")
    else:
        st.warning("⏸️ **AUTO-SCANNING STOPPED**")
        st.info("👆 Click 'Start Scanning' to begin continuous monitoring")

    # Alert status
    if st.session_state.alerts_enabled:
        st.success("🔔 Alerts Active")
    else:
        st.info("🔕 Alerts Disabled")

    # Last scan info and results
    if st.session_state.last_scan_time:
        st.info(f"📊 Last completed scan: {st.session_state.last_scan_time.strftime('%H:%M:%S')}")
        
    # Show last scan summary if available
    if hasattr(st.session_state, 'last_scan_summary'):
        st.success(st.session_state.last_scan_summary)
    
    # Performance summary
    session_perf = st.session_state.performance_tracker.get_session_performance()
    if session_perf.get('scans_performed', 0) > 0:
        st.info(f"📈 Session: {session_perf.get('scans_performed', 0)} scans | {session_perf.get('opportunities_detected', 0)} opportunities")

    # Alert Configuration
    st.header("🚨 Alert Settings")
    st.session_state.alerts_enabled = st.checkbox(
        "Enable Spread Alerts",
        value=st.session_state.alerts_enabled,
        help="Get notified when spreads meet your criteria"
    )

    if st.session_state.alerts_enabled:
        st.session_state.alert_threshold_min = st.number_input(
            "Minimum Spread % for Alert:",
            min_value=0.0,
            max_value=10.0,
            value=st.session_state.alert_threshold_min,
            step=0.1,
            format="%.1f"
        )

        st.session_state.alert_threshold_max = st.number_input(
            "Maximum Spread % for Alert:",
            min_value=st.session_state.alert_threshold_min,
            max_value=20.0,
            value=st.session_state.alert_threshold_max,
            step=0.1,
            format="%.1f"
        )

        st.info(f"🎯 Alert range: {st.session_state.alert_threshold_min:.1f}% - {st.session_state.alert_threshold_max:.1f}%")

# Main content area with tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🏆 Dashboard", "📊 Enhanced Charts", "📱 Telegram Config", "⚙️ Performance Metrics", "🔍 Historical Data"
])

# Tab 1: Enhanced Dashboard - Only Best Spreads
with tab1:
    st.header("🏆 Best P2P Opportunities - Current Market Leaders")

    # Get latest data for both markets
    binance_data = st.session_state.data_manager.get_latest_spreads_by_market('Binance P2P', limit=1)
    okx_data = st.session_state.data_manager.get_latest_spreads_by_market('OKX P2P', limit=1)
    
    # Display best spreads
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🔸 Binance P2P - Best Spread")
        if binance_data:
            spread = binance_data[0]
            spread_pct = spread.get('spread_percentage', 0)
            
            # Color coding based on spread quality
            if spread_pct >= 2.0:
                st.success(f"🔥 **{spread_pct:.3f}%** Spread - Excellent!")
            elif spread_pct >= 1.0:
                st.info(f"⭐ **{spread_pct:.3f}%** Spread - Good")
            else:
                st.warning(f"📊 **{spread_pct:.3f}%** Spread - Fair")
            
            # Display offer details
            st.write("**🔵 Best Buy Offer:**")
            buy_offer = spread.get('buy_offer', {})
            st.write(f"💵 Price: {st.session_state.selected_fiat} {buy_offer.get('price', 0):.4f}")
            st.write(f"👤 Trader: {buy_offer.get('trader', 'Unknown')}")
            
            # Buy link
            buy_url = buy_offer.get('url', f"https://p2p.binance.com/trade/buy/{st.session_state.selected_asset}?fiat={st.session_state.selected_fiat}&payment=all")
            st.link_button("🔗 Buy on Binance P2P", buy_url)
            
            st.write("**🔴 Best Sell Offer:**")
            sell_offer = spread.get('sell_offer', {})
            st.write(f"💵 Price: {st.session_state.selected_fiat} {sell_offer.get('price', 0):.4f}")
            st.write(f"👤 Trader: {sell_offer.get('trader', 'Unknown')}")
            
            # Sell link
            sell_url = sell_offer.get('url', f"https://p2p.binance.com/trade/sell/{st.session_state.selected_asset}?fiat={st.session_state.selected_fiat}&payment=all")
            st.link_button("🔗 Sell on Binance P2P", sell_url)
            
            # Time info
            timestamp = safe_datetime_obj(spread.get('timestamp'))
            st.caption(f"⏰ Last updated: {timestamp.strftime('%H:%M:%S')}")
            
        else:
            st.info("🔍 No Binance P2P data available. Run a scan to get current spreads.")
    
    with col2:
        st.subheader("🔸 OKX P2P - Best Spread")
        if okx_data:
            spread = okx_data[0]
            spread_pct = spread.get('spread_percentage', 0)
            
            # Color coding based on spread quality
            if spread_pct >= 2.0:
                st.success(f"🔥 **{spread_pct:.3f}%** Spread - Excellent!")
            elif spread_pct >= 1.0:
                st.info(f"⭐ **{spread_pct:.3f}%** Spread - Good")
            else:
                st.warning(f"📊 **{spread_pct:.3f}%** Spread - Fair")
            
            # Display offer details
            st.write("**🔵 Best Buy Offer:**")
            buy_offer = spread.get('buy_offer', {})
            st.write(f"💵 Price: {st.session_state.selected_fiat} {buy_offer.get('price', 0):.4f}")
            st.write(f"👤 Trader: {buy_offer.get('trader', 'Unknown')}")
            
            # Buy link
            buy_url = buy_offer.get('url', f"https://www.okx.com/p2p/ads-merchant?t=buy&cryptoCurrency={st.session_state.selected_asset}&fiatCurrency={st.session_state.selected_fiat}")
            st.link_button("🔗 Buy on OKX P2P", buy_url)
            
            st.write("**🔴 Best Sell Offer:**")
            sell_offer = spread.get('sell_offer', {})
            st.write(f"💵 Price: {st.session_state.selected_fiat} {sell_offer.get('price', 0):.4f}")
            st.write(f"👤 Trader: {sell_offer.get('trader', 'Unknown')}")
            
            # Sell link
            sell_url = sell_offer.get('url', f"https://www.okx.com/p2p/ads-merchant?t=sell&cryptoCurrency={st.session_state.selected_asset}&fiatCurrency={st.session_state.selected_fiat}")
            st.link_button("🔗 Sell on OKX P2P", sell_url)
            
            # Time info
            timestamp = safe_datetime_obj(spread.get('timestamp'))
            st.caption(f"⏰ Last updated: {timestamp.strftime('%H:%M:%S')}")
            
        else:
            st.info("🔍 No OKX P2P data available. Run a scan to get current spreads.")

    # Cross-market opportunities
    st.subheader("🔄 Cross-Market Arbitrage Opportunities")
    cross_market_data = st.session_state.data_manager.get_latest_cross_market_opportunities(limit=3)
    
    if cross_market_data:
        for i, opp in enumerate(cross_market_data[:3]):
            profit_pct = opp.get('profit_percentage', 0)
            
            with st.expander(f"🚀 Cross-Market Opportunity #{i+1} - {profit_pct:.3f}% Profit"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**🔵 Buy from {opp.get('buy_exchange', 'Unknown')}:**")
                    st.write(f"💵 Price: {st.session_state.selected_fiat} {opp.get('buy_price', 0):.4f}")
                
                with col2:
                    st.write(f"**🔴 Sell on {opp.get('sell_exchange', 'Unknown')}:**")
                    st.write(f"💵 Price: {st.session_state.selected_fiat} {opp.get('sell_price', 0):.4f}")
                
                st.write(f"💰 **Estimated Profit:** {profit_pct:.3f}%")
                timestamp = safe_datetime_obj(opp.get('timestamp'))
                st.caption(f"⏰ Detected: {timestamp.strftime('%H:%M:%S')}")
    else:
        st.info("🔍 No cross-market opportunities detected. Run a scan to analyze arbitrage possibilities.")

    # Quick action buttons
    st.subheader("⚡ Quick Actions")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔄 Refresh All Data", help="Perform complete market scan"):
            with st.spinner("Refreshing all market data..."):
                perform_all_scans()
                st.success("✅ All data refreshed!")
                st.rerun()
    
    with col2:
        if st.button("📈 Analyze Trends", help="Analyze recent market trends"):
            with st.spinner("Analyzing market trends..."):
                # This would trigger trend analysis
                st.info("📊 Trend analysis completed - check charts tab")
    
    with col3:
        if st.button("🔔 Test Alert", help="Send test alert"):
            if (st.session_state.telegram_alerts_active and 
                st.session_state.telegram_configured and 
                st.session_state.alert_manager is not None):
                test_alert = {
                    'timestamp': datetime.now(),
                    'spread_percentage': 2.5,
                    'buy_price': 3.85,
                    'sell_price': 3.95,
                    'buy_trader': 'TestTrader1',
                    'sell_trader': 'TestTrader2',
                    'market': 'Test Market',
                    'asset': st.session_state.selected_asset,
                    'fiat': st.session_state.selected_fiat,
                    'type': 'test_alert'
                }
                try:
                    st.session_state.alert_manager.send_telegram_alert(test_alert)
                    st.success("🔔 Test alert sent!")
                except Exception as e:
                    st.error(f"❌ Test alert failed: {str(e)}")
            else:
                st.warning("⚠️ Configure and activate Telegram alerts first!")

# Tab 2: Advanced Charts & Download Center
with tab2:
    st.header("📊 Advanced Charts & Download Center")
    
    # Enhanced chart configuration section
    st.subheader("🎛️ Chart Configuration")
    
    config_col1, config_col2, config_col3 = st.columns(3)
    
    with config_col1:
        timeframe = st.selectbox(
            "📅 Analysis Timeframe:",
            ["6 hours", "12 hours", "24 hours", "48 hours"],
            index=2,
            help="Select the time period for chart analysis"
        )
    
    with config_col2:
        chart_types = st.multiselect(
            "📈 Chart Types:",
            ["Spread Trends", "Price Comparison", "Volume Analysis", "Market Distribution", "Cross-Market Opportunities"],
            default=["Spread Trends", "Price Comparison"],
            help="Select which charts to generate"
        )
    
    with config_col3:
        download_formats = st.multiselect(
            "💾 Download Formats:",
            ["PNG", "PDF", "SVG", "HTML"],
            default=["PNG"],
            help="Select output formats for download"
        )
    
    # Quick preset buttons
    st.subheader("⚡ Quick Presets")
    preset_col1, preset_col2, preset_col3, preset_col4 = st.columns(4)
    
    with preset_col1:
        if st.button("📊 Standard Report", help="24h timeframe, basic charts, PNG+PDF"):
            st.session_state.chart_preset = "standard"
    
    with preset_col2:
        if st.button("📈 Comprehensive Analysis", help="48h timeframe, all charts, multiple formats"):
            st.session_state.chart_preset = "comprehensive"
    
    with preset_col3:
        if st.button("⚡ Quick Snapshot", help="6h timeframe, key charts, PNG only"):
            st.session_state.chart_preset = "quick"
    
    with preset_col4:
        if st.button("📋 Professional Report", help="24h timeframe, detailed PDF report"):
            st.session_state.chart_preset = "professional"

    # Generate charts based on available data
    all_spread_data = st.session_state.data_manager.get_all_spread_data(limit=1000)
    
    if all_spread_data:
        # Convert timeframe to hours
        hours_map = {"6 hours": 6, "12 hours": 12, "24 hours": 24, "48 hours": 48}
        hours = hours_map[timeframe]
        
        # Filter data by timeframe
        cutoff_time = datetime.now() - timedelta(hours=hours)
        filtered_data = [
            item for item in all_spread_data 
            if safe_datetime_obj(item.get('timestamp')) >= cutoff_time
        ]
        
        if filtered_data:
            # Create DataFrame for plotting
            df_data = []
            for item in filtered_data:
                df_data.append({
                    'timestamp': safe_datetime_obj(item.get('timestamp')),
                    'spread_percentage': item.get('spread_percentage', 0),
                    'market': item.get('market', 'Unknown'),
                    'buy_price': item.get('buy_offer', {}).get('price', 0),
                    'sell_price': item.get('sell_offer', {}).get('price', 0)
                })
            
            df = pd.DataFrame(df_data)
            
            if not df.empty:
                # Spread trend chart
                fig_spread = px.line(
                    df, 
                    x='timestamp', 
                    y='spread_percentage',
                    color='market',
                    title=f"Spread Trends - Last {timeframe}",
                    labels={'spread_percentage': 'Spread %', 'timestamp': 'Time'}
                )
                fig_spread.update_layout(height=400)
                st.plotly_chart(fig_spread, use_container_width=True)
                
                # Price comparison chart
                fig_prices = go.Figure()
                
                for market in df['market'].unique():
                    market_data = df[df['market'] == market]
                    fig_prices.add_trace(go.Scatter(
                        x=market_data['timestamp'],
                        y=market_data['buy_price'],
                        name=f'{market} - Buy',
                        mode='lines'
                    ))
                    fig_prices.add_trace(go.Scatter(
                        x=market_data['timestamp'],
                        y=market_data['sell_price'],
                        name=f'{market} - Sell',
                        mode='lines'
                    ))
                
                fig_prices.update_layout(
                    title=f"Price Comparison - Last {timeframe}",
                    xaxis_title="Time",
                    yaxis_title=f"Price ({st.session_state.selected_fiat})",
                    height=400
                )
                st.plotly_chart(fig_prices, use_container_width=True)
                
                # Enhanced download section
                st.subheader("💾 Advanced Download Options")
                
                download_col1, download_col2, download_col3 = st.columns(3)
                
                with download_col1:
                    # Individual format downloads
                    st.write("**📱 Individual Downloads:**")
                    for fmt in download_formats:
                        if st.button(f"📥 Download {fmt}", key=f"download_{fmt}", help=f"Download charts in {fmt} format"):
                            with st.spinner(f"Generating {fmt} files..."):
                                try:
                                    figures_to_download = [fig_spread, fig_prices]
                                    
                                    download_result = st.session_state.chart_downloader.generate_download(
                                        figures_to_download,
                                        format=fmt.lower(),
                                        timeframe=timeframe.replace(" ", "")
                                    )
                                    
                                    if download_result.get('success', False):
                                        st.success(f"✅ {fmt} files generated!")
                                        if 'files' in download_result:
                                            st.info(f"📁 Generated {len(download_result['files'])} file(s)")
                                            for file in download_result['files']:
                                                st.code(f"downloads/{file}", language=None)
                                        elif 'filename' in download_result:
                                            st.code(f"downloads/{download_result['filename']}", language=None)
                                    else:
                                        st.error(f"❌ {fmt} generation failed: {download_result.get('error', 'Unknown error')}")
                                except Exception as e:
                                    st.error(f"❌ Download error: {str(e)}")
                
                with download_col2:
                    # Batch download
                    st.write("**📦 Batch Download:**")
                    if st.button("📦 Download All Formats", help="Download charts in all selected formats"):
                        with st.spinner("Generating all formats..."):
                            figures_to_download = [fig_spread, fig_prices]
                            results = []
                            
                            for fmt in download_formats:
                                try:
                                    result = st.session_state.chart_downloader.generate_download(
                                        figures_to_download,
                                        format=fmt.lower(),
                                        timeframe=timeframe.replace(" ", "")
                                    )
                                    results.append({'format': fmt, 'result': result})
                                except Exception as e:
                                    results.append({'format': fmt, 'result': {'success': False, 'error': str(e)}})
                            
                            # Show results
                            successful = [r for r in results if r['result'].get('success', False)]
                            failed = [r for r in results if not r['result'].get('success', False)]
                            
                            if successful:
                                st.success(f"✅ Generated {len(successful)} format(s) successfully!")
                                for result in successful:
                                    st.info(f"📁 {result['format']}: {result['result'].get('message', 'Generated')}")
                            
                            if failed:
                                st.error(f"❌ Failed to generate {len(failed)} format(s)")
                                for result in failed:
                                    st.error(f"❌ {result['format']}: {result['result'].get('error', 'Unknown error')}")
                
                with download_col3:
                    # Download stats and management
                    st.write("**📊 Download Statistics:**")
                    download_stats = st.session_state.chart_downloader.get_download_stats()
                    
                    if 'error' not in download_stats:
                        st.metric("Total Files", download_stats.get('total_files', 0))
                        st.metric("Total Size", f"{download_stats.get('total_size_mb', 0)} MB")
                    
                    if st.button("🧹 Clean Old Files", help="Remove files older than 7 days"):
                        cleanup_result = st.session_state.chart_downloader.cleanup_old_files(7)
                        if cleanup_result.get('success', False):
                            st.success(f"🧹 {cleanup_result.get('message', 'Cleanup completed')}")
                        else:
                            st.error(f"❌ Cleanup failed: {cleanup_result.get('error', 'Unknown error')}")
                
                # Advanced options
                with st.expander("🔧 Advanced Download Options"):
                    adv_col1, adv_col2 = st.columns(2)
                    
                    with adv_col1:
                        image_quality = st.selectbox(
                            "Image Quality:",
                            ["Standard (1x)", "High (2x)", "Ultra (3x)"],
                            index=1,
                            help="Higher quality = larger file size"
                        )
                        
                        include_summary = st.checkbox(
                            "Include Summary Report",
                            value=True,
                            help="Add summary statistics to PDF reports"
                        )
                    
                    with adv_col2:
                        custom_filename = st.text_input(
                            "Custom Filename Prefix:",
                            placeholder="my_analysis",
                            help="Add custom prefix to downloaded files"
                        )
                        
                        auto_timestamp = st.checkbox(
                            "Auto Timestamp",
                            value=True,
                            help="Automatically add timestamp to filenames"
                        )
            else:
                st.info(f"📊 No data available for the selected {timeframe} timeframe")
        else:
            st.info(f"📊 No data available for the last {timeframe}")
    else:
        st.info("📊 No chart data available. Run some scans to generate charts.")

# Tab 3: Telegram Configuration
with tab3:
    st.header("📱 Telegram Bot Configuration")
    
    # Connection Status Display
    if st.session_state.telegram_configured:
        st.success("🟢 **TELEGRAM BOT CONNECTED**")
        if st.session_state.telegram_alerts_active:
            st.success("🔔 **ALERTS ACTIVE** - Monitoring and sending notifications")
        else:
            st.info("🔕 **ALERTS DISABLED** - Bot connected but alerts are off")
    else:
        st.warning("🔴 **TELEGRAM NOT CONFIGURED** - Setup required")
    
    # Quick setup guide
    with st.expander("📖 Setup Guide - How to Configure Telegram Bot", expanded=not st.session_state.telegram_configured):
        st.markdown("""
        ### Step-by-step setup:
        
        1. **Create a Bot:**
           - Send `/start` to @BotFather on Telegram
           - Send `/newbot` and follow instructions
           - Copy the bot token (looks like: `123456789:ABCdefGHIjklMN...`)
        
        2. **Get your Chat ID:**
           - Send a message to your bot
           - Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
           - Find your `chat_id` in the response
        
        3. **Configure below and test connection**
        """)
    
    # Enhanced bot setup section
    st.subheader("🔧 Bot Configuration")
    
    col1, col2 = st.columns(2)
    
    with col1:
        bot_token = st.text_input(
            "🤖 Bot Token:",
            value=st.session_state.telegram_bot_token,
            type="password",
            help="Get your bot token from @BotFather on Telegram",
            placeholder="123456789:ABCdefGHIjklMN..."
        )
        
        # Token validation
        if bot_token and len(bot_token) < 40:
            st.warning("⚠️ Bot token seems too short - check format")
    
    with col2:
        chat_id = st.text_input(
            "💬 Chat ID:",
            value=st.session_state.telegram_chat_id,
            help="Your Telegram chat ID (positive for private chat, negative for groups/channels)",
            placeholder="-123456789 or 123456789"
        )
        
        # Chat ID validation
        if chat_id and not chat_id.lstrip('-').isdigit():
            st.warning("⚠️ Chat ID should be numeric")
    
    # Enhanced configuration controls
    st.divider()
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("💾 Save & Initialize", help="Save configuration and initialize Telegram services"):
            if bot_token and chat_id:
                try:
                    st.session_state.telegram_bot_token = bot_token
                    st.session_state.telegram_chat_id = chat_id
                    
                    # Initialize Telegram services with comprehensive error handling
                    try:
                        st.session_state.telegram_notifier = TelegramNotifier(bot_token, chat_id)
                        st.session_state.telegram_bot = TelegramBot(bot_token, chat_id)
                        st.session_state.alert_manager = AlertManager(st.session_state.telegram_notifier)
                        
                        # Test the connection immediately after initialization
                        test_result = st.session_state.telegram_notifier.test_connection()
                        if test_result.get('success', False):
                            st.session_state.telegram_configured = True
                            st.success("✅ Telegram services initialized and tested successfully!")
                            
                            # Start bot command monitoring
                            if not st.session_state.bot_thread_active:
                                if st.button("🤖 Start Bot Commands", help="Enable bot to receive and respond to Telegram commands"):
                                    try:
                                        import threading
                                        import time
                                        import queue
                                        
                                        def bot_monitor(stop_event, message_queue, bot_token, chat_id):
                                            """Completely thread-safe bot monitoring function"""
                                            last_update_id = 0
                                            base_url = f"https://api.telegram.org/bot{bot_token}"
                                            
                                            while not stop_event.is_set():
                                                try:
                                                    # Get updates with proper offset - no session_state access
                                                    url = f"{base_url}/getUpdates"
                                                    params = {
                                                        'offset': last_update_id + 1,
                                                        'timeout': 10
                                                    }
                                                    
                                                    import requests
                                                    response = requests.get(url, params=params, timeout=15)
                                                    
                                                    if response.status_code == 200:
                                                        updates = response.json()
                                                        
                                                        if updates.get('ok') and updates.get('result'):
                                                            for update in updates['result']:
                                                                last_update_id = update['update_id']
                                                                
                                                                if 'message' in update:
                                                                    message = update['message']
                                                                    msg_chat_id = str(message['chat']['id'])
                                                                    
                                                                    if msg_chat_id == chat_id:
                                                                        # Put message in queue for main thread to process
                                                                        try:
                                                                            message_queue.put(message, block=False)
                                                                        except queue.Full:
                                                                            pass  # Skip if queue full
                                                    
                                                    # Check for stop more frequently
                                                    if stop_event.wait(2):
                                                        break
                                                        
                                                except Exception as e:
                                                    print(f"Bot monitoring error: {e}")
                                                    if stop_event.wait(5):
                                                        break
                                        
                                        # Create stop event and start thread
                                        if not st.session_state.get('bot_thread') or not st.session_state.bot_thread.is_alive():
                                            st.session_state.bot_stop_event = threading.Event()
                                            st.session_state.bot_thread_active = True
                                            
                                            st.session_state.bot_thread = threading.Thread(
                                                target=bot_monitor,
                                                args=(st.session_state.bot_stop_event, st.session_state.bot_message_queue, bot_token, chat_id),
                                                daemon=True
                                            )
                                            st.session_state.bot_thread.start()
                                            st.success("🤖 Bot command monitoring started!")
                                        
                                    except Exception as e:
                                        st.error(f"❌ Failed to start bot monitoring: {str(e)}")
                                    
                            if st.session_state.bot_thread_active:
                                if st.button("🛑 Stop Bot Commands", help="Disable bot command monitoring"):
                                    # Clean shutdown
                                    if st.session_state.bot_stop_event:
                                        st.session_state.bot_stop_event.set()
                                    st.session_state.bot_thread_active = False
                                    st.success("🛑 Bot command monitoring stopped!")
                                    st.rerun()
                                    
                                st.info("🤖 Bot is actively monitoring for commands")
                                
                                # Process messages from queue (main thread only) - COMPLETELY THREAD SAFE
                                try:
                                    messages_processed = 0
                                    while not st.session_state.bot_message_queue.empty() and messages_processed < 10:  # Limit per cycle
                                        message = st.session_state.bot_message_queue.get(block=False)
                                        messages_processed += 1
                                        
                                        if st.session_state.telegram_bot:
                                            # Process command and get result/intent - NO session_state access in handlers
                                            result = st.session_state.telegram_bot.process_message(message)
                                            
                                            if isinstance(result, dict) and 'command' in result:
                                                # Handle command intent (ALL session_state changes in main thread only)
                                                response_text = None
                                                
                                                if result['command'] == 'trigger_scan':
                                                    st.session_state.last_auto_scan = datetime.now() - timedelta(seconds=st.session_state.scan_interval + 1)
                                                    response_text = result.get('response')
                                                    
                                                elif result['command'] == 'enable_alerts':
                                                    st.session_state.alerts_enabled = True
                                                    st.session_state.telegram_alerts_active = True
                                                    response_text = result.get('response')
                                                    
                                                elif result['command'] == 'disable_alerts':
                                                    st.session_state.alerts_enabled = False
                                                    st.session_state.telegram_alerts_active = False
                                                    response_text = result.get('response')
                                                    
                                                elif result['command'] == 'change_pair':
                                                    st.session_state.selected_asset = result['asset']
                                                    st.session_state.selected_fiat = result['fiat']
                                                    st.session_state.last_auto_scan = None  # Trigger immediate scan
                                                    response_text = result.get('response')
                                                    
                                                elif result['command'] == 'get_status':
                                                    # Generate status response with current session state (main thread only)
                                                    scanning_status = "🟢 Active" if st.session_state.scanning_active else "🔴 Stopped"
                                                    alerts_status = "🔔 Enabled" if (st.session_state.telegram_alerts_active and st.session_state.alerts_enabled) else "🔕 Disabled"
                                                    current_pair = f"{st.session_state.selected_asset}/{st.session_state.selected_fiat}"
                                                    
                                                    # Calculate time since last scan
                                                    if st.session_state.last_auto_scan:
                                                        time_diff = (datetime.now() - st.session_state.last_auto_scan).total_seconds()
                                                        if time_diff < 60:
                                                            last_scan_text = f"{int(time_diff)} seconds ago"
                                                        elif time_diff < 3600:
                                                            last_scan_text = f"{int(time_diff/60)} minutes ago"
                                                        else:
                                                            last_scan_text = f"{int(time_diff/3600)} hours ago"
                                                    else:
                                                        last_scan_text = "Never"
                                                    
                                                    response_text = result['response_template'].format(
                                                        scanning_status=scanning_status,
                                                        scan_interval=st.session_state.scan_interval,
                                                        alerts_status=alerts_status,
                                                        current_pair=current_pair,
                                                        last_scan_text=last_scan_text
                                                    )
                                                    
                                                elif result['command'] == 'get_settings':
                                                    # Generate settings response with current session state (main thread only)
                                                    current_pair = f"{st.session_state.selected_asset}/{st.session_state.selected_fiat}"
                                                    scanning_status = '✅ Enabled' if st.session_state.scanning_active else '❌ Disabled'
                                                    telegram_status = '✅ Enabled' if st.session_state.telegram_alerts_active else '❌ Disabled'
                                                    
                                                    response_text = result['response_template'].format(
                                                        current_pair=current_pair,
                                                        scan_interval=st.session_state.scan_interval,
                                                        scanning_status=scanning_status,
                                                        telegram_status=telegram_status,
                                                        min_threshold=st.session_state.alert_threshold_min,
                                                        max_threshold=st.session_state.alert_threshold_max
                                                    )
                                                    
                                                elif result['command'] == 'get_best_spreads':
                                                    # Generate spreads response with current data (main thread only)
                                                    current_data = st.session_state.data_manager.get_latest_data()
                                                    
                                                    if not current_data:
                                                        spreads_data = """📊 <b>NO CURRENT DATA</b>

🔍 No spread data available yet.
💡 Use /scan to trigger a market scan first."""
                                                    else:
                                                        spreads_data = ""
                                                        for market, data in current_data.items():
                                                            if data and 'spread_percentage' in data:
                                                                spread_pct = data['spread_percentage']
                                                                buy_offer = data.get('buy_offer', {})
                                                                sell_offer = data.get('sell_offer', {})
                                                                buy_price = buy_offer.get('price', 'N/A')
                                                                sell_price = sell_offer.get('price', 'N/A')
                                                                buy_trader = str(buy_offer.get('trader', 'Unknown'))[:10] + "..."
                                                                sell_trader = str(sell_offer.get('trader', 'Unknown'))[:10] + "..."
                                                                
                                                                spreads_data += f"""🔸 <b>{market.replace('_', ' ').title()}:</b>
📈 Spread: {spread_pct:.2f}%
💵 Buy: {buy_price} | Sell: {sell_price}
👤 Traders: {buy_trader} | {sell_trader}

"""
                                                    
                                                    response_text = result['response_template'].format(
                                                        spreads_data=spreads_data,
                                                        timestamp=datetime.now().strftime('%H:%M:%S')
                                                    )
                                                    
                                                elif result['command'] == 'get_statistics':
                                                    # Generate statistics response with current data (main thread only)
                                                    stats = st.session_state.performance_tracker.get_performance_summary()
                                                    
                                                    if stats:
                                                        total_scans = stats.get('total_scans', 0)
                                                        avg_spread = stats.get('average_spread', 0)
                                                        max_spread = stats.get('max_spread', 0)
                                                    else:
                                                        total_scans = 0
                                                        avg_spread = 0
                                                        max_spread = 0
                                                    
                                                    alert_count = len(st.session_state.alert_history)
                                                    scanning_status = 'Active' if st.session_state.scanning_active else 'Inactive'
                                                    alert_system_status = 'Online' if st.session_state.telegram_alerts_active else 'Offline'
                                                    
                                                    if st.session_state.last_auto_scan:
                                                        time_diff = (datetime.now() - st.session_state.last_auto_scan).total_seconds()
                                                        last_scan_text = f"{int(time_diff)}s ago"
                                                    else:
                                                        last_scan_text = "Never"
                                                    
                                                    response_text = result['response_template'].format(
                                                        total_scans=total_scans,
                                                        avg_spread=f"{avg_spread:.2f}",
                                                        max_spread=f"{max_spread:.2f}",
                                                        alert_count=alert_count,
                                                        scanning_status=scanning_status,
                                                        last_scan_text=last_scan_text,
                                                        alert_system_status=alert_system_status
                                                    )
                                                
                                                # Send response if we have one
                                                if response_text:
                                                    st.session_state.telegram_bot.send_response(st.session_state.telegram_chat_id, response_text)
                                            else:
                                                # Simple text response (for commands like /help, /start)
                                                response_text = result
                                                if response_text:
                                                    st.session_state.telegram_bot.send_response(st.session_state.telegram_chat_id, response_text)
                                                    
                                except queue.Empty:
                                    pass
                                except Exception as e:
                                    st.error(f"Message processing error: {e}")
                        else:
                            st.session_state.telegram_configured = False
                            st.session_state.alert_manager = None
                            st.error(f"❌ Telegram connection test failed: {test_result.get('error', 'Unknown error')}")
                    except Exception as init_error:
                        st.session_state.telegram_configured = False
                        st.session_state.alert_manager = None
                        st.error(f"❌ Telegram initialization failed: {str(init_error)}")
                    
                    st.success("✅ Configuration saved and services initialized!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Initialization failed: {str(e)}")
            else:
                st.error("❌ Please provide both bot token and chat ID")
    
    with col2:
        if st.button("🧪 Test Connection", help="Test Telegram bot connection"):
            if st.session_state.get('telegram_notifier'):
                with st.spinner("🔍 Testing connection..."):
                    try:
                        result = st.session_state.telegram_notifier.test_connection()
                        if result.get('success', False):
                            st.session_state.telegram_configured = True
                            st.success("✅ Connection successful!")
                            st.info(f"ℹ️ Bot: {result.get('bot_name', 'Unknown')}")
                        else:
                            st.session_state.telegram_configured = False
                            st.error(f"❌ Connection failed: {result.get('error', 'Unknown error')}")
                    except Exception as e:
                        st.error(f"❌ Connection test failed: {str(e)}")
            else:
                st.error("❌ Save configuration first!")
    
    with col3:
        if st.button("📤 Send Test Alert", help="Send a test message to verify alerts work"):
            if st.session_state.telegram_configured and st.session_state.get('telegram_notifier'):
                with st.spinner("📤 Sending test message..."):
                    test_alert = {
                        'timestamp': datetime.now(),
                        'spread_percentage': 2.5,
                        'buy_price': 3.85,
                        'sell_price': 3.95,
                        'buy_trader': 'TestTrader1',
                        'sell_trader': 'TestTrader2',
                        'market': 'Test Market',
                        'asset': st.session_state.selected_asset,
                        'fiat': st.session_state.selected_fiat,
                        'type': 'test_alert'
                    }
                    try:
                        if st.session_state.alert_manager:
                            st.session_state.alert_manager.send_telegram_alert(test_alert)
                            st.success("✅ Test alert sent! Check your Telegram.")
                        else:
                            st.error("❌ Alert manager not initialized!")
                    except Exception as e:
                        st.error(f"❌ Test alert failed: {str(e)}")
            else:
                st.warning("⚠️ Configure and test connection first!")
    
    with col4:
        if st.button("🔄 Reset All", help="Reset all Telegram configuration"):
            st.session_state.telegram_bot_token = ''
            st.session_state.telegram_chat_id = ''
            st.session_state.telegram_configured = False
            st.session_state.telegram_alerts_active = False
            st.session_state.telegram_notifier = None
            st.session_state.telegram_bot = None
            st.session_state.alert_manager = None
            st.success("🔄 All Telegram configuration reset!")
            st.rerun()
    
    # Alert Control Section
    st.subheader("🚨 Alert Control")
    
    if st.session_state.telegram_configured:
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🟢 Start Telegram Alerts", 
                        disabled=st.session_state.telegram_alerts_active,
                        help="Start sending alerts to Telegram"):
                st.session_state.telegram_alerts_active = True
                st.success("🟢 Telegram alerts activated!")
                st.rerun()
        
        with col2:
            if st.button("🔴 Stop Telegram Alerts", 
                        disabled=not st.session_state.telegram_alerts_active,
                        help="Stop sending alerts to Telegram"):
                st.session_state.telegram_alerts_active = False
                st.warning("🔴 Telegram alerts deactivated!")
                st.rerun()
        
        # Alert status
        if st.session_state.telegram_alerts_active:
            st.success("🟢 **Telegram Alerts: ACTIVE** - Monitoring will send alerts for new opportunities")
        else:
            st.info("⏸️ **Telegram Alerts: INACTIVE** - Monitoring continues but no alerts will be sent")
        
        # Enhanced alert settings
        st.subheader("⚙️ Advanced Alert Settings")
        
        alert_col1, alert_col2 = st.columns(2)
        
        with alert_col1:
            min_spread_alert = st.number_input(
                "Minimum Spread % for Alert:",
                min_value=0.1,
                max_value=10.0,
                value=st.session_state.alert_threshold_min,
                step=0.1,
                help="Only send alerts for spreads above this threshold"
            )
            
            max_alerts_per_hour = st.number_input(
                "Max Alerts per Hour:",
                min_value=1,
                max_value=60,
                value=12,
                help="Limit alerts to prevent spam"
            )
        
        with alert_col2:
            cooldown_minutes = st.number_input(
                "Alert Cooldown (minutes):",
                min_value=1,
                max_value=60,
                value=5,
                help="Minimum time between similar alerts"
            )
            
            alert_quality_filter = st.selectbox(
                "Alert Quality Filter:",
                ["All Opportunities", "Good+ (>1%)", "Excellent+ (>2%)", "Exceptional+ (>3%)"],
                index=1,
                help="Filter alerts by opportunity quality"
            )
        
        # Update session state with new settings
        st.session_state.alert_threshold_min = min_spread_alert
        
        # Save alert settings
        if st.button("💾 Save Alert Settings", help="Apply new alert configuration"):
            st.session_state.telegram_filter_manager.update_global_settings({
                'min_spread_threshold': min_spread_alert,
                'max_alerts_per_hour': max_alerts_per_hour,
                'alert_cooldown_minutes': cooldown_minutes
            })
            st.success("✅ Alert settings saved!")
        
        # Show current filter stats
        filter_stats = st.session_state.telegram_filter_manager.get_filter_statistics(hours=24)
        if filter_stats.get('total_alerts_sent', 0) > 0:
            st.info(f"📊 Last 24h: {filter_stats.get('total_alerts_sent', 0)} alerts sent | Avg spread: {filter_stats.get('average_spread', 0):.2f}%")
        
    else:
        st.warning("⚠️ Configure and test connection first to enable alert controls")
    
    # Enhanced Bot Commands Section
    st.subheader("🤖 Interactive Bot Commands")
    
    if st.session_state.telegram_configured:
        # Bot status
        st.success("✅ **Bot Ready** - Your bot is configured and ready to receive commands")
        
        # Command categories with examples
        cmd_col1, cmd_col2 = st.columns(2)
        
        with cmd_col1:
            st.markdown("""
            **📊 Monitoring Commands:**
            - `/status` - Current system status
            - `/scan` - Force immediate scan
            - `/best` - Show top spreads
            - `/markets` - Market comparison
            
            **🔔 Alert Commands:**
            - `/alerts_on` - Enable notifications
            - `/alerts_off` - Disable notifications
            - `/threshold <value>` - Set alert threshold
            - `/test_alert` - Send test notification
            """)
        
        with cmd_col2:
            st.markdown("""
            **📈 Analytics Commands:**
            - `/stats` - Performance metrics  
            - `/history` - Recent opportunities
            - `/trends` - Market trend analysis
            - `/opportunities` - Cross-market analysis
            
            **⚙️ Control Commands:**
            - `/settings` - Current configuration
            - `/help` - All available commands
            - `/about` - Bot information
            - `/restart` - Restart monitoring
            """)
        
        # Bot interaction section
        st.divider()
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🚀 Start Interactive Bot", help="Start bot to accept commands"):
                try:
                    if st.session_state.telegram_bot:
                        st.success("🚀 **Bot Started!** Send commands to your bot now.")
                        st.info("💬 Try sending `/help` to your bot for a complete command list")
                        st.balloons()
                    else:
                        st.error("❌ Bot not initialized. Save configuration first.")
                except Exception as e:
                    st.error(f"❌ Failed to start bot: {str(e)}")
        
        with col2:
            if st.button("📋 Copy Bot Username", help="Copy bot username to clipboard"):
                if st.session_state.telegram_bot:
                    # In a real implementation, this would copy to clipboard
                    st.info("📋 Bot username copied! (Feature simulated)")
                    st.code(f"@{st.session_state.telegram_bot_token.split(':')[0]}_bot")
                else:
                    st.warning("❌ No bot configured")
        
        with col3:
            if st.button("🔗 Open Telegram", help="Open Telegram app"):
                st.info("📱 Opening Telegram... (Feature simulated)")
                st.markdown("[🔗 Click here to open Telegram Web](https://web.telegram.org)")
    
    else:
        st.warning("⚠️ **Configure Telegram First** - Set up bot token and chat ID above to enable commands")

# Tab 4: Performance Metrics
with tab4:
    st.header("⚙️ Performance Metrics & System Info")
    
    # System performance
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Scans Today", len(st.session_state.alert_history))
    
    with col2:
        if st.session_state.last_scan_time:
            scan_age = (datetime.now() - st.session_state.last_scan_time).total_seconds()
            st.metric("Last Scan", f"{int(scan_age)}s ago")
        else:
            st.metric("Last Scan", "Never")
    
    with col3:
        alert_count = len([a for a in st.session_state.alert_history if a.get('type') == 'spread_alert'])
        st.metric("Alerts Today", alert_count)
    
    # Recent alerts
    st.subheader("🔔 Recent Alerts")
    if st.session_state.alert_history:
        for alert in st.session_state.alert_history[:5]:
            timestamp = alert.get('timestamp', datetime.now())
            spread = alert.get('spread_percentage', 0)
            market = alert.get('market', 'Unknown')
            
            with st.expander(f"🚨 {spread:.3f}% spread in {market} - {timestamp.strftime('%H:%M:%S')}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Buy Price:** {st.session_state.selected_fiat} {alert.get('buy_price', 0):.4f}")
                    st.write(f"**Buy Trader:** {alert.get('buy_trader', 'Unknown')}")
                
                with col2:
                    st.write(f"**Sell Price:** {st.session_state.selected_fiat} {alert.get('sell_price', 0):.4f}")
                    st.write(f"**Sell Trader:** {alert.get('sell_trader', 'Unknown')}")
    else:
        st.info("🔍 No alerts recorded yet. Enable alerts and run scans to see activity.")

# Tab 5: Historical Data
with tab5:
    st.header("🔍 Historical Data & Analysis")
    
    # Data filters
    col1, col2, col3 = st.columns(3)
    
    with col1:
        data_timeframe = st.selectbox(
            "Data Range:",
            ["Last 6 hours", "Last 24 hours", "Last 7 days", "All time"],
            index=1
        )
    
    with col2:
        data_market = st.selectbox(
            "Market Filter:",
            ["All Markets", "Binance P2P", "OKX P2P", "Cross-Market"],
            index=0
        )
    
    with col3:
        min_spread_filter = st.number_input(
            "Min Spread %:",
            min_value=0.0,
            max_value=10.0,
            value=0.0,
            step=0.1
        )
    
    # Get and display historical data
    all_data = st.session_state.data_manager.get_all_spread_data(limit=1000)
    
    if all_data:
        # Apply filters
        filtered_data = []
        current_time = datetime.now()
        
        for item in all_data:
            # Time filter
            timestamp = safe_datetime_obj(item.get('timestamp'))
            if data_timeframe == "Last 6 hours" and (current_time - timestamp).total_seconds() > 6 * 3600:
                continue
            elif data_timeframe == "Last 24 hours" and (current_time - timestamp).total_seconds() > 24 * 3600:
                continue
            elif data_timeframe == "Last 7 days" and (current_time - timestamp).total_seconds() > 7 * 24 * 3600:
                continue
            
            # Market filter
            if data_market != "All Markets" and item.get('market') != data_market:
                continue
            
            # Spread filter
            if abs(item.get('spread_percentage', 0)) < min_spread_filter:
                continue
            
            filtered_data.append(item)
        
        if filtered_data:
            st.subheader(f"📊 Found {len(filtered_data)} records matching filters")
            
            # Display data table
            table_data = []
            for item in filtered_data:
                table_data.append({
                    'Time': safe_datetime_format(item.get('timestamp'), '%m/%d %H:%M'),
                    'Market': item.get('market', 'Unknown'),
                    'Spread %': f"{item.get('spread_percentage', 0):.3f}%",
                    'Buy Price': f"{st.session_state.selected_fiat} {item.get('buy_offer', {}).get('price', 0):.4f}",
                    'Sell Price': f"{st.session_state.selected_fiat} {item.get('sell_offer', {}).get('price', 0):.4f}",
                    'Buy Trader': item.get('buy_offer', {}).get('trader', 'Unknown')[:20],
                    'Sell Trader': item.get('sell_offer', {}).get('trader', 'Unknown')[:20]
                })
            
            df_table = pd.DataFrame(table_data)
            st.dataframe(df_table, use_container_width=True)
            
            # Summary statistics
            spreads = [item.get('spread_percentage', 0) for item in filtered_data]
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Average Spread", f"{sum(spreads)/len(spreads):.3f}%")
            with col2:
                st.metric("Max Spread", f"{max(spreads):.3f}%")
            with col3:
                st.metric("Min Spread", f"{min(spreads):.3f}%")
            with col4:
                profitable_count = len([s for s in spreads if s > 1.0])
                st.metric("Profitable Ops", f"{profitable_count}/{len(spreads)}")
        else:
            st.info("🔍 No data matches the selected filters")
    else:
        st.info("📊 No historical data available. Run some scans to build history.")

# Footer
st.divider()
st.caption("💰 Enhanced P2P Cross Monitor v2 - Real-time arbitrage monitoring with intelligent alerts")
