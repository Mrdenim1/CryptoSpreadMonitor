import plotly.io as pio
import plotly.graph_objects as go
from datetime import datetime
import os
import base64
from io import BytesIO
from typing import List, Dict, Any
import matplotlib.pyplot as plt
import seaborn as sns
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch

class ChartDownloader:
    """Enhanced chart download functionality for different formats and timeframes"""
    
    def __init__(self):
        self.download_folder = "downloads"
        self.ensure_download_folder()
        
    def ensure_download_folder(self):
        """Ensure download folder exists"""
        if not os.path.exists(self.download_folder):
            os.makedirs(self.download_folder)
    
    def generate_download(self, figures: List[go.Figure], format: str = "png", timeframe: str = "24h") -> Dict[str, Any]:
        """Generate downloadable charts in specified format"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if format.lower() == "pdf":
                return self._generate_pdf(figures, timeframe, timestamp)
            elif format.lower() == "svg":
                return self._generate_svg(figures, timeframe, timestamp)
            else:  # PNG default
                return self._generate_png(figures, timeframe, timestamp)
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _generate_png(self, figures: List[go.Figure], timeframe: str, timestamp: str) -> Dict[str, Any]:
        """Generate PNG format downloads"""
        try:
            filenames = []
            
            for i, fig in enumerate(figures):
                filename = f"p2p_chart_{i+1}_{timeframe}_{timestamp}.png"
                filepath = os.path.join(self.download_folder, filename)
                
                # Configure PNG export
                fig.write_image(
                    filepath,
                    format="png",
                    width=1200,
                    height=600,
                    scale=2
                )
                
                filenames.append(filename)
            
            return {
                'success': True,
                'format': 'PNG',
                'files': filenames,
                'message': f'Generated {len(filenames)} PNG chart(s)'
            }
            
        except Exception as e:
            return {'success': False, 'error': f'PNG generation failed: {str(e)}'}
    
    def _generate_svg(self, figures: List[go.Figure], timeframe: str, timestamp: str) -> Dict[str, Any]:
        """Generate SVG format downloads"""
        try:
            filenames = []
            
            for i, fig in enumerate(figures):
                filename = f"p2p_chart_{i+1}_{timeframe}_{timestamp}.svg"
                filepath = os.path.join(self.download_folder, filename)
                
                # Configure SVG export
                fig.write_image(
                    filepath,
                    format="svg",
                    width=1200,
                    height=600
                )
                
                filenames.append(filename)
            
            return {
                'success': True,
                'format': 'SVG',
                'files': filenames,
                'message': f'Generated {len(filenames)} SVG chart(s)'
            }
            
        except Exception as e:
            return {'success': False, 'error': f'SVG generation failed: {str(e)}'}
    
    def _generate_pdf(self, figures: List[go.Figure], timeframe: str, timestamp: str) -> Dict[str, Any]:
        """Generate PDF format with multiple charts"""
        try:
            filename = f"p2p_report_{timeframe}_{timestamp}.pdf"
            filepath = os.path.join(self.download_folder, filename)
            
            # Create PDF document
            doc = SimpleDocTemplate(filepath, pagesize=A4)
            story = []
            styles = getSampleStyleSheet()
            
            # Title
            title = Paragraph(f"P2P Arbitrage Report - {timeframe}", styles['Title'])
            story.append(title)
            story.append(Spacer(1, 12))
            
            # Subtitle with timestamp
            subtitle = Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal'])
            story.append(subtitle)
            story.append(Spacer(1, 24))
            
            # Add each chart to PDF
            for i, fig in enumerate(figures):
                # Convert plotly figure to image
                img_bytes = fig.to_image(format="png", width=800, height=400, scale=2)
                img_buffer = BytesIO(img_bytes)
                
                # Add chart title
                chart_title = Paragraph(f"Chart {i+1}: {fig.layout.title.text or 'Market Analysis'}", styles['Heading2'])
                story.append(chart_title)
                story.append(Spacer(1, 12))
                
                # Add image to PDF
                img = Image(img_buffer, width=6*inch, height=3*inch)
                story.append(img)
                story.append(Spacer(1, 24))
            
            # Add summary information
            summary_title = Paragraph("Report Summary", styles['Heading2'])
            story.append(summary_title)
            story.append(Spacer(1, 12))
            
            summary_text = f"""
            This report contains P2P arbitrage analysis for the {timeframe} timeframe.
            The charts show spread trends, price comparisons, and market opportunities
            across Binance P2P and OKX P2P platforms.
            
            Key Features:
            • Real-time spread monitoring
            • Cross-market arbitrage detection  
            • Smart duplicate alert prevention
            • Performance tracking and analytics
            
            Generated by P2P Arbitrage Monitor v2
            """
            
            summary = Paragraph(summary_text, styles['Normal'])
            story.append(summary)
            
            # Build PDF
            doc.build(story)
            
            return {
                'success': True,
                'format': 'PDF',
                'filename': filename,
                'message': f'Generated PDF report with {len(figures)} charts'
            }
            
        except Exception as e:
            return {'success': False, 'error': f'PDF generation failed: {str(e)}'}
    
    def get_download_stats(self) -> Dict[str, Any]:
        """Get statistics about downloaded files"""
        try:
            if not os.path.exists(self.download_folder):
                return {'total_files': 0, 'total_size': 0}
            
            files = os.listdir(self.download_folder)
            total_size = 0
            
            for file in files:
                filepath = os.path.join(self.download_folder, file)
                if os.path.isfile(filepath):
                    total_size += os.path.getsize(filepath)
            
            return {
                'total_files': len(files),
                'total_size': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'recent_files': files[-5:] if files else []
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def cleanup_old_files(self, days_old: int = 7) -> Dict[str, Any]:
        """Clean up files older than specified days"""
        try:
            if not os.path.exists(self.download_folder):
                return {'cleaned': 0, 'message': 'No download folder found'}
            
            cutoff_time = datetime.now().timestamp() - (days_old * 24 * 3600)
            cleaned_files = 0
            
            for filename in os.listdir(self.download_folder):
                filepath = os.path.join(self.download_folder, filename)
                
                if os.path.isfile(filepath):
                    file_time = os.path.getmtime(filepath)
                    if file_time < cutoff_time:
                        os.remove(filepath)
                        cleaned_files += 1
            
            return {
                'success': True,
                'cleaned': cleaned_files,
                'message': f'Cleaned {cleaned_files} files older than {days_old} days'
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
