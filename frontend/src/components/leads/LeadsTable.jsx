import { useNavigate } from "react-router-dom";
import Badge from "../ui/Badge.jsx";
import EmptyState from "../ui/EmptyState.jsx";
import { Inbox } from "lucide-react";
import { formatCurrency, formatDate, formatScore } from "../../utils/format.js";

const COLUMNS_FULL = ["company", "industry", "requirement", "budget", "location", "score", "priority", "status", "created"];

export default function LeadsTable({ leads, columns = COLUMNS_FULL, emptyMessage }) {
  const navigate = useNavigate();

  if (!leads || leads.length === 0) {
    return (
      <EmptyState
        icon={Inbox}
        title="No leads found"
        description={emptyMessage || "Try adjusting your filters or create a new lead."}
      />
    );
  }

  const show = (col) => columns.includes(col);

  return (
    // No negative margins here - the table is self-contained (cells carry
    // their own px-5 padding). Parent Cards should NOT add horizontal
    // padding around this component, or content will be double-inset.
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-slate-500 border-b border-slate-200">
            {show("company") && <th className="font-medium px-5 py-2.5">Company</th>}
            {show("industry") && <th className="font-medium px-5 py-2.5">Industry</th>}
            {show("requirement") && <th className="font-medium px-5 py-2.5">Requirement</th>}
            {show("budget") && <th className="font-medium px-5 py-2.5">Budget</th>}
            {show("location") && <th className="font-medium px-5 py-2.5">Location</th>}
            {show("score") && <th className="font-medium px-5 py-2.5">Score</th>}
            {show("priority") && <th className="font-medium px-5 py-2.5">Priority</th>}
            {show("status") && <th className="font-medium px-5 py-2.5">Status</th>}
            {show("created") && <th className="font-medium px-5 py-2.5">Created</th>}
          </tr>
        </thead>
        <tbody>
          {leads.map((lead) => (
            <tr
              key={lead.id}
              onClick={() => navigate(`/leads/${lead.id}`)}
              className="border-b border-slate-100 hover:bg-slate-50 cursor-pointer transition-colors"
            >
              {show("company") && (
                <td className="px-5 py-3 font-medium text-slate-900 whitespace-nowrap">
                  {lead.company_name}
                </td>
              )}
              {show("industry") && <td className="px-5 py-3 text-slate-600">{lead.industry}</td>}
              {show("requirement") && (
                <td className="px-5 py-3 text-slate-600 max-w-[240px] truncate">{lead.requirement}</td>
              )}
              {show("budget") && (
                <td className="px-5 py-3 text-slate-600 whitespace-nowrap">{formatCurrency(lead.budget)}</td>
              )}
              {show("location") && <td className="px-5 py-3 text-slate-600">{lead.location}</td>}
              {show("score") && (
                <td className="px-5 py-3 font-medium text-slate-900">{formatScore(lead.lead_score)}</td>
              )}
              {show("priority") && (
                <td className="px-5 py-3">
                  {lead.priority ? <Badge variant={lead.priority}>{lead.priority}</Badge> : "—"}
                </td>
              )}
              {show("status") && (
                <td className="px-5 py-3">
                  <Badge variant={lead.status}>{lead.status}</Badge>
                </td>
              )}
              {show("created") && (
                <td className="px-5 py-3 text-slate-500 whitespace-nowrap">{formatDate(lead.created_at)}</td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
