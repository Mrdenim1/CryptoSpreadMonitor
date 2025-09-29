# P2P Arbitrage Monitor

## Overview

A comprehensive P2P arbitrage monitoring system that tracks spread opportunities across Binance P2P and OKX P2P markets. The application provides real-time monitoring, cross-market analysis, intelligent alert management, and performance tracking through a Streamlit web interface with Telegram bot integration for notifications.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Streamlit-based Dashboard**: Web interface for real-time monitoring and configuration
- **Auto-refresh System**: Configurable scanning intervals (30s, 1m, 2m) without forced UI refresh
- **Interactive Charts**: Plotly-based visualizations with downloadable formats (PNG, SVG, PDF)
- **Alert Control Interface**: Toggle buttons for managing Telegram notifications independently from scanning

### Backend Architecture
- **Modular Scanner Design**: Separate scanner classes for Binance P2P (`BinanceP2PScanner`) and OKX P2P (`OKXP2PScanner`)
- **Data Management Layer**: Persistent JSON-based storage for spread data, performance metrics, and alert history
- **Alert Engine**: Smart duplicate detection and cooldown management through `AlertManager` and `OfferTracker`
- **Cross-Market Analysis**: Real-time arbitrage opportunity detection between exchanges
- **Performance Tracking**: Comprehensive analytics and session management

### Data Storage Solutions
- **JSON File System**: Persistent storage for configuration, spread data, alert history, and performance metrics
- **In-Memory Caching**: Dashboard optimization with 30-second cache timeout for improved performance
- **Data Retention**: Configurable limits (1000 records per market) to manage storage efficiently

### Authentication and Authorization Mechanisms
- **No User Authentication**: Single-user application design
- **Telegram Bot Security**: Token-based authentication with configurable bot tokens and chat IDs
- **API Key Management**: Environment variable support for sensitive credentials

### External Dependencies
- **Market Data Sources**: Binance P2P API and OKX P2P API (with simulated fallbacks)
- **Notification Service**: Telegram Bot API for alert delivery
- **Chart Generation**: Plotly for interactive visualizations
- **Data Visualization**: Pandas and NumPy for data processing and analysis

## External Dependencies

### Third-party Services
- **Telegram Bot API**: Real-time alert notifications with smart duplicate prevention
- **Binance P2P API**: Primary data source for P2P offers and spreads
- **OKX P2P API**: Secondary exchange for cross-market arbitrage analysis
- **Binance Spot API**: Reference pricing for premium/discount calculations

### Python Libraries
- **Streamlit**: Web application framework for dashboard interface
- **Plotly**: Interactive charting and data visualization
- **Requests**: HTTP client for API communications
- **Pandas/NumPy**: Data processing and mathematical operations
- **ReportLab**: PDF generation for chart downloads

### Configuration Files
- **JSON-based Configuration**: Settings for alerts, filters, and exchange parameters
- **Environment Variables**: Support for sensitive API credentials and tokens