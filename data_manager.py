import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any

class DataManager:
    """Enhanced data manager for P2P spread data with persistent storage"""
    
    def __init__(self):
        self.spread_data_file = "spread_data.json"
        self.spot_analysis_file = "spot_analysis.json"
        self.cross_market_file = "cross_market_opportunities.json"
        self.spread_data = []
        self.spot_analysis_data = []
        self.cross_market_data = []
        
        self.load_all_data()
    
    def load_all_data(self):
        """Load all data from files"""
        self.spread_data = self.load_data_from_file(self.spread_data_file, [])
        self.spot_analysis_data = self.load_data_from_file(self.spot_analysis_file, [])
        self.cross_market_data = self.load_data_from_file(self.cross_market_file, [])
    
    def load_data_from_file(self, filename: str, default: Any) -> Any:
        """Load data from a specific file"""
        try:
            if os.path.exists(filename):
                with open(filename, 'r') as f:
                    return json.load(f)
            return default
        except Exception as e:
            print(f"Error loading {filename}: {e}")
            return default
    
    def save_data_to_file(self, data: Any, filename: str):
        """Save data to a specific file"""
        try:
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            print(f"Error saving {filename}: {e}")
    
    def add_spread_data(self, spread_data: Dict):
        """Add new spread data"""
        try:
            spread_data['timestamp'] = datetime.now().isoformat()
            self.spread_data.append(spread_data)
            
            # Keep only last 1000 records per market to manage storage
            self.cleanup_old_data(self.spread_data, max_records=1000)
            
            self.save_data_to_file(self.spread_data, self.spread_data_file)
        except Exception as e:
            print(f"Error adding spread data: {e}")
    
    def add_spot_analysis(self, spot_analysis: Dict):
        """Add spot market analysis data"""
        try:
            spot_analysis['timestamp'] = datetime.now().isoformat()
            self.spot_analysis_data.append(spot_analysis)
            
            self.cleanup_old_data(self.spot_analysis_data, max_records=500)
            self.save_data_to_file(self.spot_analysis_data, self.spot_analysis_file)
        except Exception as e:
            print(f"Error adding spot analysis: {e}")
    
    def add_cross_market_opportunity(self, opportunity: Dict):
        """Add cross-market arbitrage opportunity"""
        try:
            opportunity['timestamp'] = datetime.now().isoformat()
            self.cross_market_data.append(opportunity)
            
            self.cleanup_old_data(self.cross_market_data, max_records=200)
            self.save_data_to_file(self.cross_market_data, self.cross_market_file)
        except Exception as e:
            print(f"Error adding cross-market opportunity: {e}")
    
    def cleanup_old_data(self, data_list: List, max_records: int = 1000):
        """Remove old records to keep storage manageable"""
        if len(data_list) > max_records:
            # Keep the most recent records
            data_list[:] = data_list[-max_records:]
    
    def get_latest_spreads_by_market(self, market: str, limit: int = 10) -> List[Dict]:
        """Get latest spread data for a specific market"""
        try:
            market_data = [
                data for data in self.spread_data 
                if data.get('market') == market
            ]
            
            # Sort by timestamp (most recent first)
            market_data.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            
            return market_data[:limit]
        except Exception as e:
            print(f"Error getting market data: {e}")
            return []
    
    def get_spreads_by_timeframe(self, hours: int = 24, market: Optional[str] = None) -> List[Dict]:
        """Get spread data for a specific timeframe"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            filtered_data = []
            for data in self.spread_data:
                try:
                    data_time = datetime.fromisoformat(data.get('timestamp', ''))
                    if data_time >= cutoff_time:
                        if market is None or data.get('market') == market:
                            filtered_data.append(data)
                except:
                    continue
            
            # Sort by timestamp
            filtered_data.sort(key=lambda x: x.get('timestamp', ''))
            
            return filtered_data
        except Exception as e:
            print(f"Error getting timeframe data: {e}")
            return []
    
    def get_latest_cross_market_opportunities(self, limit: int = 5) -> List[Dict]:
        """Get latest cross-market opportunities"""
        try:
            # Sort by timestamp (most recent first)
            sorted_data = sorted(
                self.cross_market_data,
                key=lambda x: x.get('timestamp', ''),
                reverse=True
            )
            
            return sorted_data[:limit]
        except Exception as e:
            print(f"Error getting cross-market opportunities: {e}")
            return []
    
    def get_all_spread_data(self, limit: int = 1000) -> List[Dict]:
        """Get all spread data with optional limit"""
        try:
            # Sort by timestamp (most recent first) and limit results
            sorted_data = sorted(
                self.spread_data,
                key=lambda x: x.get('timestamp', ''),
                reverse=True
            )
            
            return sorted_data[:limit]
        except Exception as e:
            print(f"Error getting all spread data: {e}")
            return []
    
    def get_market_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """Get comprehensive market statistics"""
        try:
            recent_data = self.get_spreads_by_timeframe(hours)
            
            if not recent_data:
                return {'error': 'No data available'}
            
            # Calculate statistics
            spreads = [abs(data.get('spread_percentage', 0)) for data in recent_data]
            markets = [data.get('market', 'Unknown') for data in recent_data]
            
            stats = {
                'timeframe_hours': hours,
                'total_opportunities': len(recent_data),
                'average_spread': sum(spreads) / len(spreads) if spreads else 0,
                'max_spread': max(spreads) if spreads else 0,
                'min_spread': min(spreads) if spreads else 0,
                'market_distribution': {}
            }
            
            # Market distribution
            for market in set(markets):
                stats['market_distribution'][market] = markets.count(market)
            
            # Quality breakdown
            excellent = len([s for s in spreads if s >= 2.0])
            good = len([s for s in spreads if 1.0 <= s < 2.0])
            fair = len([s for s in spreads if 0.5 <= s < 1.0])
            
            stats['quality_breakdown'] = {
                'excellent_2plus': excellent,
                'good_1to2': good,
                'fair_0.5to1': fair
            }
            
            return stats
        except Exception as e:
            return {'error': str(e)}
    
    def export_data_for_timeframe(self, hours: int = 24) -> Dict[str, Any]:
        """Export data for chart generation and downloads"""
        try:
            spread_data = self.get_spreads_by_timeframe(hours)
            cross_market_data = [
                opp for opp in self.cross_market_data
                if datetime.fromisoformat(opp.get('timestamp', '')) >= 
                   datetime.now() - timedelta(hours=hours)
            ]
            
            return {
                'timeframe_hours': hours,
                'spread_data': spread_data,
                'cross_market_data': cross_market_data,
                'export_timestamp': datetime.now().isoformat(),
                'total_spreads': len(spread_data),
                'total_cross_market': len(cross_market_data)
            }
        except Exception as e:
            return {'error': str(e)}
    
    def clear_old_data(self, days_old: int = 7) -> Dict[str, Any]:
        """Clear data older than specified days"""
        try:
            cutoff_time = datetime.now() - timedelta(days=days_old)
            
            original_spread_count = len(self.spread_data)
            original_spot_count = len(self.spot_analysis_data)
            original_cross_count = len(self.cross_market_data)
            
            # Filter out old data
            self.spread_data = [
                data for data in self.spread_data
                if datetime.fromisoformat(data.get('timestamp', '')) > cutoff_time
            ]
            
            self.spot_analysis_data = [
                data for data in self.spot_analysis_data
                if datetime.fromisoformat(data.get('timestamp', '')) > cutoff_time
            ]
            
            self.cross_market_data = [
                data for data in self.cross_market_data
                if datetime.fromisoformat(data.get('timestamp', '')) > cutoff_time
            ]
            
            # Save cleaned data
            self.save_data_to_file(self.spread_data, self.spread_data_file)
            self.save_data_to_file(self.spot_analysis_data, self.spot_analysis_file)
            self.save_data_to_file(self.cross_market_data, self.cross_market_file)
            
            return {
                'success': True,
                'removed_spreads': original_spread_count - len(self.spread_data),
                'removed_spot_analysis': original_spot_count - len(self.spot_analysis_data),
                'removed_cross_market': original_cross_count - len(self.cross_market_data),
                'days_cleaned': days_old
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}