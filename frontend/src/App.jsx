import { useEffect, useState } from "react";

import {
  LayoutDashboard,
  TrendingUp,
  Package,
  BarChart3,
  Bot,
  FileText,
  Settings,
  Bell,
  Search,
  ArrowUpRight,
  ShoppingCart,
  Activity,
  AlertTriangle,
  RefreshCw,
} from "lucide-react";

import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  Cell,
  ComposedChart,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
  Line,
} from "recharts";

const navigation = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Forecasting", icon: TrendingUp },
  { name: "Inventory", icon: Package },
  { name: "Model Performance", icon: BarChart3 },
  { name: "AI Assistant", icon: Bot },
  { name: "Reports", icon: FileText },
];

const modelResults = [
  { model: "Baseline", mae: 89.24, rmse: 312.95, wape: 12.60 },
  { model: "POS Only", mae: 72.94, rmse: 244.35, wape: 10.30 },
  { model: "+ Weather", mae: 74.53, rmse: 251.38, wape: 10.52 },
  { model: "+ Events", mae: 69.89, rmse: 226.82, wape: 9.87 },
  { model: "+ Footfall", mae: 71.24, rmse: 232.24, wape: 10.06 },
];

const familyResults = [
  { family: "LINGERIE", pos: 60.50, full: 58.01, gain: 2.48 },
  { family: "BEAUTY", pos: 49.96, full: 48.30, gain: 1.66 },
  { family: "HOME AND KITCHEN I", pos: 41.96, full: 40.49, gain: 1.48 },
  { family: "SEAFOOD", pos: 23.09, full: 21.87, gain: 1.22 },
  { family: "LIQUOR,WINE,BEER", pos: 21.22, full: 20.24, gain: 0.98 },
  { family: "BEVERAGES", pos: 10.50, full: 9.73, gain: 0.77 },
  { family: "PRODUCE", pos: 7.81, full: 7.19, gain: 0.62 },
  { family: "DELI", pos: 12.08, full: 11.62, gain: 0.46 },
  { family: "LAWN AND GARDEN", pos: 31.45, full: 31.00, gain: 0.45 },
  { family: "SCHOOL AND OFFICE SUPPLIES", pos: 59.33, full: 58.92, gain: 0.41 },
  { family: "GROCERY II", pos: 29.00, full: 28.63, gain: 0.37 },
  { family: "GROCERY I", pos: 8.64, full: 8.31, gain: 0.33 },
  { family: "DAIRY", pos: 8.86, full: 8.56, gain: 0.30 },
  { family: "PERSONAL CARE", pos: 14.10, full: 13.81, gain: 0.29 },
  { family: "CLEANING", pos: 12.78, full: 12.55, gain: 0.23 },
  { family: "POULTRY", pos: 9.95, full: 9.73, gain: 0.22 },
  { family: "EGGS", pos: 13.29, full: 13.07, gain: 0.22 },
  { family: "BREAD/BAKERY", pos: 9.08, full: 9.03, gain: 0.04 },
  { family: "HOME CARE", pos: 13.77, full: 13.78, gain: -0.01 },
  { family: "MEATS", pos: 11.16, full: 11.23, gain: -0.07 },
  { family: "PREPARED FOODS", pos: 14.87, full: 14.98, gain: -0.11 },
  { family: "LADIESWEAR", pos: 33.16, full: 33.31, gain: -0.15 },
  { family: "HOME AND KITCHEN II", pos: 36.25, full: 36.44, gain: -0.19 },
  { family: "FROZEN FOODS", pos: 14.79, full: 15.05, gain: -0.26 },
  { family: "PET SUPPLIES", pos: 31.78, full: 33.24, gain: -1.46 },
  { family: "CELEBRATION", pos: 38.90, full: 40.60, gain: -1.70 },
  { family: "PLAYERS AND ELECTRONICS", pos: 28.03, full: 29.77, gain: -1.74 },
  { family: "AUTOMOTIVE", pos: 45.33, full: 47.28, gain: -1.95 },
  { family: "MAGAZINES", pos: 42.18, full: 44.84, gain: -2.66 },
  { family: "HARDWARE", pos: 104.97, full: 110.15, gain: -5.19 },
];

const formatNumber = (value) =>
  Number(value || 0).toLocaleString("en-IN", {
    maximumFractionDigits: 1,
  });

const formatDate = (value) => {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

  return date.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
  });
};

