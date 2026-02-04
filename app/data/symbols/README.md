# Symbols Data

This folder contains all stock and cryptocurrency symbol lists organized by market type.

## Structure

```
symbols/
├── crypto/           # Cryptocurrency symbols
│   └── 1.txt        # Crypto currencies (GBP pairs) - 390 symbols
│
├── nasdaq/          # NASDAQ/US Stock symbols
│   ├── us.csv                    # All US stocks - 7,149 symbols
│   ├── mega_greaterthan200B.csv  # Mega cap (>$200B) - 54 symbols
│   ├── 10_200B.csv               # Large cap ($10B-$200B) - 845 symbols
│   ├── 2_10B.csv                 # Mid cap ($2B-$10B) - 1,152 symbols
│   ├── 300M_2B.csv               # Small cap ($300M-$2B) - 1,580 symbols
│   ├── 50m_300M.csv              # Micro cap ($50M-$300M) - 1,124 symbols
│   └── lessthan50m.csv           # Nano cap (<$50M) - 1,843 symbols
│
└── README.md
```

## API Usage

```
GET /api/utils/currencies?category=crypto   # Get crypto symbols
GET /api/utils/currencies?category=mega     # Get mega cap stocks
GET /api/utils/categories                   # Get all categories with counts
```
