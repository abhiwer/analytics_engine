import { NavLink } from 'react-router-dom';
import './Navbar.css';

function Navbar() {
  return (
    <nav className="navbar">
      <div className="navbar-brand">
        <h1>📈 Stock Data</h1>
      </div>
      <ul className="navbar-links">
        <li>
          <NavLink to="/" className={({ isActive }) => isActive ? 'active' : ''}>
            Historic
          </NavLink>
        </li>
        <li>
          <NavLink to="/live" className={({ isActive }) => isActive ? 'active' : ''}>
            Live
          </NavLink>
        </li>
        <li>
          <NavLink to="/realtime" className={({ isActive }) => isActive ? 'active' : ''}>
            Realtime
          </NavLink>
        </li>
        <li>
          <NavLink to="/websocket-live" className={({ isActive }) => isActive ? 'active' : ''}>
            WS Live
          </NavLink>
        </li>
        <li>
          <NavLink to="/by-category" className={({ isActive }) => isActive ? 'active' : ''}>
            By Category
          </NavLink>
        </li>
        <li>
          <NavLink to="/by-marketcap" className={({ isActive }) => isActive ? 'active' : ''}>
            By Market Cap
          </NavLink>
        </li>
        <li>
          <NavLink to="/by-sector" className={({ isActive }) => isActive ? 'active' : ''}>
            By Sector
          </NavLink>
        </li>
        <li>
          <NavLink to="/by-industry" className={({ isActive }) => isActive ? 'active' : ''}>
            By Industry
          </NavLink>
        </li>
        <li>
          <NavLink to="/symbol" className={({ isActive }) => isActive ? 'active' : ''}>
            Symbol 360
          </NavLink>
        </li>
        <li>
          <NavLink to="/relative-performance" className={({ isActive }) => isActive ? 'active' : ''}>
            Relative Performance
          </NavLink>
        </li>
        <li>
          <NavLink to="/leaderboards" className={({ isActive }) => isActive ? 'active' : ''}>
            Leaderboards
          </NavLink>
        </li>
        <li>
          <NavLink to="/correlation" className={({ isActive }) => isActive ? 'active' : ''}>
            Correlation
          </NavLink>
        </li>
        <li>
          <NavLink to="/macro-trends" className={({ isActive }) => isActive ? 'active' : ''}>
            Macro Trends
          </NavLink>
        </li>
        <li>
          <NavLink to="/news" className={({ isActive }) => isActive ? 'active' : ''}>
            News
          </NavLink>
        </li>
        <li>
          <NavLink to="/alerts" className={({ isActive }) => isActive ? 'active' : ''}>
            Alerts
          </NavLink>
        </li>
        <li>
          <NavLink to="/admin" className={({ isActive }) => isActive ? 'active' : ''}>
            ⚙️ Admin
          </NavLink>
        </li>
      </ul>
    </nav>
  );
}

export default Navbar;