function App() {
  console.log("DEMANDAI REACT IS RUNNING");
  const [activeTab, setActiveTab] = useState("Dashboard");
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedStore, setSelectedStore] = useState(1);
  const [selectedFamily, setSelectedFamily] = useState("BEVERAGES");

  const fetchDashboard = async () => {
    try {
      setLoading(true);
      setError(null);

      const response = await fetch(
  `/api/dashboard?store=${selectedStore}`
);

      if (!response.ok) {
        throw new Error(`API Error: ${response.status}`);
      }

      const data = await response.json();
      console.log("FORECAST DATA:", data.forecast[0]);
      console.log("HISTORICAL DATA:", data.recent[0]);
      setDashboard(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
  fetchDashboard();
}, [selectedStore]);

  // Prepare chart data from actual historical sales and forecasts
  const chartData = (() => {
    if (!dashboard) return [];

    const dates = new Map();

    (dashboard.recent || []).forEach((row) => {
      if (!row.date || row.sales == null) return;

      const key = String(row.date).slice(0, 10);

      if (!dates.has(key)) {
        dates.set(key, {
          date: key,
          actual: 0,
          predicted: null,
        });
      }

      dates.get(key).actual += Number(row.sales);
    });

    (dashboard.forecast || []).forEach((row) => {
      if (!row.date || row.pred == null) return;

      const key = String(row.date).slice(0, 10);

      if (!dates.has(key)) {
        dates.set(key, {
          date: key,
          actual: null,
          predicted: 0,
        });
      }

      dates.get(key).predicted += Number(row.pred);
    });

    return Array.from(dates.values())
      .sort((a, b) => a.date.localeCompare(b.date))
      .map((row) => ({
        ...row,
        day: formatDate(row.date),
      }));
  })();

  const recommendations = dashboard?.recommendations || [];
  const alerts = dashboard?.alerts || [];
  const forecast = dashboard?.forecast || [];
  const recent = dashboard?.recent || [];

  const recentSales = recent.reduce(
    (sum, row) => sum + Number(row.sales || 0),
    0
  );

  const predictedDemand = forecast.reduce(
    (sum, row) => sum + Number(row.pred || 0),
    0
  );

  const highRisk = recommendations.filter(
    (row) => row.risk === "HIGH"
  ).length;

  const stats = [
    {
      title: "Recent Sales",
      value: formatNumber(recentSales),
      subtitle: "Historical sales in loaded data",
      icon: ShoppingCart,
    },
    {
      title: "Predicted Demand",
      value: formatNumber(predictedDemand),
      subtitle: "Next 7 days forecast",
      icon: TrendingUp,
    },
    {
      title: "Forecast Accuracy",
      value: "Not reported",
      subtitle: "Evaluation metric not supplied by API",
      icon: Activity,
    },
    {
      title: "Inventory Alerts",
      value: alerts.length,
      subtitle: `${highRisk} high-risk categories`,
      icon: AlertTriangle,
    },
  ];

  const getRiskStyle = (risk) => {
    if (risk === "HIGH") {
      return "bg-red-500/10 text-red-400";
    }

    if (risk === "MEDIUM") {
      return "bg-yellow-500/10 text-yellow-400";
    }

    return "bg-green-500/10 text-green-400";
  };

  return (
    <div className="flex min-h-screen bg-slate-950 text-white">

      {/* Sidebar */}
      <aside className="hidden w-64 flex-col border-r border-slate-800 bg-slate-900 p-6 md:flex">

        <h1 className="mb-12 text-2xl font-bold text-cyan-400">
          DemandAI<span className="text-white">.</span>
        </h1>

        <p className="mb-4 text-xs font-semibold uppercase tracking-wider text-slate-500">
          Workspace
        </p>

        <nav className="space-y-2">
  {navigation.map((item) => {
    const Icon = item.icon;

    return (
      <div
        key={item.name}
        onClick={() => setActiveTab(item.name)}
        className={`flex cursor-pointer items-center gap-3 rounded-lg px-4 py-3 transition ${
          activeTab === item.name
            ? "bg-cyan-500/10 text-cyan-400"
            : "text-slate-400 hover:bg-slate-800"
        }`}
      >
        <Icon size={19} />
        <span className="text-sm">{item.name}</span>
      </div>
    );
  })}
</nav>

        <div className="mt-auto flex items-center gap-3 border-t border-slate-800 pt-6">
          <Settings size={19} className="text-slate-400" />
          <span className="text-sm text-slate-400">Settings</span>
        </div>
      </aside>

      {/* Main Content */}
      <main className="min-w-0 flex-1 p-5 md:p-8">
        {activeTab === "Model Performance" ? (
  <ModelPerformance />
) : activeTab === "Inventory" ? (
  <InventoryPage />
) : activeTab === "Forecasting" ? (
  <ForecastingPage
    dashboard={dashboard}
    selectedFamily={selectedFamily}
    setSelectedFamily={setSelectedFamily}
  />
) : (
  <>


        {/* Header */}
        <header className="mb-10 flex flex-wrap items-center justify-between gap-4">

          <div>
            <h2 className="text-2xl font-bold">
              Dashboard Overview
            </h2>

            <p className="mt-1 text-sm text-slate-400">
              Retail intelligence and demand forecasting
            </p>
          </div>

          <div className="flex items-center gap-4">

            <button
              onClick={fetchDashboard}
              disabled={loading}
              className="rounded-lg border border-slate-700 p-3 text-slate-400 hover:bg-slate-800"
              title="Refresh dashboard"
            >
              <RefreshCw
                size={18}
                className={loading ? "animate-spin" : ""}
              />
            </button>

            <button className="rounded-lg border border-slate-700 p-3 text-slate-400">
              <Search size={18} />
            </button>

            <button className="rounded-lg border border-slate-700 p-3 text-slate-400">
              <Bell size={18} />
            </button>

            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-cyan-500 font-bold text-slate-950">
              D
            </div>

          </div>
        </header>

        {/* Loading */}
        {loading && (
          <div className="mb-6 rounded-xl border border-cyan-500/20 bg-cyan-500/5 p-5 text-cyan-400">
            Loading forecasting data from DemandAI...
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="mb-6 rounded-xl border border-red-500/30 bg-red-500/10 p-5">
            <p className="font-semibold text-red-400">
              Unable to load dashboard data
            </p>

            <p className="mt-2 text-sm text-slate-300">
              {error}
            </p>

            <button
              onClick={fetchDashboard}
              className="mt-4 rounded-lg bg-red-500 px-4 py-2 text-sm font-semibold"
            >
              Try Again
            </button>
          </div>
        )}

        {/* Statistics */}
        <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">

          {stats.map((card) => {
            const Icon = card.icon;

            return (
              <div
                key={card.title}
                className="rounded-xl border border-slate-800 bg-slate-900 p-5"
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm text-slate-400">
                    {card.title}
                  </p>

                  <Icon className="text-cyan-400" size={20} />
                </div>

                <h3 className="mt-5 text-3xl font-bold">
                  {loading ? "..." : card.value}
                </h3>

                <p className="mt-2 text-xs text-slate-500">
                  {card.subtitle}
                </p>
              </div>
            );
          })}

        </section>

        {/* Charts */}
        <section className="mt-8 grid grid-cols-1 gap-6 xl:grid-cols-3">

          <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 xl:col-span-2">

            <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold">
                  Demand Analysis
                </h3>

                <p className="mt-1 text-sm text-slate-400">
                  Historical sales and model-generated forecast
                </p>
              </div>

              <select
  value={selectedStore}
  onChange={(e) => setSelectedStore(Number(e.target.value))}
  className="rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 text-sm text-white outline-none"
>
  {[1, 2, 3, 4, 6, 7, 8, 9, 10, 17, 18, 20, 44, 45, 46, 47, 48, 49].map((store) => (
  <option key={store} value={store}>
    Store {store}
  </option>
))}
</select>
            </div>

            <div className="h-72 w-full">

              <ResponsiveContainer width="100%" height="100%">

                <AreaChart data={chartData}>

                  <defs>
                    <linearGradient
                      id="actualColor"
                      x1="0"
                      y1="0"
                      x2="0"
                      y2="1"
                    >
                      <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
                    </linearGradient>

                    <linearGradient
                      id="predictedColor"
                      x1="0"
                      y1="0"
                      x2="0"
                      y2="1"
                    >
                      <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                    </linearGradient>
                  </defs>

                  <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" />

                  <XAxis
                    dataKey="day"
                    stroke="#94a3b8"
                    tick={{ fontSize: 12 }}
                  />

                  <YAxis
                    stroke="#94a3b8"
                    tick={{ fontSize: 12 }}
                  />

                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0f172a",
                      border: "1px solid #334155",
                      borderRadius: "8px",
                    }}
                  />

                  <Legend />

                  <Area
                    type="monotone"
                    dataKey="actual"
                    name="Historical Sales"
                    stroke="#06b6d4"
                    fill="url(#actualColor)"
                    strokeWidth={2}
                    connectNulls={false}
                  />

                  <Area
                    type="monotone"
                    dataKey="predicted"
                    name="Predicted Demand"
                    stroke="#8b5cf6"
                    fill="url(#predictedColor)"
                    strokeWidth={2}
                    connectNulls={false}
                  />

                </AreaChart>

              </ResponsiveContainer>

            </div>
          </div>

          {/* AI Assistant */}
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">

            <div className="mb-5 flex items-center gap-3">

              <div className="rounded-lg bg-cyan-500/10 p-3">
                <Bot className="text-cyan-400" size={24} />
              </div>

              <div>
                <h3 className="font-semibold">
                  AI Assistant
                </h3>

                <p className="text-xs text-slate-500">
                  Demand intelligence
                </p>
              </div>

            </div>

            <div className="rounded-lg bg-slate-800/70 p-4">

              {loading ? (
                <p className="text-sm text-slate-400">
                  Analyzing demand data...
                </p>
              ) : error ? (
                <p className="text-sm text-red-400">
                  Dashboard data is unavailable.
                </p>
              ) : (
                <>
                  <p className="text-sm leading-6 text-slate-300">
                    Your forecasting engine generated{" "}
                    <span className="font-semibold text-cyan-400">
                      {forecast.length}
                    </span>{" "}
                    forecast records across the selected store.
                  </p>

                  <p className="mt-3 text-sm leading-6 text-slate-300">
                    There are{" "}
                    <span className="font-semibold text-yellow-400">
                      {alerts.length}
                    </span>{" "}
                    inventory alerts requiring attention.
                  </p>
                </>
              )}

            </div>

            <button className="mt-5 flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-500 py-3 font-semibold text-slate-950 hover:bg-cyan-400">
              Explore Insights
              <ArrowUpRight size={18} />
            </button>

          </div>

        </section>

        {/* Inventory */}
        <section className="mt-8 rounded-xl border border-slate-800 bg-slate-900 p-6">

          <div className="flex flex-wrap items-center justify-between gap-3">

            <div className="flex items-center gap-3">
              <Package className="text-cyan-400" size={22} />

              <h3 className="text-lg font-semibold">
                Inventory Optimization
              </h3>
            </div>

            <span className="text-sm text-slate-400">
              {recommendations.length} product categories
            </span>

          </div>

          <div className="mt-6 overflow-x-auto">

            <table className="w-full min-w-[750px] text-left text-sm">

              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="pb-4">Product Family</th>
                  <th className="pb-4">Daily Demand</th>
                  <th className="pb-4">Available Stock</th>
                  <th className="pb-4">Days Cover</th>
                  <th className="pb-4">Order Quantity</th>
                  <th className="pb-4">Risk</th>
                </tr>
              </thead>

              <tbody>

                {recommendations.map((row, index) => (
                  <tr
                    key={`${row.family}-${index}`}
                    className="border-b border-slate-800/70"
                  >

                    <td className="py-4 font-medium text-white">
                      {row.family}
                    </td>

                    <td className="py-4 text-slate-300">
                      {formatNumber(row.avg_daily)}
                    </td>

                    <td className="py-4 text-slate-300">
                      {formatNumber(row.on_hand)}
                    </td>

                    <td className="py-4 text-slate-300">
                      {formatNumber(row.days_of_cover)} days
                    </td>

                    <td className="py-4 font-semibold text-cyan-400">
                      {formatNumber(row.order_qty)}
                    </td>

                    <td className="py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${getRiskStyle(row.risk)}`}
                      >
                        {row.risk}
                      </span>
                    </td>

                  </tr>
                ))}

                {!loading && recommendations.length === 0 && (
                  <tr>
                    <td
                      colSpan="6"
                      className="py-8 text-center text-slate-400"
                    >
                      No inventory recommendations available.
                    </td>
                  </tr>
                )}

              </tbody>

            </table>

          </div>

        </section>

        {/* Alerts */}
        <section className="mt-8 rounded-xl border border-slate-800 bg-slate-900 p-6">

          <div className="mb-5 flex items-center gap-3">
            <AlertTriangle className="text-yellow-400" size={22} />

            <h3 className="text-lg font-semibold">
              Inventory Risk Alerts
            </h3>
          </div>

          {alerts.length > 0 ? (
            <div className="space-y-3">

              {alerts.map((alert, index) => (
                <div
                  key={index}
                  className="rounded-lg border border-slate-800 bg-slate-800/50 p-4"
                >
                  <p className="text-sm leading-6 text-slate-300">
                    {typeof alert === "string"
                      ? alert
                      : JSON.stringify(alert)}
                  </p>
                </div>
              ))}

            </div>
          ) : (
            <p className="text-sm text-slate-400">
              {loading
                ? "Checking inventory risks..."
                : "No inventory alerts available."}
            </p>
          )}

        </section>

        {/* Dataset Notice */}
        {dashboard?.data_note && (
          <div className="mt-8 rounded-lg border border-yellow-500/20 bg-yellow-500/5 p-4">
            <p className="text-xs leading-5 text-yellow-300">
              Data notice: {dashboard.data_note}
            </p>
          </div>
        )}

        <footer className="mt-10 border-t border-slate-800 pt-5 text-center text-xs text-slate-500">
          DemandAI • Intelligent Retail Demand Forecasting
        </footer>
            </>
          )}
      </main>
    </div>
  );
}
function ForecastingPage({ dashboard, selectedFamily, setSelectedFamily }) {

  const forecast = dashboard?.forecast || [];
  const recent = dashboard?.recent || [];

  const families = [...new Set(
    forecast.map((item) => item.family)
  )].sort();

  const filteredForecast = forecast.filter(
    (item) => item.family === selectedFamily
  );

  const filteredRecent = recent.filter(
    (item) => item.family === selectedFamily
  );

  // Combine historical and forecast data by date
  const dateMap = new Map();

  filteredRecent.forEach((item) => {
    const date = String(item.date).slice(0, 10);

    dateMap.set(date, {
      date,
      actual: Number(item.sales),
    });
  });

  filteredForecast.forEach((item) => {
    const date = String(item.date).slice(0, 10);

    const existing = dateMap.get(date) || { date };

    dateMap.set(date, {
      ...existing,
      predicted: Number(item.pred),
      p10: Number(item.p10),
      p90: Number(item.p90),
    });
  });

  const chartData = [...dateMap.values()].sort(
    (a, b) => a.date.localeCompare(b.date)
  );

  const totalDemand = filteredForecast.reduce(
    (sum, item) => sum + Number(item.pred),
    0
  );

  const averageDemand =
    filteredForecast.length > 0
      ? totalDemand / filteredForecast.length
      : 0;

  const totalLower = filteredForecast.reduce(
    (sum, item) => sum + Number(item.p10),
    0
  );

  const totalUpper = filteredForecast.reduce(
    (sum, item) => sum + Number(item.p90),
    0
  );

  return (
    <div className="space-y-8">

      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold">
          Demand Forecasting
        </h2>

        <p className="mt-1 text-sm text-slate-400">
          Machine learning powered demand predictions
        </p>
      </div>

      {/* Category Selector */}
      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

        <label className="mb-3 block text-sm text-slate-400">
          Select Product Category
        </label>

        <select
          value={selectedFamily}
          onChange={(e) => setSelectedFamily(e.target.value)}
          className="w-full rounded-lg border border-slate-700 bg-slate-800 p-3 text-white outline-none focus:border-cyan-400 md:w-80"
        >
          {families.map((family) => (
            <option key={family} value={family}>
              {family}
            </option>
          ))}
        </select>

      </section>

      {/* Forecast KPIs */}
      <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">

        {[
          {
            label: "Predicted 7-Day Demand",
            value: totalDemand.toFixed(1),
          },
          {
            label: "Average Daily Demand",
            value: averageDemand.toFixed(1),
          },
          {
            label: "Lower Estimate (P10)",
            value: totalLower.toFixed(1),
          },
          {
            label: "Upper Estimate (P90)",
            value: totalUpper.toFixed(1),
          },
        ].map((item) => (
          <div
            key={item.label}
            className="rounded-xl border border-slate-800 bg-slate-900 p-5"
          >
            <p className="text-sm text-slate-400">
              {item.label}
            </p>

            <h3 className="mt-3 text-2xl font-bold text-cyan-400">
              {item.value}
            </h3>
          </div>
        ))}

      </section>

      {/* Forecast Chart */}
      <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

        <h3 className="mb-2 text-lg font-semibold">
          Historical vs Predicted Demand
        </h3>

        <p className="mb-6 text-sm text-slate-400">
          Actual sales compared with ML predictions and prediction bounds.
        </p>

        <ResponsiveContainer width="100%" height={380}>
          <ComposedChart data={chartData}>

            <CartesianGrid
              strokeDasharray="3 3"
              stroke="#334155"
            />

            <XAxis
              dataKey="date"
              stroke="#94a3b8"
              tickFormatter={(value) => value.slice(5)}
            />

            <YAxis stroke="#94a3b8" />

            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                border: "1px solid #334155",
                borderRadius: "8px",
              }}
            />

            <Legend />

            <Area
              type="monotone"
              dataKey="p90"
              name="Upper Estimate (P90)"
              stroke="#64748b"
              fill="#64748b"
              fillOpacity={0.12}
              connectNulls={false}
            />

            <Line
              type="monotone"
              dataKey="p10"
              name="Lower Estimate (P10)"
              stroke="#a78bfa"
              dot={false}
              connectNulls={false}
            />

            <Line
              type="monotone"
              dataKey="actual"
              name="Historical Sales"
              stroke="#22c55e"
              strokeWidth={2}
              dot={false}
              connectNulls={false}
            />

            <Line
              type="monotone"
              dataKey="predicted"
              name="Predicted Demand"
              stroke="#22d3ee"
              strokeWidth={3}
              dot={{ r: 4 }}
              connectNulls={false}
            />

          </ComposedChart>
        </ResponsiveContainer>

      </section>

      {/* Forecast Table */}
      <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

        <h3 className="mb-5 text-lg font-semibold">
          Seven-Day Forecast Details
        </h3>

        <div className="overflow-x-auto">

          <table className="w-full text-left text-sm">

            <thead className="border-b border-slate-700 text-slate-400">
              <tr>
                <th className="p-3">Date</th>
                <th className="p-3">Predicted</th>
                <th className="p-3">P10</th>
                <th className="p-3">P90</th>
              </tr>
            </thead>

            <tbody>
              {filteredForecast.map((item) => (
                <tr
                  key={item.date}
                  className="border-b border-slate-800"
                >
                  <td className="p-3">
                    {String(item.date).slice(0, 10)}
                  </td>

                  <td className="p-3 font-semibold text-cyan-400">
                    {Number(item.pred).toFixed(2)}
                  </td>

                  <td className="p-3 text-slate-400">
                    {Number(item.p10).toFixed(2)}
                  </td>

                  <td className="p-3 text-slate-400">
                    {Number(item.p90).toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>

          </table>

        </div>

      </section>

      <p className="text-xs text-yellow-400">
        Data notice: Forecasts use historical Ecuador retail data.
        These are historical model predictions, not live 2026 demand.
      </p>

    </div>
  );
}
function InventoryPage() {
  const [form, setForm] = useState({
    store: 1,
    family: "BEVERAGES",
    on_hand: 500,
    on_order: 100,
    lead_time: 3,
    review_days: 7,
    service: 0.95,
  });

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const families = [
    "AUTOMOTIVE", "BABY CARE", "BEAUTY", "BEVERAGES",
    "BOOKS", "BREAD/BAKERY", "CELEBRATION", "CLEANING",
    "DAIRY", "DELI", "EGGS", "FROZEN FOODS",
    "GROCERY I", "GROCERY II", "HARDWARE",
    "HOME AND KITCHEN I", "HOME AND KITCHEN II",
    "HOME APPLIANCES", "HOME CARE", "LADIESWEAR",
    "LAWN AND GARDEN", "LINGERIE", "LIQUOR,WINE,BEER",
    "MAGAZINES", "MEATS", "PERSONAL CARE",
    "PET SUPPLIES", "PLAYERS AND ELECTRONICS",
    "POULTRY", "PREPARED FOODS", "PRODUCE",
    "SCHOOL AND OFFICE SUPPLIES", "SEAFOOD"
  ];

  const stores = [
    1, 2, 3, 4, 6, 7, 8, 9, 10,
    17, 18, 20, 44, 45, 46, 47, 48, 49
  ];

  const handleChange = (e) => {
    const { name, value } = e.target;

    setForm((prev) => ({
      ...prev,
      [name]: name === "family"
        ? value
        : Number(value),
    }));
  };

  const optimizeInventory = async (e) => {
    e.preventDefault();

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch("/api/inventory/optimize", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(form),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Inventory optimization failed.");
      }

      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const inputClass =
    "w-full rounded-lg border border-slate-700 bg-slate-800 p-3 text-white outline-none focus:border-cyan-400";

  return (
    <div className="space-y-8">

      <div>
        <h2 className="text-2xl font-bold">
          Inventory Optimization
        </h2>
        <p className="mt-1 text-sm text-slate-400">
          Calculate stock requirements and reorder recommendations.
        </p>
      </div>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

        <h3 className="mb-6 text-lg font-semibold">
          Inventory Details
        </h3>

        <form
          onSubmit={optimizeInventory}
          className="grid grid-cols-1 gap-5 md:grid-cols-2"
        >

          <div>
            <label className="mb-2 block text-sm text-slate-400">
              Store
            </label>
            <select
              name="store"
              value={form.store}
              onChange={handleChange}
              className={inputClass}
            >
              {stores.map((store) => (
                <option key={store} value={store}>
                  Store {store}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-2 block text-sm text-slate-400">
              Product Category
            </label>
            <select
              name="family"
              value={form.family}
              onChange={handleChange}
              className={inputClass}
            >
              {families.map((family) => (
                <option key={family} value={family}>
                  {family}
                </option>
              ))}
            </select>
          </div>

          {[
            { label: "Available Stock", name: "on_hand" },
            { label: "Incoming Stock", name: "on_order" },
            { label: "Supplier Lead Time (days)", name: "lead_time" },
            { label: "Review Period (days)", name: "review_days" },
          ].map((field) => (
            <div key={field.name}>
              <label className="mb-2 block text-sm text-slate-400">
                {field.label}
              </label>
              <input
                type="number"
                min="0"
                required
                name={field.name}
                value={form[field.name]}
                onChange={handleChange}
                className={inputClass}
              />
            </div>
          ))}

          <div>
            <label className="mb-2 block text-sm text-slate-400">
              Service Level
            </label>
            <select
              name="service"
              value={form.service}
              onChange={handleChange}
              className={inputClass}
            >
              <option value={0.90}>90%</option>
              <option value={0.95}>95%</option>
              <option value={0.99}>99%</option>
            </select>
          </div>

          <div className="flex items-end">
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-cyan-500 p-3 font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-50"
            >
              {loading ? "Calculating..." : "Optimize Inventory"}
            </button>
          </div>

        </form>
      </section>

      {error && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-red-400">
          {error}
        </div>
      )}

      {result && result.recommendations.map((item) => (
        <section
          key={item.family}
          className="space-y-5 rounded-xl border border-slate-800 bg-slate-900 p-6"
        >

          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-lg font-semibold">
              {item.family} — Recommendation
            </h3>

            <span className={`rounded-full px-4 py-2 text-sm font-bold ${
              item.risk === "HIGH"
                ? "bg-red-500/10 text-red-400"
                : item.risk === "MEDIUM"
                ? "bg-yellow-500/10 text-yellow-400"
                : "bg-green-500/10 text-green-400"
            }`}>
              {item.risk} RISK
            </span>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">

            {[
              ["Average Daily Demand", item.avg_daily],
              ["Days of Stock Cover", item.days_of_cover],
              ["Safety Stock", item.safety_stock],
              ["Target Stock", item.target_stock],
              ["Available Stock", item.on_hand],
              ["Recommended Order", item.order_qty],
            ].map(([label, value]) => (
              <div
                key={label}
                className="rounded-lg border border-slate-800 bg-slate-800/60 p-4"
              >
                <p className="text-sm text-slate-400">{label}</p>
                <p className="mt-2 text-2xl font-bold text-cyan-400">
                  {Number(value).toFixed(1)}
                </p>
              </div>
            ))}

          </div>

          {result.alerts?.map((alert, index) => (
            <p
              key={index}
              className="rounded-lg border border-yellow-500/20 bg-yellow-500/5 p-4 text-sm text-yellow-300"
            >
              {alert}
            </p>
          ))}

        </section>
      ))}

    </div>
  );
}
function ModelPerformance() {
  const bestModel = modelResults.reduce(
    (best, current) =>
      current.wape < best.wape ? current : best
  );

  const improved = familyResults.filter(
    (item) => item.gain > 0
  ).length;

  const worsened = familyResults.filter(
    (item) => item.gain < 0
  ).length;

  return (
    <div className="space-y-8">

      <div>
        <h2 className="text-2xl font-bold">
          Model Performance
        </h2>
        <p className="mt-1 text-sm text-slate-400">
          Evaluation results and forecasting quality
        </p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">

        {[
          { label: "Best Model", value: bestModel.model },
          { label: "MAE", value: bestModel.mae.toFixed(2) },
          { label: "RMSE", value: bestModel.rmse.toFixed(2) },
          { label: "WAPE", value: `${bestModel.wape.toFixed(2)}%` },
        ].map((item) => (
          <div
            key={item.label}
            className="rounded-xl border border-slate-800 bg-slate-900 p-5"
          >
            <p className="text-sm text-slate-400">
              {item.label}
            </p>
            <h3 className="mt-3 text-2xl font-bold text-cyan-400">
              {item.value}
            </h3>
          </div>
        ))}

      </div>

      {/* Model Comparison */}
      <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

        <h3 className="mb-6 text-lg font-semibold">
          Model Comparison — WAPE
        </h3>

        <ResponsiveContainer width="100%" height={320}>
          <BarChart data={modelResults}>
  <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
  <XAxis dataKey="model" stroke="#94a3b8" />
  <YAxis stroke="#94a3b8" />
  <Tooltip />
  <Legend />

  <Bar
  dataKey="wape"
  name="WAPE (%)"
  radius={[6, 6, 0, 0]}
>
  {modelResults.map((entry) => (
    <Cell
      key={entry.model}
      fill={entry.model === "+ Events" ? "#22d3ee" : "#475569"}
    />
  ))}
</Bar>
</BarChart>
        </ResponsiveContainer>

      </section>

      {/* Product Family Analysis */}
      <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

        <h3 className="text-lg font-semibold">
          Product Family Performance
        </h3>

        <p className="mb-5 mt-1 text-sm text-slate-400">
          POS-only versus full model WAPE comparison
        </p>

        <div className="mb-5 grid grid-cols-2 gap-4">
          <div className="rounded-lg bg-green-500/10 p-4">
            <p className="text-sm text-green-400">
              Categories improved
            </p>
            <p className="mt-2 text-2xl font-bold">
              {improved}
            </p>
          </div>

          <div className="rounded-lg bg-red-500/10 p-4">
            <p className="text-sm text-red-400">
              Categories worsened
            </p>
            <p className="mt-2 text-2xl font-bold">
              {worsened}
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">

            <thead className="text-slate-400">
              <tr className="border-b border-slate-700">
                <th className="p-3">Product Family</th>
                <th className="p-3">POS WAPE</th>
                <th className="p-3">Full WAPE</th>
                <th className="p-3">Gain (pp)</th>
              </tr>
            </thead>

            <tbody>
              {familyResults.map((item) => (
                <tr
                  key={item.family}
                  className="border-b border-slate-800"
                >
                  <td className="p-3">{item.family}</td>
                  <td className="p-3">{item.pos.toFixed(2)}%</td>
                  <td className="p-3">{item.full.toFixed(2)}%</td>
                  <td className={`p-3 font-semibold ${
                    item.gain > 0
                      ? "text-green-400"
                      : item.gain < 0
                      ? "text-red-400"
                      : "text-slate-400"
                  }`}>
                    {item.gain > 0 ? "+" : ""}
                    {item.gain.toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>

          </table>
        </div>

      </section>

      {/* Prediction Interval */}
      <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

        <h3 className="text-lg font-semibold">
          Prediction Interval Coverage
        </h3>

        <div className="mt-5 flex items-center justify-between">
          <span className="text-slate-400">
            Actual coverage
          </span>
          <span className="text-2xl font-bold text-cyan-400">
            82.02%
          </span>
        </div>

        <div className="mt-3 h-3 overflow-hidden rounded-full bg-slate-700">
          <div
            className="h-full rounded-full bg-cyan-400"
            style={{ width: "82.02%" }}
          />
        </div>

        <p className="mt-3 text-xs text-slate-400">
          P10–P90 prediction interval coverage on validation data.
          Target: approximately 80%.
        </p>

      </section>

      <div className="rounded-lg border border-yellow-500/20 bg-yellow-500/5 p-4">
        <p className="text-xs leading-5 text-yellow-300">
          Evaluation results are from historical Ecuadorian retail data.
          Product-family comparison uses POS-only versus full model.
        </p>
      </div>

    </div>
  );
}
export default App;