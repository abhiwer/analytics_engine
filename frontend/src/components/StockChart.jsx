import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

function StockChart({
  dates,
  prices,
  title = 'Stock Price',
  color = '#3b82f6',
  comparePrices = null,
  compareLabel = 'Category Avg',
  compareSeries = null,
  height = 400,
  valueLabel = 'Avg Close',
  valueFormatter = (value) => value,
  titleFontSize = 13
}) {
  const parsedDates = dates.map((value) => {
    const date = value instanceof Date ? value : new Date(value);
    return Number.isNaN(date.getTime()) ? null : date;
  });

  const getLabelFormat = () => {
    const validDates = parsedDates.filter(Boolean);
    if (validDates.length < 2) {
      return { month: 'short', day: 'numeric', year: 'numeric' };
    }
    const start = validDates[0];
    const end = validDates[validDates.length - 1];
    const spanDays = Math.max(1, Math.ceil((end - start) / (1000 * 60 * 60 * 24)));
    if (spanDays >= 365) {
      return { month: 'short', year: 'numeric' };
    }
    if (spanDays >= 90) {
      return { month: 'short', day: 'numeric' };
    }
    return { month: 'short', day: 'numeric' };
  };

  const labelFormat = getLabelFormat();
  const formatLabel = (date) => {
    if (!date) return '';
    return date.toLocaleDateString(undefined, labelFormat);
  };

  const labels = parsedDates.map((date, index) => formatLabel(date) || String(dates[index] ?? ''));
  const datasets = [
    {
      label: 'Close Price',
      data: prices,
      borderColor: color,
      backgroundColor: `${color}33`,
      tension: 0.1,
      fill: true,
    },
  ];

  if (Array.isArray(comparePrices)) {
    datasets.push({
      label: compareLabel,
      data: comparePrices,
      borderColor: '#111827',
      backgroundColor: 'transparent',
      borderDash: [6, 6],
      pointRadius: 0,
      tension: 0.1,
      fill: false,
    });
  }

  if (Array.isArray(compareSeries)) {
    compareSeries.forEach((series) => {
      if (!series || !Array.isArray(series.data)) return;
      datasets.push({
        label: series.label || 'Comparison',
        data: series.data,
        borderColor: series.color || '#111827',
        backgroundColor: 'transparent',
        borderDash: series.dashed ? [6, 6] : undefined,
        pointRadius: 0,
        tension: 0.1,
        fill: false,
      });
    });
  }

  const data = {
    labels,
    datasets,
  };

  const formatValue = (value) => {
    if (value === null || value === undefined) return '—';
    if (typeof valueFormatter === 'function') {
      return valueFormatter(value);
    }
    return value;
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      y: {
        beginAtZero: false,
        ticks: {
          font: {
            size: 11,
          },
        },
      },
      x: {
        ticks: {
          maxRotation: 0,
          autoSkip: true,
          font: {
            size: 10,
          },
        },
      },
    },
    plugins: {
      legend: {
        position: 'top',
        labels: {
          font: {
            size: 11,
          },
        },
      },
      title: {
        display: true,
        text: title,
        font: {
          size: titleFontSize,
        },
      },
      tooltip: {
        callbacks: {
          title: (items) => {
            const index = items?.[0]?.dataIndex ?? 0;
            const original = parsedDates[index];
            return original ? original.toLocaleDateString(undefined, { dateStyle: 'medium' }) : labels[index];
          },
          label: (context) => {
            const label = context.dataset?.label || valueLabel;
            const raw = context.parsed?.y ?? context.raw;
            return `${label}: ${formatValue(raw)}`;
          },
        },
      },
    },
  };

  return (
    <div style={{ height: `${height}px`, width: '100%' }}>
      <Line data={data} options={options} />
    </div>
  );
}

export default StockChart;
