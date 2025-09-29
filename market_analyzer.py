from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
import statistics

class MarketAnalyzer:
    """Advanced market analysis for P2P arbitrage opportunities"""
    
    def __init__(self):
        self.analysis_history = []
    
    def analyze_spot_premium(self, spot_price: float, binance_data: List[Dict], 
                           okx_data: List[Dict], asset: str, fiat: str) -> Optional[Dict]:
        """Analyze P2P premium/discount compared to spot price"""
        try:
            analysis = {
                'timestamp': datetime.now().isoformat(),
                'asset': asset,
                'fiat': fiat,
                'spot_price': spot_price,
                'premiums': {}
            }
            
            # Analyze Binance P2P premium
            if binance_data:
                latest_binance = binance_data[0]
                binance_avg = (latest_binance.get('buy_offer', {}).get('price', 0) + 
                              latest_binance.get('sell_offer', {}).get('price', 0)) / 2
                
                if binance_avg > 0:
                    binance_premium = ((binance_avg - spot_price) / spot_price) * 100
                    analysis['premiums']['binance_p2p'] = {
                        'avg_price': binance_avg,
                        'premium_percent': round(binance_premium, 3),
                        'status': self._get_premium_status(binance_premium)
                    }
            
            # Analyze OKX P2P premium
            if okx_data:
                latest_okx = okx_data[0]
                okx_avg = (latest_okx.get('buy_offer', {}).get('price', 0) + 
                          latest_okx.get('sell_offer', {}).get('price', 0)) / 2
                
                if okx_avg > 0:
                    okx_premium = ((okx_avg - spot_price) / spot_price) * 100
                    analysis['premiums']['okx_p2p'] = {
                        'avg_price': okx_avg,
                        'premium_percent': round(okx_premium, 3),
                        'status': self._get_premium_status(okx_premium)
                    }
            
            # Calculate relative comparison
            if 'binance_p2p' in analysis['premiums'] and 'okx_p2p' in analysis['premiums']:
                binance_premium = analysis['premiums']['binance_p2p']['premium_percent']
                okx_premium = analysis['premiums']['okx_p2p']['premium_percent']
                
                analysis['comparison'] = {
                    'difference': round(abs(binance_premium - okx_premium), 3),
                    'cheaper_exchange': 'Binance P2P' if binance_premium < okx_premium else 'OKX P2P',
                    'arbitrage_potential': abs(binance_premium - okx_premium) > 0.5
                }
            
            return analysis
            
        except Exception as e:
            print(f"Error analyzing spot premium: {e}")
            return None
    
    def _get_premium_status(self, premium_percent: float) -> str:
        """Get premium status description"""
        if premium_percent > 2.0:
            return "High Premium"
        elif premium_percent > 0.5:
            return "Moderate Premium"
        elif premium_percent > -0.5:
            return "Near Spot"
        elif premium_percent > -2.0:
            return "Moderate Discount"
        else:
            return "High Discount"
    
    def analyze_market_trends(self, spread_data: List[Dict], hours: int = 24) -> Dict[str, Any]:
        """Analyze market trends over specified timeframe"""
        try:
            if not spread_data:
                return {'error': 'No data available for analysis'}
            
            # Group data by market
            markets = {}
            for data in spread_data:
                market = data.get('market', 'Unknown')
                if market not in markets:
                    markets[market] = []
                markets[market].append(data)
            
            trend_analysis = {
                'timeframe_hours': hours,
                'analysis_timestamp': datetime.now().isoformat(),
                'market_trends': {}
            }
            
            for market, data_list in markets.items():
                spreads = [abs(d.get('spread_percentage', 0)) for d in data_list]
                timestamps = [d.get('timestamp', '') for d in data_list]
                
                if spreads:
                    market_analysis = {
                        'total_opportunities': len(data_list),
                        'average_spread': round(statistics.mean(spreads), 3),
                        'median_spread': round(statistics.median(spreads), 3),
                        'max_spread': round(max(spreads), 3),
                        'min_spread': round(min(spreads), 3),
                        'std_deviation': round(statistics.stdev(spreads) if len(spreads) > 1 else 0, 3),
                        'trend_direction': self._calculate_trend_direction(data_list),
                        'quality_distribution': self._analyze_spread_quality(spreads),
                        'activity_level': self._get_activity_level(len(data_list), hours)
                    }
                    
                    trend_analysis['market_trends'][market] = market_analysis
            
            # Overall market comparison
            if len(markets) > 1:
                trend_analysis['market_comparison'] = self._compare_markets(markets)
            
            return trend_analysis
            
        except Exception as e:
            return {'error': str(e)}
    
    def _calculate_trend_direction(self, data_list: List[Dict]) -> str:
        """Calculate trend direction for spreads"""
        try:
            if len(data_list) < 2:
                return "Insufficient Data"
            
            # Sort by timestamp
            sorted_data = sorted(data_list, key=lambda x: x.get('timestamp', ''))
            
            # Compare first half with second half
            midpoint = len(sorted_data) // 2
            first_half_avg = statistics.mean([abs(d.get('spread_percentage', 0)) 
                                            for d in sorted_data[:midpoint]])
            second_half_avg = statistics.mean([abs(d.get('spread_percentage', 0)) 
                                             for d in sorted_data[midpoint:]])
            
            diff = second_half_avg - first_half_avg
            
            if diff > 0.1:
                return "Increasing"
            elif diff < -0.1:
                return "Decreasing"
            else:
                return "Stable"
                
        except Exception:
            return "Unknown"
    
    def _analyze_spread_quality(self, spreads: List[float]) -> Dict[str, int]:
        """Analyze the quality distribution of spreads"""
        return {
            'excellent_3plus': len([s for s in spreads if s >= 3.0]),
            'very_good_2to3': len([s for s in spreads if 2.0 <= s < 3.0]),
            'good_1to2': len([s for s in spreads if 1.0 <= s < 2.0]),
            'fair_0.5to1': len([s for s in spreads if 0.5 <= s < 1.0]),
            'poor_below_0.5': len([s for s in spreads if s < 0.5])
        }
    
    def _get_activity_level(self, opportunity_count: int, hours: int) -> str:
        """Determine market activity level"""
        opportunities_per_hour = opportunity_count / hours if hours > 0 else 0
        
        if opportunities_per_hour >= 3:
            return "Very High"
        elif opportunities_per_hour >= 2:
            return "High"
        elif opportunities_per_hour >= 1:
            return "Moderate"
        elif opportunities_per_hour >= 0.5:
            return "Low"
        else:
            return "Very Low"
    
    def _compare_markets(self, markets: Dict[str, List[Dict]]) -> Dict[str, Any]:
        """Compare different markets"""
        try:
            comparison = {
                'market_rankings': {},
                'best_market_for_spreads': None,
                'most_active_market': None
            }
            
            market_scores = {}
            
            for market, data_list in markets.items():
                spreads = [abs(d.get('spread_percentage', 0)) for d in data_list]
                if spreads:
                    avg_spread = statistics.mean(spreads)
                    opportunity_count = len(data_list)
                    
                    # Calculate composite score (higher is better)
                    score = avg_spread * 0.7 + (opportunity_count / 10) * 0.3
                    
                    market_scores[market] = {
                        'score': round(score, 2),
                        'avg_spread': round(avg_spread, 3),
                        'opportunities': opportunity_count
                    }
            
            if market_scores:
                # Best overall market
                best_market = max(market_scores.keys(), key=lambda x: market_scores[x]['score'])
                comparison['best_market_for_spreads'] = best_market
                
                # Most active market
                most_active = max(market_scores.keys(), key=lambda x: market_scores[x]['opportunities'])
                comparison['most_active_market'] = most_active
                
                comparison['market_rankings'] = market_scores
            
            return comparison
            
        except Exception as e:
            return {'error': str(e)}
    
    def generate_trading_recommendations(self, analysis_data: Dict) -> List[str]:
        """Generate trading recommendations based on analysis"""
        recommendations = []
        
        try:
            if 'market_trends' not in analysis_data:
                return ["Insufficient data for recommendations"]
            
            for market, trend in analysis_data['market_trends'].items():
                avg_spread = trend.get('average_spread', 0)
                activity = trend.get('activity_level', 'Unknown')
                trend_direction = trend.get('trend_direction', 'Unknown')
                
                if avg_spread >= 2.0:
                    recommendations.append(f"🔥 {market}: Excellent opportunities with {avg_spread:.2f}% average spread")
                elif avg_spread >= 1.0:
                    recommendations.append(f"⭐ {market}: Good opportunities with {avg_spread:.2f}% average spread")
                
                if activity == "Very High":
                    recommendations.append(f"⚡ {market}: Very high activity - monitor closely for quick opportunities")
                elif activity == "High":
                    recommendations.append(f"📈 {market}: High activity - good for active trading")
                
                if trend_direction == "Increasing":
                    recommendations.append(f"📊 {market}: Spreads trending upward - increasing opportunity potential")
                elif trend_direction == "Decreasing":
                    recommendations.append(f"📉 {market}: Spreads trending downward - act quickly on current opportunities")
            
            if 'market_comparison' in analysis_data:
                best_market = analysis_data['market_comparison'].get('best_market_for_spreads')
                if best_market:
                    recommendations.append(f"🏆 Focus on {best_market} for best overall spread opportunities")
            
            if not recommendations:
                recommendations.append("📊 Monitor markets for emerging opportunities")
                
        except Exception as e:
            recommendations.append(f"Error generating recommendations: {str(e)}")
        
        return recommendations[:10]  # Limit to top 10 recommendations