import { Users, TrendingUp, Gauge } from "lucide-react";
import Layout from "../components/layout/Layout.jsx";
import Card from "../components/ui/Card.jsx";
import Spinner from "../components/ui/Spinner.jsx";
import ErrorState from "../components/ui/ErrorState.jsx";
import KpiCard from "../components/dashboard/KpiCard.jsx";
import PriorityChart from "../components/dashboard/PriorityChart.jsx";
import LeadsTable from "../components/leads/LeadsTable.jsx";
import useFetch from "../hooks/useFetch.js";
import { analyticsApi, leadsApi } from "../services/api.js";
import { formatScore } from "../utils/format.js";

export default function Dashboard() {
  const overview = useFetch(() => analyticsApi.overview(), []);
  const recentLeads = useFetch(() => leadsApi.list({ page: 1, page_size: 6 }), []);

  const loading = overview.loading || recentLeads.loading;
  const error = overview.error || recentLeads.error;

  return (
    <Layout title="Dashboard">
      {loading && <Spinner label="Loading dashboard..." />}

      {!loading && error && (
        <ErrorState message={error} onRetry={() => { overview.reload(); recentLeads.reload(); }} />
      )}

      {!loading && !error && overview.data && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <KpiCard label="Total Leads" value={overview.data.total_leads} icon={Users} accent="brand" />
            <KpiCard label="High Priority" value={overview.data.high_priority} icon={TrendingUp} accent="red" />
            <KpiCard
              label="Avg Lead Score"
              value={overview.data.avg_lead_score !== null ? formatScore(overview.data.avg_lead_score) : "—"}
              icon={Gauge}
              accent="emerald"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="lg:col-span-1">
              <PriorityChart
                high={overview.data.high_priority}
                medium={overview.data.medium_priority}
                low={overview.data.low_priority}
              />
            </div>

            <Card padded={false} className="lg:col-span-2 pt-5 overflow-hidden">
              <div className="flex items-center justify-between mb-2 px-5">
                <h3 className="text-sm font-semibold text-slate-900">Recent Leads</h3>
                <a href="/leads" className="text-sm text-brand-600 hover:text-brand-700 font-medium">
                  View all
                </a>
              </div>
              <LeadsTable
                leads={recentLeads.data?.items}
                columns={["company", "requirement", "score", "status"]}
              />
            </Card>
          </div>
        </div>
      )}
    </Layout>
  );
}
