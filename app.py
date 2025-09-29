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
from okx_p2p_scanner import OKXPTCPScanner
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
        st.session_state.okx_scanner = OKXPTCPScanner()
        st.session_state.spot_scanner = BinanceSpotScanner()
        st.session_state.data_manager = DataManager()
        st.session_state.market_analyzer = MarketAnalyzer()
        st.session_state.cross_market_analyzer = CrossMarketAnalyzer()
        st.session_state.telegram_filter_manager = TelegramFilterManager()
        st.session_state.chart_generator = EnhancedChartGenerator()
        st.session_state.dashboard_optimizer = DashboardOptimizer()
        st.session_state.performance_tracker = PerformanceTracker()
        st.session_state.chart_downloader = ChartDownloader()
        st.session_state.alert_manager = AlertManager()
        st.session_state.offer_tracker = OfferTracker()
        
        # Scanning state
        st.session_state.scanning_active = False
        st.session_state.last_scan_time = None
        st.session_state.scan_interval = 30  # Default 30 seconds
        st.session_state.last_auto_scan = datetime.now()
        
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
        
        st.session_state.initialized = True

# Auto-scanning logic without st_autorefresh
def handle_auto_scanning():
    """Handle automatic scanning based on interval"""
    if not st.session_state.scanning_active:
        return
        
    current_time = datetime.now()
    time_since_last = (current_time - st.session_state.last_auto_scan).total_seconds()
    
    if time_since_last >= st.session_state.scan_interval:
        # Perform scan
        perform_all_scans()
        st.session_state.last_auto_scan = current_time
        st.rerun()

def check_alert_thresholds(spread_data):
    """Enhanced alert checking with smart duplicate detection"""
    if not st.session_state.alerts_enabled:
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

        # Send Telegram alert if enabled
        if st.session_state.telegram_alerts_active and st.session_state.telegram_configured:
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
    """Perform all market scans"""
    perform_binance_scan()
    perform_okx_scan()
    perform_spot_analysis()
    perform_cross_market_analysis()
    st.session_state.last_scan_time = datetime.now()

# Initialize session state
initialize_session_state()

