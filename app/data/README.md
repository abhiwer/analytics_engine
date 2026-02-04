# Data

This folder contains static data files used by the application.

## Structure

```
data/
├── symbols/           # Stock and cryptocurrency symbol lists
│   ├── 1.txt         # Crypto currencies (GBP pairs)
│   ├── us.csv        # All US stock symbols
│   ├── mega_greaterthan200B.csv    # Mega cap stocks
│   ├── 10_200B.csv   # Large cap stocks
│   ├── 2_10B.csv     # Mid cap stocks
│   ├── 300M_2B.csv   # Small cap stocks
│   ├── 50m_300M.csv  # Micro cap stocks
│   └── lessthan50m.csv # Nano cap stocks
└── README.md
```

## Usage

Data files are loaded by the services layer and exposed through the API endpoints.

See individual folder READMEs for more details on file formats and contents.
