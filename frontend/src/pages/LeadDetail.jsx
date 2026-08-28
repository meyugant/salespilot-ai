import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import {
  ArrowLeft,
  Sparkles,
  AlertCircle,
  Factory,
  ThumbsUp,
  ThumbsDown,
  ArrowRight,
  ListChecks,
  Tag,
} from "lucide-react";
import Layout from "../components/layout/Layout.jsx";
import Card from "../components/ui/Card.jsx";
import Badge from "../components/ui/Badge.jsx";
import Button from "../components/ui/Button.jsx";
import Spinner from "../components/ui/Spinner.jsx";
import ErrorState from "../components/ui/ErrorState.jsx";
import SupplierCard from "../components/leads/SupplierCard.jsx";
import useFetch from "../hooks/useFetch.js";
import { leadsApi } from "../services/api.js";
import { formatCurrency, formatDate } from "../utils/format.js";

function scoreColor(score) {
  if (score === null || score === undefined) return "text-slate-400";
  if (score >= 8) return "text-red-600";
  if (score >= 5) return "text-amber-600";
  return "text-slate-500";
}

export default function LeadDetail() {
  const { id } = useParams();
  const { data: lead, loading, error, reload } = useFetch(() => leadsApi.get(id), [id]);
  const [analyzing, setAnalyzing] = useState(false);
  const [analyzeError, setAnalyzeError] = useState(null);

  // Supplier recommendation: figures out the product category from the
  // requirement text, then searches real suppliers in that category and
  // location, then asks the AI to explain the pick using only that real
  // data (see backend/app/ai/supplier_recommendation.py). Triggered by a
  // button rather than automatically, since it makes an LLM call.
  const [recommendation, setRecommendation] = useState(null);
  const [recommending, setRecommending] = useState(false);
  const [recommendError, setRecommendError] = useState(null);

  async function handleRecommendSuppliers() {
    setRecommending(true);
    setRecommendError(null);
    try {
      const result = await leadsApi.recommendSuppliers(id);
      setRecommendation(result);
    } catch (err) {
      setRecommendError(err?.response?.data?.detail || "Could not get supplier recommendations. Please try again.");
    } finally {
      setRecommending(false);
    }
  }

  // Analysis details (summary, requirements, recommended action, factors)
  // live in their own table/endpoint (see backend/app/models/lead_analysis.py) -
  // fetched separately from the lead itself, only once the lead has a score.
  const [analysis, setAnalysis] = useState(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);

  useEffect(() => {
    if (lead?.lead_score === null || lead?.lead_score === undefined) {
      setAnalysis(null);
      return;
    }
    setAnalysisLoading(true);
    leadsApi
      .getAnalysis(id)
      .then(setAnalysis)
      .catch(() => setAnalysis(null))
      .finally(() => setAnalysisLoading(false));
  }, [id, lead?.lead_score]);

  async function handleAnalyze() {
    setAnalyzing(true);
    setAnalyzeError(null);
    try {
      await leadsApi.analyze(id);
      reload();
    } catch (err) {
      setAnalyzeError(err?.response?.data?.detail || "Analysis failed. Please try again.");
    } finally {
      setAnalyzing(false);
    }
  }

  if (loading) {
    return (
      <Layout title="Lead Details">
        <Spinner label="Loading lead..." />
      </Layout>
    );
  }

  if (error) {
    return (
      <Layout title="Lead Details">
        <ErrorState message={error} onRetry={reload} />
      </Layout>
    );
  }

  return (
    <Layout title="Lead Details">
      <div className="space-y-4">
        <Link to="/leads" className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-700">
          <ArrowLeft className="w-4 h-4" /> Back to Leads
        </Link>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Lead information */}
          <Card className="lg:col-span-2">
            <div className="flex items-start justify-between mb-4">
              <div>
                <h2 className="text-lg font-semibold text-slate-900">{lead.company_name}</h2>
                <p className="text-sm text-slate-500">{lead.contact_name || "No contact name provided"}</p>
              </div>
              <Badge variant={lead.status}>{lead.status}</Badge>
            </div>

            <dl className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm mb-4">
              <div>
                <dt className="text-slate-400">Industry</dt>
                <dd className="text-slate-800 font-medium">{lead.industry}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Location</dt>
                <dd className="text-slate-800 font-medium">{lead.location}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Budget</dt>
                <dd className="text-slate-800 font-medium">{formatCurrency(lead.budget)}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Quantity</dt>
                <dd className="text-slate-800 font-medium">{lead.quantity ?? "—"}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Created</dt>
                <dd className="text-slate-800 font-medium">{formatDate(lead.created_at)}</dd>
              </div>
            </dl>

            <div className="border-t border-slate-100 pt-4">
              <p className="text-sm text-slate-400 mb-1">Requirement</p>
              <p className="text-sm text-slate-700">{lead.requirement}</p>
            </div>

            {lead.additional_info && (
              <div className="border-t border-slate-100 pt-4 mt-4">
                <p className="text-sm text-slate-400 mb-1">Additional Information</p>
                <p className="text-sm text-slate-700">{lead.additional_info}</p>
              </div>
            )}
          </Card>

          {/* AI score */}
          <Card className="flex flex-col items-center justify-center text-center">
            <p className="text-sm text-slate-400 mb-1">AI Lead Score</p>
            {lead.lead_score !== null ? (
              <>
                <p className={`text-5xl font-bold ${scoreColor(lead.lead_score)}`}>
                  {lead.lead_score.toFixed(1)}
                  <span className="text-lg text-slate-400"> / 10</span>
                </p>
                <div className="mt-3">
                  <Badge variant={lead.priority}>{lead.priority} PRIORITY</Badge>
                </div>
              </>
            ) : (
              <p className="text-sm text-slate-400 py-4">Not analyzed yet</p>
            )}

            <Button className="mt-5 w-full" onClick={handleAnalyze} disabled={analyzing}>
              <Sparkles className="w-4 h-4" />
              {analyzing ? "Analyzing lead..." : lead.lead_score !== null ? "Re-analyze Lead" : "Analyze Lead"}
            </Button>
            {analyzeError && <p className="text-xs text-red-500 mt-2">{analyzeError}</p>}
            <p className="text-xs text-slate-400 mt-3 leading-relaxed">
              This is an AI-assisted prioritization score, not a scientifically
              precise measurement.
            </p>
          </Card>
        </div>

        {/* AI analysis details: summary, extracted requirements, recommended
            action, and the explainability breakdown (why this score). */}
        {analysisLoading && (
          <Card>
            <Spinner label="Loading AI analysis..." />
          </Card>
        )}

        {!analysisLoading && analysis && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <Card>
              <h3 className="text-sm font-semibold text-slate-900 mb-3">AI Summary</h3>
              <p className="text-sm text-slate-700 leading-relaxed">{analysis.reasoning_summary}</p>

              <div className="border-t border-slate-100 mt-4 pt-4">
                <div className="flex items-center gap-1.5 mb-2">
                  <ListChecks className="w-4 h-4 text-slate-400" />
                  <p className="text-sm font-medium text-slate-800">Extracted Requirements</p>
                </div>
                <ul className="space-y-1">
                  {analysis.requirements.map((req, i) => (
                    <li key={i} className="text-sm text-slate-600 pl-1">
                      • {req}
                    </li>
                  ))}
                </ul>
                {analysis.estimated_deal_value !== null && (
                  <p className="text-sm text-slate-600 mt-2">
                    Estimated deal value: <span className="font-medium text-slate-800">{formatCurrency(analysis.estimated_deal_value)}</span>
                  </p>
                )}
              </div>

              <div className="border-t border-slate-100 mt-4 pt-4">
                <div className="flex items-center gap-1.5 mb-1.5">
                  <ArrowRight className="w-4 h-4 text-brand-500" />
                  <p className="text-sm font-medium text-slate-800">Recommended Action</p>
                </div>
                <p className="text-sm text-slate-700">{analysis.recommended_action}</p>
              </div>
            </Card>

            <Card>
              <h3 className="text-sm font-semibold text-slate-900 mb-1">Why this score?</h3>
              <p className="text-xs text-slate-400 mb-3">
                AI-assisted prioritization score, not a scientifically precise measurement.
              </p>

              {analysis.positive_factors.length > 0 && (
                <div className="mb-4">
                  {analysis.positive_factors.map((factor, i) => (
                    <div key={i} className="flex items-start gap-2 text-sm text-emerald-700 mb-1.5">
                      <ThumbsUp className="w-4 h-4 mt-0.5 flex-shrink-0" />
                      <span>{factor}</span>
                    </div>
                  ))}
                </div>
              )}

              {analysis.concerns.length > 0 && (
                <div>
                  {analysis.concerns.map((concern, i) => (
                    <div key={i} className="flex items-start gap-2 text-sm text-amber-700 mb-1.5">
                      <ThumbsDown className="w-4 h-4 mt-0.5 flex-shrink-0" />
                      <span>{concern}</span>
                    </div>
                  ))}
                </div>
              )}

              <div className="border-t border-slate-100 mt-4 pt-3 flex items-center justify-between text-xs text-slate-400">
                <span>Model confidence</span>
                <span className="font-medium text-slate-600">{Math.round(analysis.confidence * 100)}%</span>
              </div>
            </Card>
          </div>
        )}

        {/* Suggested suppliers */}
        <Card>
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Factory className="w-4 h-4 text-slate-400" />
              <h3 className="text-sm font-semibold text-slate-900">Suggested Suppliers</h3>
            </div>
            <Button variant="secondary" onClick={handleRecommendSuppliers} disabled={recommending}>
              <Sparkles className="w-4 h-4" />
              {recommending ? "Finding suppliers..." : recommendation ? "Refresh" : "Find Suppliers"}
            </Button>
          </div>

          {recommendError && <p className="text-sm text-red-500 mb-3">{recommendError}</p>}

          {!recommendation && !recommending && (
            <p className="text-sm text-slate-400 flex items-center gap-1.5">
              <AlertCircle className="w-4 h-4" />
              Click "Find Suppliers" to search real suppliers matching this lead's requirement.
            </p>
          )}

          {recommendation && (
            <div>
              <div className="flex items-center gap-1.5 mb-3">
                <Tag className="w-3.5 h-3.5 text-slate-400" />
                <span className="text-xs text-slate-500">
                  Detected category: <span className="font-medium text-slate-700">{recommendation.detected_category}</span>
                </span>
              </div>

              {recommendation.suppliers.length > 0 ? (
                <>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-4">
                    {recommendation.suppliers.map((s) => (
                      <SupplierCard key={s.id} supplier={s} />
                    ))}
                  </div>
                  <p className="text-sm text-slate-600 bg-slate-50 rounded-lg p-3">{recommendation.explanation}</p>
                </>
              ) : (
                <p className="text-sm text-slate-400">{recommendation.explanation}</p>
              )}
            </div>
          )}
        </Card>
      </div>
    </Layout>
  );
}
