import { useState } from "react";
import { Star } from "lucide-react";
import Layout from "../components/layout/Layout.jsx";
import Card from "../components/ui/Card.jsx";
import Spinner from "../components/ui/Spinner.jsx";
import ErrorState from "../components/ui/ErrorState.jsx";
import EmptyState from "../components/ui/EmptyState.jsx";
import { Factory } from "lucide-react";
import useFetch from "../hooks/useFetch.js";
import { suppliersApi } from "../services/api.js";

export default function Suppliers() {
  const [industry, setIndustry] = useState("");
  const { data, loading, error, reload } = useFetch(
    () => suppliersApi.list({ industry: industry || undefined }),
    [industry]
  );

  const industries = [...new Set((data?.items || []).map((s) => s.industry))];

  return (
    <Layout title="Suppliers">
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <p className="text-sm text-slate-500">
            Demo supplier directory used for AI-driven supplier recommendations.
          </p>
          <select
            value={industry}
            onChange={(e) => setIndustry(e.target.value)}
            className="border border-slate-300 rounded-lg text-sm px-3 py-2 bg-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option value="">All Categories</option>
            {industries.map((i) => (
              <option key={i} value={i}>{i}</option>
            ))}
          </select>
        </div>

        {loading && <Spinner label="Loading suppliers..." />}
        {!loading && error && <ErrorState message={error} onRetry={reload} />}

        {!loading && !error && (
          <>
            {(!data || data.items.length === 0) ? (
              <Card>
                <EmptyState icon={Factory} title="No suppliers found" />
              </Card>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {data.items.map((s) => (
                  <Card key={s.id}>
                    <div className="flex items-start justify-between">
                      <div>
                        <p className="font-medium text-slate-900">{s.name}</p>
                        <p className="text-xs text-slate-400 mt-0.5">{s.industry}</p>
                      </div>
                      <div className="flex items-center gap-1 text-amber-500 text-sm font-medium">
                        <Star className="w-3.5 h-3.5 fill-amber-400 text-amber-400" />
                        {s.rating.toFixed(1)}
                      </div>
                    </div>
                    <dl className="mt-3 grid grid-cols-2 gap-2 text-xs text-slate-500">
                      <div>
                        <dt className="text-slate-400">Location</dt>
                        <dd className="text-slate-700 font-medium">{s.location}</dd>
                      </div>
                      <div>
                        <dt className="text-slate-400">Delivery</dt>
                        <dd className="text-slate-700 font-medium">{s.average_delivery_days} days</dd>
                      </div>
                      <div>
                        <dt className="text-slate-400">MOQ</dt>
                        <dd className="text-slate-700 font-medium">{s.minimum_order_quantity} units</dd>
                      </div>
                      <div>
                        <dt className="text-slate-400">Bulk discount</dt>
                        <dd className="text-slate-700 font-medium">{s.bulk_discount_percent}%</dd>
                      </div>
                    </dl>
                  </Card>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </Layout>
  );
}