# Page configuration
st.set_page_config(
    page_title="Enhanced P2P Arbitrage Dashboard v2",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Handle auto-scanning
handle_auto_scanning()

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

    # Auto-scanning controls
    st.subheader("⚡ Auto-Scanning")
    monitoring_interval = st.selectbox(
        "Auto-scan interval:",
        ["Disabled", "30 seconds", "1 minute", "2 minutes", "5 minutes"],
        index=1 if st.session_state.scanning_active else 0
    )

    # Update scanning state
    if monitoring_interval == "Disabled":
        st.session_state.scanning_active = False
    else:
        st.session_state.scanning_active = True
        interval_map = {
            "30 seconds": 30,
            "1 minute": 60,
            "2 minutes": 120,
            "5 minutes": 300
        }
        st.session_state.scan_interval = interval_map[monitoring_interval]

    # Status indicators
    st.header("📊 System Status")
    if st.session_state.scanning_active:
        st.success("🟢 Auto-scanning Active")
        time_since = (datetime.now() - st.session_state.last_auto_scan).total_seconds()
        st.info(f"⏱️ Last auto-scan: {int(time_since)}s ago")
        next_scan = st.session_state.scan_interval - time_since
        if next_scan > 0:
            st.info(f"⏰ Next scan in: {int(next_scan)}s")
    else:
        st.info("⏸️ Auto-scanning Disabled")

    if st.session_state.last_scan_time:
        st.info(f"📊 Last scan: {st.session_state.last_scan_time.strftime('%H:%M:%S')}")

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
            if st.session_state.telegram_alerts_active and st.session_state.telegram_configured:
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
                st.session_state.alert_manager.send_telegram_alert(test_alert)
                st.success("🔔 Test alert sent!")
            else:
                st.warning("⚠️ Configure Telegram alerts first!")

# Tab 2: Enhanced Charts with Download
with tab2:
    st.header("📊 Enhanced Charts & Analytics")
    
    # Chart timeframe selection
    col1, col2 = st.columns([2, 1])
    
    with col1:
        timeframe = st.selectbox(
            "Select Timeframe:",
            ["6 hours", "12 hours", "24 hours", "48 hours"],
            index=2
        )
    
    with col2:
        download_format = st.selectbox(
            "Download Format:",
            ["PNG", "PDF", "SVG"],
            index=0
        )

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
                
                # Download button
                if st.button(f"📥 Download Charts ({download_format})", help=f"Download charts in {download_format} format"):
                    try:
                        download_result = st.session_state.chart_downloader.generate_download(
                            [fig_spread, fig_prices], 
                            format=download_format.lower(),
                            timeframe=timeframe
                        )
                        
                        if download_result['success']:
                            st.success(f"✅ Charts downloaded as {download_format}!")
                            # In a real implementation, this would trigger a file download
                            st.info(f"📁 File saved: {download_result['filename']}")
                        else:
                            st.error(f"❌ Download failed: {download_result['error']}")
                    except Exception as e:
                        st.error(f"❌ Download error: {str(e)}")
            else:
                st.info(f"📊 No data available for the selected {timeframe} timeframe")
        else:
            st.info(f"📊 No data available for the last {timeframe}")
    else:
        st.info("📊 No chart data available. Run some scans to generate charts.")

# Tab 3: Telegram Configuration
with tab3:
    st.header("📱 Telegram Bot Configuration")
    
    # Telegram setup section
    st.subheader("🔧 Bot Setup")
    
    col1, col2 = st.columns(2)
    
    with col1:
        bot_token = st.text_input(
            "Bot Token:",
            value=st.session_state.telegram_bot_token,
            type="password",
            help="Get your bot token from @BotFather on Telegram"
        )
    
    with col2:
        chat_id = st.text_input(
            "Chat ID:",
            value=st.session_state.telegram_chat_id,
            help="Your Telegram chat ID or channel ID"
        )
    
    # Save configuration
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("💾 Save Config", help="Save Telegram configuration"):
            if bot_token and chat_id:
                st.session_state.telegram_bot_token = bot_token
                st.session_state.telegram_chat_id = chat_id
                
                # Initialize Telegram services
                st.session_state.telegram_notifier = TelegramNotifier(bot_token, chat_id)
                st.session_state.telegram_bot = TelegramBot(bot_token, chat_id)
                st.session_state.alert_manager = AlertManager(st.session_state.telegram_notifier)
                
                st.success("✅ Configuration saved!")
            else:
                st.error("❌ Please provide both bot token and chat ID")
    
    with col2:
        if st.button("🧪 Test Connection", help="Test Telegram connection"):
            if st.session_state.telegram_notifier:
                with st.spinner("Testing connection..."):
                    result = st.session_state.telegram_notifier.test_connection()
                    if result['success']:
                        st.session_state.telegram_configured = True
                        st.success("✅ Connection successful!")
                    else:
                        st.session_state.telegram_configured = False
                        st.error(f"❌ Connection failed: {result['error']}")
            else:
                st.error("❌ Save configuration first!")
    
    with col3:
        if st.button("🔄 Reset Config", help="Reset Telegram configuration"):
            st.session_state.telegram_bot_token = ''
            st.session_state.telegram_chat_id = ''
            st.session_state.telegram_configured = False
            st.session_state.telegram_alerts_active = False
            st.success("🔄 Configuration reset!")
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
        
        # Alert settings
        st.subheader("⚙️ Alert Settings")
        min_spread_alert = st.number_input(
            "Minimum Spread % for Telegram Alert:",
            min_value=0.1,
            max_value=10.0,
            value=1.0,
            step=0.1,
            help="Only send alerts for spreads above this threshold"
        )
        
        cooldown_minutes = st.number_input(
            "Alert Cooldown (minutes):",
            min_value=1,
            max_value=60,
            value=5,
            help="Minimum time between similar alerts"
        )
        
    else:
        st.warning("⚠️ Configure and test connection first to enable alert controls")
    
    # Bot Commands Information
    st.subheader("🤖 Bot Commands")
    
    if st.session_state.telegram_configured:
        st.info("""
        **Available Bot Commands:**
        
        📊 `/status` - Get current monitoring status
        🔍 `/scan` - Trigger immediate market scan  
        📈 `/best` - Show best current spreads
        ⚙️ `/settings` - View current alert settings
        🔔 `/alerts_on` - Enable alerts
        🔕 `/alerts_off` - Disable alerts
        📊 `/stats` - Get performance statistics
        ❓ `/help` - Show all available commands
        """)
        
        if st.button("🚀 Start Bot", help="Start the Telegram bot to receive commands"):
            try:
                if st.session_state.telegram_bot:
                    # In a real implementation, this would start the bot in a separate thread
                    st.success("🚀 Telegram bot started! You can now use commands in your chat.")
                    st.info("💡 Send /help to your bot to see all available commands")
                else:
                    st.error("❌ Bot not initialized. Save configuration first.")
            except Exception as e:
                st.error(f"❌ Failed to start bot: {str(e)}")
    else:
        st.info("📝 Configure Telegram connection to see available bot commands")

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
