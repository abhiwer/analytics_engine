import React from 'react'
import './ByCategoryTable.css'

export default function ByCategoryTable({ data }) {
  if (!data || data.length === 0) return <div className="no-data">No data</div>
  const hasOhlc = data.some((row) => row.date)
  return (
    <div className="table-shell">
      <table className="bycategory-table">
        <thead>
          <tr>
            <th>Symbol</th>
            {hasOhlc ? (
              <>
                <th>Date</th>
                <th>Open</th>
                <th>High</th>
                <th>Low</th>
                <th>Close</th>
                <th>Volume</th>
                <th>Subcategory</th>
              </>
            ) : (
              <>
                <th>Sector</th>
                <th>Industry</th>
              </>
            )}
          </tr>
        </thead>
        <tbody>
          {data.map((row, i) => (
            <tr key={`${row.symbol}-${row.date || row.sector || 'row'}-${i}`}>
              <td>{row.symbol}</td>
              {hasOhlc ? (
                <>
                  <td>{row.date}</td>
                  <td>{row.open}</td>
                  <td>{row.high}</td>
                  <td>{row.low}</td>
                  <td>{row.close}</td>
                  <td>{row.volume}</td>
                  <td>{row.subcategory}</td>
                </>
              ) : (
                <>
                  <td>{row.sector || '—'}</td>
                  <td>{row.industry || '—'}</td>
                </>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
