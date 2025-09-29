import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import numpy as np

class EnhancedChartGenerator:
    """Advanced chart generation for P2P arbitrage data visualization"""
    
    def __init__(self):
        self.color_palette = {
            'binance': '#F3BA2F',
            'okx': '#0066FF',
            'positive': '#00D4AA',
            'negative': '#FF6B6B',
            'neutral': '#74788d',
            'background': '#1e1e2e',
            'text': '#cdd6f4'
        }
        
        self.chart_theme = {
            'layout': {
                'plot_bgcolor': 'rgba(0,0,0,0)',
                'paper_bgcolor': 'rgba(0,0,0,0)',
                'font': {'color': self.color_palette['text']},
                'title': {'font': {'size': 18, 'color': self.color_palette['text']}},
                'xaxis': {'gridcolor': 'rgba(255,255,255,0.1)'},
                'yaxis': {'gridcolor': 'rgba(255,255,255,0.1)'}
            }
        }
    
    def generate_spread_timeline_chart(self, spread_data: List[Dict], timeframe_hours: int = 24) -> go.Figure:
        """Generate spread timeline chart showing trends over time"""
        try:
            if not spread_data:
                return self._create_empty_chart("No spread data available")
            
            # Convert to DataFrame for easier processing
            df = pd.DataFrame(spread_data)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df['abs_spread'] = df['spread_percentage'].abs()
            
            # Create subplot figure
            fig = make_subplots(
                rows=2, cols=1,
                subplot_titles=('Spread Percentage Over Time', 'Trading Volume Indicators'),
                vertical_spacing=0.1,
                specs=[[{"secondary_y": False}], [{"secondary_y": True}]]
            )
            
            # Group by market for separate lines
            markets = df['market'].unique() if 'market' in df.columns else ['Unknown']
            
            for i, market in enumerate(markets):
                market_data = df[df['market'] == market] if 'market' in df.columns else df
                
                color = self.color_palette['binance'] if 'Binance' in market else self.color_palette['okx']
                
                # Main spread line
                fig.add_trace(
                    go.Scatter(
                        x=market_data['timestamp'],
                        y=market_data['spread_percentage'],
                        mode='lines+markers',
                        name=f'{market} Spread %',
                        line=dict(color=color, width=2),
                        marker=dict(size=4),
                        hovertemplate=f'<b>{market}</b><br>' +
                                    'Time: %{x}<br>' +
                                    'Spread: %{y:.3f}%<br>' +
                                    '<extra></extra>'
                    ),
                    row=1, col=1
                )
                
                # Volume indicators (simulated based on spread quality)
                volume_indicator = market_data['abs_spread'] * np.random.uniform(50, 200, len(market_data))
                
                fig.add_trace(
                    go.Bar(
                        x=market_data['timestamp'],
                        y=volume_indicator,
                        name=f'{market} Activity',
                        marker_color=color,
                        opacity=0.6,
                        showlegend=False
                    ),
                    row=2, col=1
                )
            
            # Add horizontal lines for reference
            fig.add_hline(y=2.0, line_dash="dash", line_color="green", 
                         annotation_text="Excellent (2%+)", row=1, col=1)
            fig.add_hline(y=1.0, line_dash="dash", line_color="orange", 
                         annotation_text="Good (1%+)", row=1, col=1)
            fig.add_hline(y=0.5, line_dash="dash", line_color="yellow", 
                         annotation_text="Fair (0.5%+)", row=1, col=1)
            
            # Update layout
            fig.update_layout(
                title=f"P2P Spread Analysis - Last {timeframe_hours} Hours",
                height=700,
                showlegend=True,
                **self.chart_theme['layout']
            )
            
            fig.update_xaxes(title_text="Time", row=1, col=1)
            fig.update_yaxes(title_text="Spread Percentage (%)", row=1, col=1)
            fig.update_xaxes(title_text="Time", row=2, col=1)
            fig.update_yaxes(title_text="Activity Level", row=2, col=1)
            
            return fig
            
        except Exception as e:
            print(f"Error generating spread timeline chart: {e}")
            return self._create_empty_chart(f"Chart generation error: {str(e)}")
    
    def generate_market_comparison_chart(self, binance_data: List[Dict], okx_data: List[Dict]) -> go.Figure:
        """Generate market comparison chart between Binance and OKX"""
        try:
            fig = go.Figure()
            
            # Process Binance data
            if binance_data:
                binance_spreads = [abs(d.get('spread_percentage', 0)) for d in binance_data[-20:]]
                binance_times = [d.get('timestamp', '') for d in binance_data[-20:]]
                
                fig.add_trace(go.Scatter(
                    x=binance_times,
                    y=binance_spreads,
                    mode='lines+markers',
                    name='Binance P2P',
                    line=dict(color=self.color_palette['binance'], width=3),
                    marker=dict(size=6, symbol='circle'),
                    fill='tonexty' if not okx_data else None,
                    fillcolor=f"rgba(243, 186, 47, 0.1)"
                ))
            
            # Process OKX data
            if okx_data:
                okx_spreads = [abs(d.get('spread_percentage', 0)) for d in okx_data[-20:]]
                okx_times = [d.get('timestamp', '') for d in okx_data[-20:]]
                
                fig.add_trace(go.Scatter(
                    x=okx_times,
                    y=okx_spreads,
                    mode='lines+markers',
                    name='OKX P2P',
                    line=dict(color=self.color_palette['okx'], width=3),
                    marker=dict(size=6, symbol='diamond'),
                    fill='tozeroy',
                    fillcolor=f"rgba(0, 102, 255, 0.1)"
                ))
            
            # Add performance zones
            fig.add_hrect(y0=2.0, y1=10, fillcolor="rgba(0, 255, 0, 0.1)", 
                         annotation_text="Excellent Zone", line_width=0)
            fig.add_hrect(y0=1.0, y1=2.0, fillcolor="rgba(255, 165, 0, 0.1)", 
                         annotation_text="Good Zone", line_width=0)
            fig.add_hrect(y0=0, y1=1.0, fillcolor="rgba(255, 255, 0, 0.1)", 
                         annotation_text="Fair Zone", line_width=0)
            
            fig.update_layout(
                title="📊 Market Performance Comparison - Binance vs OKX P2P",
                xaxis_title="Time",
                yaxis_title="Spread Percentage (%)",
                height=600,
                hovermode='x unified',
                **self.chart_theme['layout']
            )
            
            return fig
            
        except Exception as e:
            print(f"Error generating market comparison chart: {e}")
            return self._create_empty_chart(f"Comparison chart error: {str(e)}")
    
    def generate_profit_distribution_chart(self, spread_data: List[Dict]) -> go.Figure:
        """Generate profit distribution histogram"""
        try:
            if not spread_data:
                return self._create_empty_chart("No data for profit distribution")
            
            spreads = [abs(d.get('spread_percentage', 0)) for d in spread_data]
            
            fig = go.Figure()
            
            # Create histogram
            fig.add_trace(go.Histogram(
                x=spreads,
                nbinsx=20,
                name='Spread Distribution',
                marker_color=self.color_palette['positive'],
                opacity=0.7,
                hovertemplate='Spread Range: %{x}<br>Count: %{y}<extra></extra>'
            ))
            
            # Add statistical lines
            mean_spread = np.mean(spreads)
            median_spread = np.median(spreads)
            
            fig.add_vline(x=mean_spread, line_dash="dash", line_color="red", 
                         annotation_text=f"Mean: {mean_spread:.2f}%")
            fig.add_vline(x=median_spread, line_dash="dash", line_color="blue", 
                         annotation_text=f"Median: {median_spread:.2f}%")
            
            # Add quality zones
            fig.add_vrect(x0=0, x1=0.5, fillcolor="rgba(255, 0, 0, 0.1)", 
                         annotation_text="Poor", line_width=0)
            fig.add_vrect(x0=0.5, x1=1.0, fillcolor="rgba(255, 255, 0, 0.1)", 
                         annotation_text="Fair", line_width=0)
            fig.add_vrect(x0=1.0, x1=2.0, fillcolor="rgba(255, 165, 0, 0.1)", 
                         annotation_text="Good", line_width=0)
            fig.add_vrect(x0=2.0, x1=10, fillcolor="rgba(0, 255, 0, 0.1)", 
                         annotation_text="Excellent", line_width=0)
            
            fig.update_layout(
                title="📈 Profit Distribution Analysis",
                xaxis_title="Spread Percentage (%)",
                yaxis_title="Frequency",
                height=500,
                **self.chart_theme['layout']
            )
            
            return fig
            
        except Exception as e:
            print(f"Error generating profit distribution chart: {e}")
            return self._create_empty_chart(f"Distribution chart error: {str(e)}")
    
    def generate_cross_market_opportunities_chart(self, cross_market_data: List[Dict]) -> go.Figure:
        """Generate cross-market arbitrage opportunities chart"""
        try:
            if not cross_market_data:
                return self._create_empty_chart("No cross-market opportunities data")
            
            df = pd.DataFrame(cross_market_data)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            fig = go.Figure()
            
            # Create scatter plot with size based on profit percentage
            fig.add_trace(go.Scatter(
                x=df['buy_price'],
                y=df['sell_price'],
                mode='markers',
                marker=dict(
                    size=df['profit_percentage'] * 3,  # Scale marker size
                    color=df['profit_percentage'],
                    colorscale='Viridis',
                    showscale=True,
                    colorbar=dict(title="Profit %"),
                    sizemode='diameter',
                    sizemin=8,
                    line=dict(width=1, color='white')
                ),
                text=[f"Buy: {row['buy_exchange']}<br>Sell: {row['sell_exchange']}<br>Profit: {row['profit_percentage']:.2f}%" 
                     for _, row in df.iterrows()],
                hovertemplate='%{text}<br>Buy Price: %{x}<br>Sell Price: %{y}<extra></extra>',
                name='Cross-Market Opportunities'
            ))
            
            # Add diagonal line (break-even)
            min_price = min(df['buy_price'].min(), df['sell_price'].min())
            max_price = max(df['buy_price'].max(), df['sell_price'].max())
            
            fig.add_trace(go.Scatter(
                x=[min_price, max_price],
                y=[min_price, max_price],
                mode='lines',
                line=dict(dash='dash', color='red', width=2),
                name='Break-even Line',
                showlegend=True
            ))
            
            fig.update_layout(
                title="🔄 Cross-Market Arbitrage Opportunities",
                xaxis_title="Buy Price",
                yaxis_title="Sell Price",
                height=600,
                **self.chart_theme['layout']
            )
            
            return fig
            
        except Exception as e:
            print(f"Error generating cross-market chart: {e}")
            return self._create_empty_chart(f"Cross-market chart error: {str(e)}")
    
    def generate_performance_dashboard(self, market_stats: Dict[str, Any]) -> go.Figure:
        """Generate performance dashboard with key metrics"""
        try:
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=('Market Distribution', 'Quality Breakdown', 
                              'Hourly Activity', 'Profitability Trends'),
                specs=[[{"type": "pie"}, {"type": "bar"}],
                       [{"type": "scatter"}, {"type": "indicator"}]]
            )
            
            # Market Distribution Pie Chart
            if 'market_distribution' in market_stats:
                markets = list(market_stats['market_distribution'].keys())
                values = list(market_stats['market_distribution'].values())
                
                fig.add_trace(go.Pie(
                    labels=markets,
                    values=values,
                    name="Markets",
                    marker_colors=[self.color_palette['binance'], self.color_palette['okx']]
                ), row=1, col=1)
            
            # Quality Breakdown Bar Chart
            if 'quality_breakdown' in market_stats:
                quality_data = market_stats['quality_breakdown']
                
                fig.add_trace(go.Bar(
                    x=list(quality_data.keys()),
                    y=list(quality_data.values()),
                    name="Quality",
                    marker_color=[self.color_palette['positive'], 
                                self.color_palette['neutral'], 
                                self.color_palette['negative']]
                ), row=1, col=2)
            
            # Simulated hourly activity
            hours = list(range(24))
            activity = np.random.poisson(3, 24)  # Simulated activity data
            
            fig.add_trace(go.Scatter(
                x=hours,
                y=activity,
                mode='lines+markers',
                name="Activity",
                line=dict(color=self.color_palette['positive'], width=2)
            ), row=2, col=1)
            
            # Performance Indicator
            avg_spread = market_stats.get('average_spread', 0)
            
            fig.add_trace(go.Indicator(
                mode="gauge+number+delta",
                value=avg_spread,
                domain={'x': [0, 1], 'y': [0, 1]},
                title={'text': "Avg Spread %"},
                delta={'reference': 1.5},
                gauge={'axis': {'range': [None, 5]},
                      'bar': {'color': self.color_palette['positive']},
                      'steps': [{'range': [0, 1], 'color': "lightgray"},
                               {'range': [1, 3], 'color': "gray"}],
                      'threshold': {'line': {'color': "red", 'width': 4},
                                   'thickness': 0.75, 'value': 2}}
            ), row=2, col=2)
            
            fig.update_layout(
                title="📊 Performance Dashboard - Key Metrics Overview",
                height=800,
                showlegend=False,
                **self.chart_theme['layout']
            )
            
            return fig
            
        except Exception as e:
            print(f"Error generating performance dashboard: {e}")
            return self._create_empty_chart(f"Dashboard error: {str(e)}")
    
    def generate_real_time_monitor(self, latest_binance: Optional[Dict], 
                                 latest_okx: Optional[Dict]) -> go.Figure:
        """Generate real-time monitoring chart with current best spreads"""
        try:
            fig = go.Figure()
            
            markets = []
            spreads = []
            colors = []
            
            if latest_binance:
                markets.append('Binance P2P')
                spread = abs(latest_binance.get('spread_percentage', 0))
                spreads.append(spread)
                colors.append(self.color_palette['binance'])
            
            if latest_okx:
                markets.append('OKX P2P')
                spread = abs(latest_okx.get('spread_percentage', 0))
                spreads.append(spread)
                colors.append(self.color_palette['okx'])
            
            if not markets:
                return self._create_empty_chart("No real-time data available")
            
            # Create bar chart
            fig.add_trace(go.Bar(
                x=markets,
                y=spreads,
                marker_color=colors,
                text=[f"{s:.3f}%" for s in spreads],
                textposition='auto',
                name='Current Spreads',
                hovertemplate='Market: %{x}<br>Spread: %{y:.3f}%<extra></extra>'
            ))
            
            # Add quality reference lines
            fig.add_hline(y=2.0, line_dash="dash", line_color="green", 
                         annotation_text="Excellent Threshold (2%)")
            fig.add_hline(y=1.0, line_dash="dash", line_color="orange", 
                         annotation_text="Good Threshold (1%)")
            fig.add_hline(y=0.5, line_dash="dash", line_color="yellow", 
                         annotation_text="Fair Threshold (0.5%)")
            
            fig.update_layout(
                title="🔴 Live Market Monitor - Current Best Spreads",
                xaxis_title="Market",
                yaxis_title="Spread Percentage (%)",
                height=400,
                **self.chart_theme['layout']
            )
            
            return fig
            
        except Exception as e:
            print(f"Error generating real-time monitor: {e}")
            return self._create_empty_chart(f"Real-time monitor error: {str(e)}")
    
    def _create_empty_chart(self, message: str = "No data available") -> go.Figure:
        """Create an empty chart with a message"""
        fig = go.Figure()
        fig.add_annotation(
            x=0.5, y=0.5,
            text=message,
            showarrow=False,
            font=dict(size=16, color=self.color_palette['text']),
            xref="paper", yref="paper"
        )
        fig.update_layout(
            title="Chart Not Available",
            height=400,
            **self.chart_theme['layout']
        )
        return fig
    
    def get_chart_download_formats(self) -> List[str]:
        """Get available chart download formats"""
        return ['png', 'svg', 'pdf', 'html']
    
    def prepare_charts_for_download(self, charts: List[go.Figure], 
                                  timeframe: str = "24h") -> List[go.Figure]:
        """Prepare charts for download by optimizing for print/export"""
        try:
            optimized_charts = []
            
            for i, chart in enumerate(charts):
                # Clone the chart
                optimized_chart = go.Figure(chart)
                
                # Update for better print/export quality
                optimized_chart.update_layout(
                    width=1200,
                    height=600,
                    font=dict(size=12),
                    title=dict(font=dict(size=16)),
                    plot_bgcolor='white',
                    paper_bgcolor='white'
                )
                
                # Update colors for better print visibility
                for trace in optimized_chart.data:
                    if hasattr(trace, 'marker') and trace.marker.color:
                        # Convert to print-friendly colors
                        trace.marker.color = self._get_print_color(trace.marker.color)
                    if hasattr(trace, 'line') and trace.line.color:
                        trace.line.color = self._get_print_color(trace.line.color)
                
                optimized_charts.append(optimized_chart)
            
            return optimized_charts
            
        except Exception as e:
            print(f"Error preparing charts for download: {e}")
            return charts
    
    def _get_print_color(self, original_color) -> str:
        """Convert colors to print-friendly versions"""
        color_mapping = {
            self.color_palette['binance']: '#B8860B',  # DarkGoldenRod
            self.color_palette['okx']: '#000080',      # Navy
            self.color_palette['positive']: '#006400', # DarkGreen
            self.color_palette['negative']: '#8B0000', # DarkRed
            self.color_palette['neutral']: '#2F4F4F'   # DarkSlateGray
        }
        
        return color_mapping.get(original_color, original_color)