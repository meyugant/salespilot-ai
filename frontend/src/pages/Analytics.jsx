import { Users, TrendingUp, Gauge, Wallet } from "lucide-react";
import Layout from "../components/layout/Layout.jsx";
import Spinner from "../components/ui/Spinner.jsx";
import ErrorState from "../components/ui/ErrorState.jsx";
import KpiCard from "../components/dashboard/KpiCard.jsx";
import PriorityChart from "../components/dashboard/PriorityChart.jsx";
import BarBreakdown from "../components/dashboard/BarBreakdown.jsx";
import useFetch from "../hooks/useFetch.js";
import { analyticsApi } from "../services/api.js";
import { formatCurrency, formatScore } from "../utils/format.js";

export default function Analytics() {
  const { data, loading, error, reload } = useFetch(() => analyticsApi.overview(), []);

  return (
    <Layout title="Analytics">
      {loading && <Spinner label="Loading analytics..." />}
      {!loading && error && <ErrorState message={error} onRetry={reload} />}

      {!loading && !error && data && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <KpiCard label="Total Leads" value={data.total_leads} icon={Users} accent="brand" />
            <KpiCard label="High Priority" value={data.high_priority} icon={TrendingUp} accent="red" />
            <KpiCard
              label="Avg Lead Score"
              value={data.avg_lead_score !== null ? formatScore(data.avg_lead_score) : "—"}
              icon={Gauge}
              accent="emerald"
            />
            <KpiCard
              label="Total Potential Value"
              value={formatCurrency(data.total_potential_deal_value)}
              icon={Wallet}
              accent="amber"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <PriorityChart high={data.high_priority} medium={data.medium_priority} low={data.low_priority} />
            <div className="lg:col-span-2">
              <BarBreakdown title="Leads by Industry" data={data.leads_by_industry} color="#3b82f6" />
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <BarBreakdown title="Leads by Location" data={data.leads_by_location} color="#6366f1" />
            <BarBreakdown
              title="Potential Deal Value by Industry"
              data={data.deal_value_by_industry}
              color="#10b981"
              valueFormatter={formatCurrency}
            />
          </div>
        </div>
      )}
    </Layout>
  );
}
