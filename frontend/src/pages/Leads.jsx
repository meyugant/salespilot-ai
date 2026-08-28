import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Search, ChevronLeft, ChevronRight } from "lucide-react";
import Layout from "../components/layout/Layout.jsx";
import Card from "../components/ui/Card.jsx";
import Button from "../components/ui/Button.jsx";
import Spinner from "../components/ui/Spinner.jsx";
import ErrorState from "../components/ui/ErrorState.jsx";
import LeadsTable from "../components/leads/LeadsTable.jsx";
import useFetch from "../hooks/useFetch.js";
import { leadsApi } from "../services/api.js";

const INDUSTRIES = [
  "Manufacturing", "IT Services", "Retail", "Healthcare", "Education",
  "Logistics", "Hospitality", "Construction", "Finance", "E-commerce",
];
const LOCATIONS = [
  "Mumbai", "Delhi", "Bengaluru", "Pune", "Hyderabad",
  "Chennai", "Ahmedabad", "Kolkata", "Jaipur", "Surat",
];
const PRIORITIES = ["HIGH", "MEDIUM", "LOW"];
const STATUSES = ["NEW", "ANALYZED", "CONTACTED", "WON", "LOST"];

function Select({ value, onChange, options, placeholder }) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="border border-slate-300 rounded-lg text-sm px-3 py-2 text-slate-700 bg-white focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
    >
      <option value="">{placeholder}</option>
      {options.map((opt) => (
        <option key={opt} value={opt}>
          {opt}
        </option>
      ))}
    </select>
  );
}

export default function Leads() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [industry, setIndustry] = useState("");
  const [location, setLocation] = useState("");
  const [priority, setPriority] = useState("");
  const [status, setStatus] = useState("");
  const pageSize = 10;

  const params = useMemo(
    () => ({
      page,
      page_size: pageSize,
      search: search || undefined,
      industry: industry || undefined,
      location: location || undefined,
      priority: priority || undefined,
      status: status || undefined,
    }),
    [page, search, industry, location, priority, status]
  );

  const { data, loading, error, reload } = useFetch(
    () => leadsApi.list(params),
    [page, search, industry, location, priority, status]
  );

  function resetFilters() {
    setSearch("");
    setIndustry("");
    setLocation("");
    setPriority("");
    setStatus("");
    setPage(1);
  }

  const totalPages = data ? Math.max(1, Math.ceil(data.total / pageSize)) : 1;

  return (
    <Layout title="Leads">
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="relative flex-1 min-w-[220px] max-w-sm">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              placeholder="Search company or requirement..."
              className="w-full border border-slate-300 rounded-lg pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
            />
          </div>
          <Link to="/leads/new">
            <Button>
              <Plus className="w-4 h-4" />
              New Lead
            </Button>
          </Link>
        </div>

        <Card padded={false} className="p-4">
          <div className="flex flex-wrap items-center gap-2">
            <Select value={industry} onChange={(v) => { setIndustry(v); setPage(1); }} options={INDUSTRIES} placeholder="All Industries" />
            <Select value={location} onChange={(v) => { setLocation(v); setPage(1); }} options={LOCATIONS} placeholder="All Locations" />
            <Select value={priority} onChange={(v) => { setPriority(v); setPage(1); }} options={PRIORITIES} placeholder="All Priorities" />
            <Select value={status} onChange={(v) => { setStatus(v); setPage(1); }} options={STATUSES} placeholder="All Statuses" />
            {(search || industry || location || priority || status) && (
              <Button variant="ghost" onClick={resetFilters}>
                Clear filters
              </Button>
            )}
          </div>
        </Card>

        <Card padded={false} className="pt-4 overflow-hidden">
          {loading && <Spinner label="Loading leads..." />}
          {!loading && error && <ErrorState message={error} onRetry={reload} />}
          {!loading && !error && (
            <>
              <LeadsTable leads={data?.items} />
              {data && data.total > 0 && (
                <div className="flex flex-wrap items-center justify-between gap-2 px-5 py-3 border-t border-slate-100">
                  <p className="text-sm text-slate-500">
                    Showing {(page - 1) * pageSize + 1}-{Math.min(page * pageSize, data.total)} of {data.total} leads
                  </p>
                  <div className="flex items-center gap-1">
                    <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                      <ChevronLeft className="w-4 h-4" />
                    </Button>
                    <span className="text-sm text-slate-600 px-2">
                      Page {page} of {totalPages}
                    </span>
                    <Button variant="secondary" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>
                      <ChevronRight className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </Card>
      </div>
    </Layout>
  );
}
