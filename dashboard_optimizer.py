from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
import statistics

class DashboardOptimizer:
    """Dashboard optimization for displaying only the best spreads and key metrics"""
    
    def __init__(self):
        self.cache = {}
        self.cache_timeout = 30  # seconds
        
    def get_optimized_dashboard_data(self, binance_data: List[Dict], okx_data: List[Dict], 
                                   cross_market_data: List[Dict]) -> Dict[str, Any]:
        """Get optimized data for dashboard display focusing on best opportunities"""
        try:
            current_time = datetime.now()
            cache_key = "dashboard_data"
            
            # Check cache first
            if self._is_cache_valid(cache_key):
                return self.cache[cache_key]['data']
            
            dashboard_data = {
                'timestamp': current_time.isoformat(),
                'markets': {
                    'binance_p2p': self._process_market_data(binance_data, 'Binance P2P'),
                    'okx_p2p': self._process_market_data(okx_data, 'OKX P2P')
                },
                'cross_market': self._process_cross_market_data(cross_market_data),
                'summary': self._generate_summary_metrics(binance_data, okx_data, cross_market_data),
                'recommendations': self._generate_recommendations(binance_data, okx_data, cross_market_data)
            }
            
            # Cache the result
            self.cache[cache_key] = {
                'data': dashboard_data,
                'timestamp': current_time
            }
            
            return dashboard_data
            
        except Exception as e:
            print(f"Error getting optimized dashboard data: {e}")
            return self._get_empty_dashboard_data()
    
    def _process_market_data(self, market_data: List[Dict], market_name: str) -> Dict[str, Any]:
        """Process market data to extract the best spread and key information"""
        try:
            if not market_data:
                return {
                    'available': False,
                    'message': f'No {market_name} data available',
                    'last_update': None
                }
            
            # Get the latest (best) spread
            latest = market_data[0]
            spread_percentage = latest.get('spread_percentage', 0)
            
            # Extract offer details
            buy_offer = latest.get('buy_offer', {})
            sell_offer = latest.get('sell_offer', {})
            
            # Calculate additional metrics
            profit_per_unit = sell_offer.get('price', 0) - buy_offer.get('price', 0)
            
            # Determine quality and urgency
            quality_rating = self._get_quality_rating(abs(spread_percentage))
            urgency_level = self._get_urgency_level(abs(spread_percentage))
            
            return {
                'available': True,
                'market_name': market_name,
                'spread_percentage': round(spread_percentage, 4),
                'spread_abs': round(abs(spread_percentage), 4),
                'quality_rating': quality_rating,
                'urgency_level': urgency_level,
                'profit_per_unit': round(profit_per_unit, 4),
                'buy_offer': {
                    'price': buy_offer.get('price', 0),
                    'trader': buy_offer.get('trader', 'Unknown'),
                    'quantity': buy_offer.get('quantity', 0),
                    'min_amount': buy_offer.get('min_amount', 0),
                    'max_amount': buy_offer.get('max_amount', 0),
                    'url': self._generate_market_url(market_name, 'buy', latest.get('asset', 'USDT'), latest.get('fiat', 'PEN'))
                },
                'sell_offer': {
                    'price': sell_offer.get('price', 0),
                    'trader': sell_offer.get('trader', 'Unknown'),
                    'quantity': sell_offer.get('quantity', 0),
                    'min_amount': sell_offer.get('min_amount', 0),
                    'max_amount': sell_offer.get('max_amount', 0),
                    'url': self._generate_market_url(market_name, 'sell', latest.get('asset', 'USDT'), latest.get('fiat', 'PEN'))
                },
                'metadata': {
                    'asset': latest.get('asset', 'USDT'),
                    'fiat': latest.get('fiat', 'PEN'),
                    'pair': latest.get('pair', 'USDT/PEN'),
                    'timestamp': latest.get('timestamp', ''),
                    'last_update': self._format_time_ago(latest.get('timestamp', ''))
                },
                'trading_analysis': self._analyze_trading_potential(latest)
            }
            
        except Exception as e:
            print(f"Error processing market data for {market_name}: {e}")
            return {
                'available': False,
                'error': str(e),
                'market_name': market_name
            }
    
    def _process_cross_market_data(self, cross_market_data: List[Dict]) -> Dict[str, Any]:
        """Process cross-market arbitrage opportunities"""
        try:
            if not cross_market_data:
                return {
                    'available': False,
                    'message': 'No cross-market opportunities detected',
                    'opportunities': []
                }
            
            # Get top 3 opportunities
            top_opportunities = sorted(
                cross_market_data,
                key=lambda x: x.get('profit_percentage', 0),
                reverse=True
            )[:3]
            
            processed_opportunities = []
            
            for opp in top_opportunities:
                processed_opp = {
                    'profit_percentage': round(opp.get('profit_percentage', 0), 4),
                    'net_profit_percentage': round(opp.get('net_profit_percentage', 0), 4),
                    'buy_exchange': opp.get('buy_exchange', 'Unknown'),
                    'sell_exchange': opp.get('sell_exchange', 'Unknown'),
                    'buy_price': opp.get('buy_price', 0),
                    'sell_price': opp.get('sell_price', 0),
                    'profit_per_unit': round(opp.get('sell_price', 0) - opp.get('buy_price', 0), 4),
                    'risk_level': opp.get('risk_level', 'Unknown'),
                    'execution_complexity': opp.get('execution_complexity', 'Unknown'),
                    'min_trade_amount': opp.get('min_trade_amount', 0),
                    'max_trade_amount': opp.get('max_trade_amount', 0),
                    'quality_rating': self._get_quality_rating(abs(opp.get('profit_percentage', 0))),
                    'timestamp': opp.get('timestamp', ''),
                    'last_update': self._format_time_ago(opp.get('timestamp', ''))
                }
                
                processed_opportunities.append(processed_opp)
            
            return {
                'available': True,
                'total_opportunities': len(cross_market_data),
                'showing_top': len(processed_opportunities),
                'opportunities': processed_opportunities,
                'best_profit': max([opp.get('profit_percentage', 0) for opp in cross_market_data]) if cross_market_data else 0
            }
            
        except Exception as e:
            print(f"Error processing cross-market data: {e}")
            return {
                'available': False,
                'error': str(e),
                'opportunities': []
            }
    
    def _generate_summary_metrics(self, binance_data: List[Dict], okx_data: List[Dict], 
                                cross_market_data: List[Dict]) -> Dict[str, Any]:
        """Generate summary metrics for the dashboard"""
        try:
            summary = {
                'total_markets_active': 0,
                'best_spread_overall': 0,
                'best_market': 'None',
                'cross_market_potential': False,
                'total_opportunities': 0,
                'quality_breakdown': {
                    'excellent': 0,
                    'good': 0,
                    'fair': 0,
                    'poor': 0
                },
                'activity_level': 'Low',
                'last_update': datetime.now().strftime('%H:%M:%S')
            }
            
            spreads = []
            markets_active = []
            
            # Process Binance data
            if binance_data:
                markets_active.append('Binance P2P')
                binance_spread = abs(binance_data[0].get('spread_percentage', 0))
                spreads.append(('Binance P2P', binance_spread))
            
            # Process OKX data
            if okx_data:
                markets_active.append('OKX P2P')
                okx_spread = abs(okx_data[0].get('spread_percentage', 0))
                spreads.append(('OKX P2P', okx_spread))
            
            summary['total_markets_active'] = len(markets_active)
            
            # Find best spread
            if spreads:
                best_market, best_spread = max(spreads, key=lambda x: x[1])
                summary['best_spread_overall'] = round(best_spread, 4)
                summary['best_market'] = best_market
            
            # Cross-market analysis
            if cross_market_data:
                summary['cross_market_potential'] = True
                summary['total_opportunities'] += len(cross_market_data)
            
            # Calculate total opportunities
            summary['total_opportunities'] += len(binance_data) + len(okx_data)
            
            # Quality breakdown
            all_spreads = [s[1] for s in spreads] + [abs(d.get('profit_percentage', 0)) for d in cross_market_data]
            
            for spread in all_spreads:
                if spread >= 2.0:
                    summary['quality_breakdown']['excellent'] += 1
                elif spread >= 1.0:
                    summary['quality_breakdown']['good'] += 1
                elif spread >= 0.5:
                    summary['quality_breakdown']['fair'] += 1
                else:
                    summary['quality_breakdown']['poor'] += 1
            
            # Activity level
            total_opps = summary['total_opportunities']
            if total_opps >= 10:
                summary['activity_level'] = 'Very High'
            elif total_opps >= 5:
                summary['activity_level'] = 'High'
            elif total_opps >= 2:
                summary['activity_level'] = 'Moderate'
            else:
                summary['activity_level'] = 'Low'
            
            return summary
            
        except Exception as e:
            print(f"Error generating summary metrics: {e}")
            return {
                'total_markets_active': 0,
                'best_spread_overall': 0,
                'error': str(e)
            }
    
    def _generate_recommendations(self, binance_data: List[Dict], okx_data: List[Dict], 
                                cross_market_data: List[Dict]) -> List[str]:
        """Generate trading recommendations based on current market conditions"""
        recommendations = []
        
        try:
            # Analyze Binance opportunities
            if binance_data:
                binance_spread = abs(binance_data[0].get('spread_percentage', 0))
                if binance_spread >= 2.0:
                    recommendations.append(f"🔥 Binance P2P: Excellent {binance_spread:.2f}% spread - High priority opportunity!")
                elif binance_spread >= 1.0:
                    recommendations.append(f"⭐ Binance P2P: Good {binance_spread:.2f}% spread - Worth considering")
                elif binance_spread >= 0.5:
                    recommendations.append(f"📊 Binance P2P: Fair {binance_spread:.2f}% spread - Monitor for improvement")
            
            # Analyze OKX opportunities
            if okx_data:
                okx_spread = abs(okx_data[0].get('spread_percentage', 0))
                if okx_spread >= 2.0:
                    recommendations.append(f"🔥 OKX P2P: Excellent {okx_spread:.2f}% spread - High priority opportunity!")
                elif okx_spread >= 1.0:
                    recommendations.append(f"⭐ OKX P2P: Good {okx_spread:.2f}% spread - Worth considering")
                elif okx_spread >= 0.5:
                    recommendations.append(f"📊 OKX P2P: Fair {okx_spread:.2f}% spread - Monitor for improvement")
            
            # Analyze cross-market opportunities
            if cross_market_data:
                best_cross = max(cross_market_data, key=lambda x: x.get('profit_percentage', 0))
                profit = best_cross.get('profit_percentage', 0)
                
                if profit >= 1.5:
                    recommendations.append(f"🚀 Cross-Market: {profit:.2f}% arbitrage opportunity - Execute immediately!")
                elif profit >= 1.0:
                    recommendations.append(f"💰 Cross-Market: {profit:.2f}% arbitrage potential - Good opportunity")
                elif profit >= 0.5:
                    recommendations.append(f"🔍 Cross-Market: {profit:.2f}% arbitrage detected - Monitor closely")
            
            # Market comparison recommendations
            if binance_data and okx_data:
                binance_spread = abs(binance_data[0].get('spread_percentage', 0))
                okx_spread = abs(okx_data[0].get('spread_percentage', 0))
                
                if binance_spread > okx_spread * 1.2:
                    recommendations.append(f"🎯 Focus Strategy: Binance P2P showing {((binance_spread/okx_spread-1)*100):.0f}% better spreads")
                elif okx_spread > binance_spread * 1.2:
                    recommendations.append(f"🎯 Focus Strategy: OKX P2P showing {((okx_spread/binance_spread-1)*100):.0f}% better spreads")
                else:
                    recommendations.append("⚖️ Balanced Market: Both exchanges showing similar opportunities")
            
            # General recommendations
            if not recommendations:
                recommendations.append("📊 Market Status: Continue monitoring for emerging opportunities")
                recommendations.append("🔄 Suggestion: Run a fresh scan to update market data")
            
            # Limit recommendations to top 5
            return recommendations[:5]
            
        except Exception as e:
            print(f"Error generating recommendations: {e}")
            return [f"⚠️ Error generating recommendations: {str(e)}"]
    
    def _get_quality_rating(self, spread_percentage: float) -> Dict[str, Any]:
        """Get quality rating for a spread percentage"""
        if spread_percentage >= 3.0:
            return {'level': 'Exceptional', 'emoji': '🔥', 'color': 'red', 'score': 5}
        elif spread_percentage >= 2.0:
            return {'level': 'Excellent', 'emoji': '⭐', 'color': 'green', 'score': 4}
        elif spread_percentage >= 1.0:
            return {'level': 'Good', 'emoji': '📈', 'color': 'blue', 'score': 3}
        elif spread_percentage >= 0.5:
            return {'level': 'Fair', 'emoji': '📊', 'color': 'orange', 'score': 2}
        else:
            return {'level': 'Poor', 'emoji': '📉', 'color': 'gray', 'score': 1}
    
    def _get_urgency_level(self, spread_percentage: float) -> Dict[str, Any]:
        """Get urgency level for a spread percentage"""
        if spread_percentage >= 2.5:
            return {'level': 'Immediate', 'emoji': '🚨', 'color': 'red'}
        elif spread_percentage >= 1.5:
            return {'level': 'High', 'emoji': '⚡', 'color': 'orange'}
        elif spread_percentage >= 1.0:
            return {'level': 'Moderate', 'emoji': '🔔', 'color': 'yellow'}
        else:
            return {'level': 'Low', 'emoji': '📢', 'color': 'blue'}
    
    def _generate_market_url(self, market_name: str, action: str, asset: str, fiat: str) -> str:
        """Generate URL for market trading pages"""
        if 'Binance' in market_name:
            return f"https://p2p.binance.com/trade/{action.lower()}/{asset}?fiat={fiat}&payment=all"
        elif 'OKX' in market_name:
            action_param = action.lower()
            return f"https://www.okx.com/p2p/ads-merchant?t={action_param}&cryptoCurrency={asset}&fiatCurrency={fiat}"
        else:
            return "#"
    
    def _analyze_trading_potential(self, spread_data: Dict) -> Dict[str, Any]:
        """Analyze trading potential for a spread opportunity"""
        try:
            spread_pct = abs(spread_data.get('spread_percentage', 0))
            buy_offer = spread_data.get('buy_offer', {})
            sell_offer = spread_data.get('sell_offer', {})
            
            # Calculate potential profit ranges
            min_trade = max(buy_offer.get('min_amount', 0), sell_offer.get('min_amount', 0))
            max_trade = min(buy_offer.get('max_amount', 10000), sell_offer.get('max_amount', 10000))
            
            min_profit = (min_trade * spread_pct) / 100
            max_profit = (max_trade * spread_pct) / 100
            
            return {
                'min_trade_amount': min_trade,
                'max_trade_amount': max_trade,
                'min_profit_potential': round(min_profit, 2),
                'max_profit_potential': round(max_profit, 2),
                'profit_efficiency': round((spread_pct / 100) * 1000, 2),  # Profit per 1000 units
                'execution_feasibility': 'High' if min_trade <= 500 and max_trade >= 1000 else 'Medium' if min_trade <= 1000 else 'Low'
            }
            
        except Exception as e:
            return {
                'error': str(e),
                'execution_feasibility': 'Unknown'
            }
    
    def _format_time_ago(self, timestamp_str: str) -> str:
        """Format timestamp as 'time ago' string"""
        try:
            if not timestamp_str:
                return "Unknown"
            
            timestamp = datetime.fromisoformat(timestamp_str)
            now = datetime.now()
            diff = now - timestamp
            
            if diff.total_seconds() < 60:
                return f"{int(diff.total_seconds())}s ago"
            elif diff.total_seconds() < 3600:
                return f"{int(diff.total_seconds() // 60)}m ago"
            elif diff.total_seconds() < 86400:
                return f"{int(diff.total_seconds() // 3600)}h ago"
            else:
                return timestamp.strftime('%m/%d %H:%M')
                
        except Exception:
            return "Unknown"
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cache is still valid"""
        if cache_key not in self.cache:
            return False
        
        cache_time = self.cache[cache_key]['timestamp']
        current_time = datetime.now()
        
        return (current_time - cache_time).total_seconds() < self.cache_timeout
    
    def _get_empty_dashboard_data(self) -> Dict[str, Any]:
        """Get empty dashboard data structure"""
        return {
            'timestamp': datetime.now().isoformat(),
            'markets': {
                'binance_p2p': {'available': False, 'message': 'No data available'},
                'okx_p2p': {'available': False, 'message': 'No data available'}
            },
            'cross_market': {'available': False, 'opportunities': []},
            'summary': {
                'total_markets_active': 0,
                'best_spread_overall': 0,
                'best_market': 'None'
            },
            'recommendations': ['📊 No data available - run a market scan']
        }
    
    def clear_cache(self):
        """Clear all cached data"""
        self.cache.clear()
    
    def get_cache_status(self) -> Dict[str, Any]:
        """Get cache status information"""
        return {
            'cached_items': len(self.cache),
            'cache_timeout_seconds': self.cache_timeout,
            'cache_keys': list(self.cache.keys())
        }