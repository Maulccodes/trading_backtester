import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
from sklearn.linear_model import LinearRegression
from fpdf import FPDF
import openai
import os
from dotenv import load_dotenv
import plotly.graph_objects as go
from plotly.subplots import make_subplots  # ✅ NEW for multiple subplots

# ======================
# Load environment variables
# ======================
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

OPENAI_READY = bool(openai.api_key)

# ======================
# Page Setup
# ======================
st.set_page_config(page_title="AI Trading Strategy Backtester (Paid)", layout="wide")
st.title("💼 AI Trading Strategy Backtester (Pro Version)")


# ======================
# Data Loading Functions (standardize column names to avoid 'Open' error)
# ======================
def load_data_from_file(file):
    try:
        df = pd.read_csv(file)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [' '.join(col).strip() for col in df.columns]

        # ✅ Standardize column names (remove ticker suffix like "AAPL")
        df.columns = [col.split()[0] for col in df.columns]

        if "Close" not in df.columns:
            st.error("❌ CSV must contain a 'Close' column.")
            return None, None

        if "Date" in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
            df.dropna(subset=['Date'], inplace=True)
            df.set_index('Date', inplace=True)

        return df, "Close"
    except Exception as e:
        st.error(f"Error loading file: {e}")
        return None, None


def load_data_from_yahoo(ticker):
    try:
        df = yf.download(ticker, period="5y")
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [' '.join(col).strip() for col in df.columns]

        df.columns = [col.split()[0] for col in df.columns]

        if "Close" not in df.columns:
            st.error("Yahoo Finance data did not return a 'Close' column.")
            return None, None

        return df, "Close"
    except Exception as e:
        st.error(f"Yahoo error: {e}")
        return None, None


# ======================
# Strategy Implementations
# ======================
def apply_ma_strategy(df, close_col, short, long):
    df = df.copy()
    df['ShortMA'] = df[close_col].rolling(window=short).mean()
    df['LongMA'] = df[close_col].rolling(window=long).mean()
    df['Signal'] = 0
    df.loc[df['ShortMA'] > df['LongMA'], 'Signal'] = 1
    df['Position'] = df['Signal'].diff()
    return df.dropna()


def apply_rsi_strategy(df, close_col, period=14):
    df = df.copy()
    delta = df[close_col].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = avg_gain / avg_loss
    df['RSI'] = 100 - (100 / (1 + rs))
    df['Signal'] = 0
    df.loc[df['RSI'] < 30, 'Signal'] = 1
    df.loc[df['RSI'] > 70, 'Signal'] = 0
    df['Position'] = df['Signal'].diff()
    return df.dropna()


def apply_macd_strategy(df, close_col):
    df = df.copy()
    exp1 = df[close_col].ewm(span=12, adjust=False).mean()
    exp2 = df[close_col].ewm(span=26, adjust=False).mean()
    df['MACD'] = exp1 - exp2
    df['Signal Line'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['Signal'] = (df['MACD'] > df['Signal Line']).astype(int)
    df['Position'] = df['Signal'].diff()
    return df.dropna()


# ======================
# AI Prediction
# ======================
def ai_predict_next_close(df, close_col):
    try:
        if df is None or close_col not in df.columns or len(df) < 2:
            return None
        df = df.copy().dropna()
        if len(df) < 2:
            return None
        X = np.arange(len(df)).reshape(-1, 1)
        y = df[close_col].values
        if len(X) == 0 or len(y) == 0 or np.isnan(y).all():
            return None
        model = LinearRegression()
        model.fit(X, y)
        return float(model.predict([[len(df)]])[0])
    except Exception:
        return None


# ======================
# Performance Calculation
# ======================
def calculate_returns(df, close_col):
    df = df.copy()
    df['Returns'] = df[close_col].pct_change()
    df['Strategy'] = df['Returns'] * df['Signal'].shift(1)
    df['Cumulative Market Returns'] = (1 + df['Returns']).cumprod()
    df['Cumulative Strategy Returns'] = (1 + df['Strategy']).cumprod()
    return df


# ======================
# Report Generation
# ======================
def generate_pdf(strategy_name, market_return, strategy_return):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "AI Trading Strategy Backtester Report", ln=True, align='C')
    pdf.ln(10)
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, f"Strategy: {strategy_name}", ln=True)
    pdf.cell(0, 10, f"Final Market Return: {market_return:.2f}x", ln=True)
    pdf.cell(0, 10, f"Final Strategy Return: {strategy_return:.2f}x", ln=True)
    pdf_output = pdf.output(dest='S').encode('latin-1')
    return pdf_output


