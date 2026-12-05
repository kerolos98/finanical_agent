if __package__:
    from .server import finance_server
else:
    import server.finance_server as finance_server


def get_stock_price(ticker: str) -> dict:
    """
    type: tool
    name: get_stock_price
    description: Get the latest closing price for one stock ticker.
    """
    return finance_server.get_stock_price(ticker)


def get_stocks_prices(tickers: list) -> list:
    """
    type: tool
    name: get_stocks_prices
    description: Get the latest closing prices for several stock tickers.
    """
    return finance_server.get_stocks_prices(tickers)


def get_fundamentals(ticker: str) -> dict:
    """
    type: tool
    name: get_fundamentals
    description: Get current market capitalization, valuation, dividend, margin, and revenue-growth metrics.
    """
    return finance_server.get_fundamentals(ticker)


def moving_averages(ticker: str) -> dict:
    """
    type: tool
    name: moving_averages
    description: Calculate a stock's 50-day and 200-day moving averages.
    """
    return finance_server.moving_averages(ticker)


def rsi_indicator(ticker: str, period: int = 14) -> dict:
    """
    type: tool
    name: rsi_indicator
    description: Calculate a stock's relative strength index for the requested period.
    """
    return finance_server.rsi_indicator(ticker, period)


def valuation_summary(ticker: str) -> dict:
    """
    type: tool
    name: valuation_summary
    description: Classify a stock valuation using its trailing price-to-earnings ratio.
    """
    return finance_server.valuation_summary(ticker)


def portfolio_value(portfolio: dict) -> dict:
    """
    type: tool
    name: portfolio_value
    description: Calculate the value and position weights for ticker-to-share-count holdings.
    """
    return finance_server.portfolio_value(portfolio)


def get_dividend_income_summary(portfolio_input: dict) -> dict:
    """
    type: tool
    name: get_dividend_income_summary
    description: Estimate dividend income and report upcoming payments for portfolio holdings.
    """
    return finance_server.get_dividend_income_summary(portfolio_input)


def get_user_portfolio() -> dict:
    """
    type: tool
    name: get_user_portfolio
    description: Retrieve the user's saved portfolio holdings.
    """
    return finance_server.user_portfolio()


def get_investing_rules() -> str:
    """
    type: tool
    name: get_investing_rules
    description: Retrieve the application's long-term investing guidelines.
    """
    return finance_server.investing_rules()
