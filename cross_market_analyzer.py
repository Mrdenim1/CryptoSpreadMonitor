from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any

class CrossMarketAnalyzer:
    """Cross-market arbitrage opportunity analyzer"""
    
    def __init__(self):
        self.min_profit_threshold = 0.3  # Minimum 0.3% profit to consider
        self.max_trade_amount_usd = 10000  # Maximum trade amount for risk management
    
    def analyze_cross_market_opportunities(self, binance_data: List[Dict], 
                                         okx_data: List[Dict], asset: str, fiat: str) -> List[Dict]:
        """Analyze cross-market arbitrage opportunities between Binance and OKX"""
        opportunities = []
        
        try:
            if not binance_data or not okx_data:
                return opportunities
            
            binance_latest = binance_data[0]
            okx_latest = okx_data[0]
            
            # Extract prices
            binance_buy = binance_latest.get('buy_offer', {}).get('price', 0)
            binance_sell = binance_latest.get('sell_offer', {}).get('price', 0)
            okx_buy = okx_latest.get('buy_offer', {}).get('price', 0)
            okx_sell = okx_latest.get('sell_offer', {}).get('price', 0)
            
            # Opportunity 1: Buy from Binance, Sell on OKX
            if binance_buy > 0 and okx_sell > 0:
                profit_1 = okx_sell - binance_buy
                profit_percentage_1 = (profit_1 / binance_buy) * 100
                
                if profit_percentage_1 > self.min_profit_threshold:
                    opportunity = self._create_opportunity(
                        buy_exchange='Binance P2P',
                        sell_exchange='OKX P2P',
                        buy_price=binance_buy,
                        sell_price=okx_sell,
                        profit_percentage=profit_percentage_1,
                        asset=asset,
                        fiat=fiat,
                        buy_offer=binance_latest.get('buy_offer', {}),
                        sell_offer=okx_latest.get('sell_offer', {})
                    )
                    opportunities.append(opportunity)
            
            # Opportunity 2: Buy from OKX, Sell on Binance
            if okx_buy > 0 and binance_sell > 0:
                profit_2 = binance_sell - okx_buy
                profit_percentage_2 = (profit_2 / okx_buy) * 100
                
                if profit_percentage_2 > self.min_profit_threshold:
                    opportunity = self._create_opportunity(
                        buy_exchange='OKX P2P',
                        sell_exchange='Binance P2P',
                        buy_price=okx_buy,
                        sell_price=binance_sell,
                        profit_percentage=profit_percentage_2,
                        asset=asset,
                        fiat=fiat,
                        buy_offer=okx_latest.get('buy_offer', {}),
                        sell_offer=binance_latest.get('sell_offer', {})
                    )
                    opportunities.append(opportunity)
            
            # Sort opportunities by profit percentage (highest first)
            opportunities.sort(key=lambda x: x['profit_percentage'], reverse=True)
            
        except Exception as e:
            print(f"Error analyzing cross-market opportunities: {e}")
        
        return opportunities
    
    def _create_opportunity(self, buy_exchange: str, sell_exchange: str,
                          buy_price: float, sell_price: float, profit_percentage: float,
                          asset: str, fiat: str, buy_offer: Dict, sell_offer: Dict) -> Dict:
        """Create a structured cross-market opportunity record"""
        
        # Calculate optimal trade amount
        max_trade_amount = min(
            buy_offer.get('max_amount', 1000),
            sell_offer.get('max_amount', 1000),
            self.max_trade_amount_usd
        )
        
        min_trade_amount = max(
            buy_offer.get('min_amount', 10),
            sell_offer.get('min_amount', 10)
        )
        
        # Calculate fees (estimated 0.1% per trade)
        estimated_fees_percent = 0.2  # 0.1% * 2 trades
        net_profit_percentage = profit_percentage - estimated_fees_percent
        
        opportunity = {
            'timestamp': datetime.now().isoformat(),
            'asset': asset,
            'fiat': fiat,
            'buy_exchange': buy_exchange,
            'sell_exchange': sell_exchange,
            'buy_price': round(buy_price, 4),
            'sell_price': round(sell_price, 4),
            'profit_per_unit': round(sell_price - buy_price, 4),
            'profit_percentage': round(profit_percentage, 4),
            'net_profit_percentage': round(net_profit_percentage, 4),
            'estimated_fees_percent': estimated_fees_percent,
            'min_trade_amount': min_trade_amount,
            'max_trade_amount': max_trade_amount,
            'risk_level': self._assess_risk_level(profit_percentage, min_trade_amount, max_trade_amount),
            'execution_complexity': self._assess_execution_complexity(buy_exchange, sell_exchange),
            'buy_trader': buy_offer.get('trader', 'Unknown'),
            'sell_trader': sell_offer.get('trader', 'Unknown'),
            'trade_analysis': self._generate_trade_analysis(
                profit_percentage, min_trade_amount, max_trade_amount, net_profit_percentage
            )
        }
        
        return opportunity
    
    def _assess_risk_level(self, profit_percentage: float, min_amount: float, max_amount: float) -> str:
        """Assess the risk level of the arbitrage opportunity"""
        if profit_percentage >= 2.0 and max_amount >= 1000:
            return "Low"
        elif profit_percentage >= 1.0 and max_amount >= 500:
            return "Medium"
        elif profit_percentage >= 0.5:
            return "High"
        else:
            return "Very High"
    
    def _assess_execution_complexity(self, buy_exchange: str, sell_exchange: str) -> str:
        """Assess the complexity of executing the arbitrage"""
        if buy_exchange != sell_exchange:
            return "High - Requires accounts on both platforms"
        else:
            return "Medium - Same platform arbitrage"
    
    def _generate_trade_analysis(self, profit_percent: float, min_amount: float, 
                               max_amount: float, net_profit_percent: float) -> Dict[str, Any]:
        """Generate detailed trade analysis"""
        analysis = {
            'profit_tier': self._get_profit_tier(profit_percent),
            'trade_size_category': self._get_trade_size_category(max_amount),
            'execution_recommendation': self._get_execution_recommendation(profit_percent, net_profit_percent),
            'estimated_execution_time': self._estimate_execution_time(profit_percent),
            'capital_efficiency': round((profit_percent / 100) * max_amount, 2)
        }
        
        return analysis
    
    def _get_profit_tier(self, profit_percent: float) -> str:
        """Categorize profit percentage"""
        if profit_percent >= 3.0:
            return "Excellent (3%+)"
        elif profit_percent >= 2.0:
            return "Very Good (2-3%)"
        elif profit_percent >= 1.0:
            return "Good (1-2%)"
        elif profit_percent >= 0.5:
            return "Fair (0.5-1%)"
        else:
            return "Poor (<0.5%)"
    
    def _get_trade_size_category(self, max_amount: float) -> str:
        """Categorize maximum trade size"""
        if max_amount >= 5000:
            return "Large Scale"
        elif max_amount >= 2000:
            return "Medium Scale"
        elif max_amount >= 500:
            return "Small Scale"
        else:
            return "Micro Scale"
    
    def _get_execution_recommendation(self, gross_profit: float, net_profit: float) -> str:
        """Provide execution recommendation"""
        if net_profit >= 1.5:
            return "Highly Recommended - Execute Immediately"
        elif net_profit >= 1.0:
            return "Recommended - Good Opportunity"
        elif net_profit >= 0.5:
            return "Consider - Monitor for Better Entry"
        else:
            return "Not Recommended - Profit Too Low"
    
    def _estimate_execution_time(self, profit_percent: float) -> str:
        """Estimate how long the opportunity might last"""
        if profit_percent >= 2.0:
            return "5-15 minutes (High visibility)"
        elif profit_percent >= 1.0:
            return "15-30 minutes (Moderate visibility)"
        else:
            return "30+ minutes (Lower visibility)"
    
    def analyze_historical_cross_market_performance(self, opportunities: List[Dict], 
                                                  days: int = 7) -> Dict[str, Any]:
        """Analyze historical cross-market arbitrage performance"""
        try:
            cutoff_time = datetime.now() - timedelta(days=days)
            
            # Filter recent opportunities
            recent_opportunities = [
                opp for opp in opportunities
                if datetime.fromisoformat(opp.get('timestamp', '')) >= cutoff_time
            ]
            
            if not recent_opportunities:
                return {'error': 'No recent cross-market data available'}
            
            # Calculate statistics
            profit_percentages = [opp.get('profit_percentage', 0) for opp in recent_opportunities]
            net_profits = [opp.get('net_profit_percentage', 0) for opp in recent_opportunities]
            
            # Direction analysis
            binance_to_okx = [opp for opp in recent_opportunities if opp.get('sell_exchange') == 'OKX P2P']
            okx_to_binance = [opp for opp in recent_opportunities if opp.get('sell_exchange') == 'Binance P2P']
            
            analysis = {
                'analysis_period_days': days,
                'total_opportunities': len(recent_opportunities),
                'average_gross_profit': round(sum(profit_percentages) / len(profit_percentages), 3),
                'average_net_profit': round(sum(net_profits) / len(net_profits), 3),
                'max_profit_opportunity': max(profit_percentages),
                'profitable_opportunities': len([p for p in net_profits if p > 0.5]),
                'direction_analysis': {
                    'binance_to_okx_count': len(binance_to_okx),
                    'okx_to_binance_count': len(okx_to_binance),
                    'dominant_direction': 'Binance→OKX' if len(binance_to_okx) > len(okx_to_binance) else 'OKX→Binance'
                },
                'risk_distribution': self._analyze_risk_distribution(recent_opportunities),
                'profit_quality': self._analyze_profit_quality(profit_percentages),
                'trend_analysis': self._analyze_opportunity_trends(recent_opportunities)
            }
            
            return analysis
            
        except Exception as e:
            return {'error': str(e)}
    
    def _analyze_risk_distribution(self, opportunities: List[Dict]) -> Dict[str, int]:
        """Analyze risk level distribution"""
        risk_levels = [opp.get('risk_level', 'Unknown') for opp in opportunities]
        return {
            'low_risk': risk_levels.count('Low'),
            'medium_risk': risk_levels.count('Medium'),
            'high_risk': risk_levels.count('High'),
            'very_high_risk': risk_levels.count('Very High')
        }
    
    def _analyze_profit_quality(self, profit_percentages: List[float]) -> Dict[str, int]:
        """Analyze profit quality distribution"""
        return {
            'excellent_3plus': len([p for p in profit_percentages if p >= 3.0]),
            'very_good_2to3': len([p for p in profit_percentages if 2.0 <= p < 3.0]),
            'good_1to2': len([p for p in profit_percentages if 1.0 <= p < 2.0]),
            'fair_0.5to1': len([p for p in profit_percentages if 0.5 <= p < 1.0]),
            'poor_below_0.5': len([p for p in profit_percentages if p < 0.5])
        }
    
    def _analyze_opportunity_trends(self, opportunities: List[Dict]) -> Dict[str, Any]:
        """Analyze trends in cross-market opportunities"""
        try:
            # Sort by timestamp
            sorted_opportunities = sorted(opportunities, key=lambda x: x.get('timestamp', ''))
            
            if len(sorted_opportunities) < 2:
                return {'trend': 'Insufficient data'}
            
            # Compare first half with second half
            midpoint = len(sorted_opportunities) // 2
            first_half = sorted_opportunities[:midpoint]
            second_half = sorted_opportunities[midpoint:]
            
            first_half_avg = sum([opp.get('profit_percentage', 0) for opp in first_half]) / len(first_half)
            second_half_avg = sum([opp.get('profit_percentage', 0) for opp in second_half]) / len(second_half)
            
            trend_direction = "Improving" if second_half_avg > first_half_avg else "Declining"
            trend_strength = abs(second_half_avg - first_half_avg)
            
            return {
                'trend_direction': trend_direction,
                'trend_strength': round(trend_strength, 3),
                'first_period_avg': round(first_half_avg, 3),
                'second_period_avg': round(second_half_avg, 3),
                'opportunity_frequency': len(sorted_opportunities) / (len(opportunities) / 24) if opportunities else 0  # per hour estimate
            }
            
        except Exception as e:
            return {'trend_error': str(e)}