# ======================
# ChatGPT Tips
# ======================
def get_chatgpt_tip(strategy_name):
    if not OPENAI_READY:
        return None
    try:
        response = openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a concise trading expert."},
                {"role": "user", "content": f"Give one short tip (1 sentence) for using {strategy_name} strategy"}
            ],
            max_tokens=50
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"⚠️ API Error: {str(e)}"


# ======================
# Main App Execution
# ======================
def main():
    try:
        # Sidebar Inputs
        strategy_choice = st.sidebar.selectbox(
            "Choose Strategy",
            ["Moving Average Crossover", "RSI", "MACD"]
        )
        short_window = st.sidebar.slider("Short Moving Average Window", 5, 50, 20)
        long_window = st.sidebar.slider("Long Moving Average Window", 10, 200, 50)
        ticker_input = st.sidebar.text_input("Or enter a Ticker (e.g., AAPL)", value="")

        df, close_col = None, None
        uploaded_file = st.file_uploader("📂 Upload CSV with Date & Close", type=["csv"])

        # Load data
        if uploaded_file:
            df, close_col = load_data_from_file(uploaded_file)
        elif ticker_input:
            df, close_col = load_data_from_yahoo(ticker_input.strip().upper())

        if df is not None and close_col is not None:
            # ✅ Candlestick + RSI subplot
            st.subheader("📊 Price Chart with RSI")

            fig = make_subplots(
                rows=2, cols=1, shared_xaxes=True,
                row_heights=[0.7, 0.3],  # 70% for candlesticks, 30% for RSI
                vertical_spacing=0.1,
                subplot_titles=("Candlestick Chart", "RSI (Relative Strength Index)")
            )

            # Candlestick chart
            fig.add_trace(go.Candlestick(
                x=df.index,
                open=df["Open"], high=df["High"],
                low=df["Low"], close=df["Close"],
                name="Candlestick"
            ), row=1, col=1)

            # RSI line (only if RSI is available)
            if "RSI" in df.columns:
                fig.add_trace(go.Scatter(
                    x=df.index, y=df["RSI"],
                    mode="lines", name="RSI"
                ), row=2, col=1)

                # Add RSI thresholds
                fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
                fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)

            fig.update_layout(height=700, showlegend=True)
            st.plotly_chart(fig, use_container_width=True)

            # Strategy application
            if strategy_choice == "Moving Average Crossover":
                df = apply_ma_strategy(df, close_col, short_window, long_window)
            elif strategy_choice == "RSI":
                df = apply_rsi_strategy(df, close_col)
            elif strategy_choice == "MACD":
                df = apply_macd_strategy(df, close_col)

            df = calculate_returns(df, close_col)

            # AI prediction
            predicted_price = ai_predict_next_close(df, close_col)
            if predicted_price is not None:
                st.metric("📉 AI Predicted Next Close", f"${predicted_price:.2f}")

            # Backtest results
            st.line_chart(df[[close_col, "Cumulative Strategy Returns"]])
            market_return = df["Cumulative Market Returns"].iloc[-1]
            strategy_return = df["Cumulative Strategy Returns"].iloc[-1]
            st.write(f"📈 Market Return: {market_return:.2f}x")
            st.write(f"📈 Strategy Return: {strategy_return:.2f}x")

            # PDF report
            pdf_data = generate_pdf(strategy_choice, market_return, strategy_return)
            st.download_button("🧾 Download PDF Report", pdf_data, file_name="report.pdf")

            # ChatGPT Tip
            if OPENAI_READY:
                st.subheader("💡 ChatGPT Strategy Tip")
                st.info(get_chatgpt_tip(strategy_choice))

        else:
            st.info("🟡 Please upload a file or enter a stock ticker to begin.")

    except Exception as e:
        st.error(f"❌ Unexpected error: {str(e)}")


# Run app
if __name__ == "__main__":
    main()
