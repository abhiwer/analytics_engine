import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Navbar } from './components';
import { HistoricPage, LivePage, RealtimePage, WebSocketLivePage, AdminPage, ByCategoryPage, ByMarketcapPage, BySectorPage, ByIndustryPage, SymbolPage, RelativePerformancePage, NewsPage, LeaderboardsPage, CorrelationPage, MacroTrendsPage, AlertsPage } from './pages';
import './App.css';

function App() {
  return (
    <Router>
      <div className="app">
        <Navbar />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<HistoricPage />} />
            <Route path="/live" element={<LivePage />} />
            <Route path="/realtime" element={<RealtimePage />} />
            <Route path="/websocket-live" element={<WebSocketLivePage />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="/by-category" element={<ByCategoryPage />} />
            <Route path="/by-marketcap" element={<ByMarketcapPage />} />
            <Route path="/by-sector" element={<BySectorPage />} />
            <Route path="/by-industry" element={<ByIndustryPage />} />
            <Route path="/symbol" element={<SymbolPage />} />
            <Route path="/relative-performance" element={<RelativePerformancePage />} />
            <Route path="/news" element={<NewsPage />} />
            <Route path="/leaderboards" element={<LeaderboardsPage />} />
            <Route path="/correlation" element={<CorrelationPage />} />
            <Route path="/macro-trends" element={<MacroTrendsPage />} />
            <Route path="/alerts" element={<AlertsPage />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
