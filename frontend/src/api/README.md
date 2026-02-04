# API Module

API service layer for communicating with the backend.

## Files

- `client.js` - Axios client configuration
- `historic.js` - Historic data API calls
- `live.js` - Live data API calls
- `utils.js` - Utility API calls

## Usage

```javascript
import { historicApi, liveApi, utilsApi } from '../api';

// Get historic data
const data = await historicApi.getData('BTC_GBP');

// Get realtime data
const realtime = await liveApi.getRealtime('BTC-GBP');

// Get currencies list
const currencies = await utilsApi.getCurrencies();
```

## Configuration

Set the API URL via environment variable:

```
VITE_API_URL=http://localhost:5000
```
