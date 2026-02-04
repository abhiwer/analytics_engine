# NASDAQ/US Stock Symbols

US stock symbols organized by market capitalization.

## Files

| File | Market Cap | Count | Description |
|------|------------|-------|-------------|
| `us.csv` | All | ~7,149 | All US stock symbols |
| `mega_greaterthan200B.csv` | >$200B | ~54 | Mega cap stocks |
| `10_200B.csv` | $10B-$200B | ~845 | Large cap stocks |
| `2_10B.csv` | $2B-$10B | ~1,152 | Mid cap stocks |
| `300M_2B.csv` | $300M-$2B | ~1,580 | Small cap stocks |
| `50m_300M.csv` | $50M-$300M | ~1,124 | Micro cap stocks |
| `lessthan50m.csv` | <$50M | ~1,843 | Nano cap stocks |

## File Formats

### Simple List (us.csv)
```
A
AA
AAPL
...
```

### Detailed CSV (market cap files)
```csv
Symbol,Name,Last Sale,Net Change,% Change,Market Cap,Country,IPO Year,Volume,Sector,Industry
AAPL,Apple Inc. Common Stock,$255.27,0.78,0.306%,3858616137210.00,United States,1980,...
```

## API Categories

- `us` - All US stocks
- `mega` - Mega cap (>$200B)
- `large` - Large cap ($10B-$200B)
- `mid` - Mid cap ($2B-$10B)
- `small` - Small cap ($300M-$2B)
- `micro` - Micro cap ($50M-$300M)
- `nano` - Nano cap (<$50M)
