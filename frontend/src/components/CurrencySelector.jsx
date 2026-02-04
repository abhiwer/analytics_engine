import './CurrencySelector.css';

const CATEGORY_LABELS = {
  crypto: '🪙 Crypto (GBP)',
  us: '🇺🇸 All US Stocks',
  mega: '🏢 Mega Cap (>$200B)',
  large: '📈 Large Cap ($10B-$200B)',
  mid: '📊 Mid Cap ($2B-$10B)',
  small: '📉 Small Cap ($300M-$2B)',
  micro: '🔬 Micro Cap ($50M-$300M)',
  nano: '🔍 Nano Cap (<$50M)',
};

function CurrencySelector({
  currencies,
  selected,
  onChange,
  loading,
  categories,
  selectedCategory,
  onCategoryChange,
  showCategories = false,
  placeholder = null,
  label = "Select Symbol:"
}) {
  return (
    <div className="currency-selector">
      {showCategories && categories && (
        <div className="category-selector">
          <label htmlFor="category-select">Category:</label>
          <select
            id="category-select"
            value={selectedCategory}
            onChange={(e) => onCategoryChange(e.target.value)}
            disabled={loading}
          >
            {Object.entries(categories).map(([key, count]) => (
              <option key={key} value={key}>
                {CATEGORY_LABELS[key] || key} ({count})
              </option>
            ))}
          </select>
        </div>
      )}

      <div className="symbol-selector">
        <label htmlFor="currency-select">{label}</label>
        <select
          id="currency-select"
          value={selected}
          onChange={(e) => {
            if (e.target.value) {
              onChange(e.target.value);
              // Reset to placeholder after selection if placeholder exists
              if (placeholder) {
                e.target.value = '';
              }
            }
          }}
          disabled={loading}
        >
          {placeholder && (
            <option value="">{placeholder}</option>
          )}
          {currencies.map((currency) => (
            <option key={currency} value={currency}>
              {currency}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}

export default CurrencySelector;
