"""Symbols the firm can map to a security ID."""

SECURITIES = {
    "AAPL": "SEC-0001",
    "MSFT": "SEC-0002",
    "VTI": "SEC-0003",
    "BND": "SEC-0004",
    "JNJ": "SEC-0005",
}


def lookup(symbol):
    return SECURITIES.get(symbol.strip().upper())
