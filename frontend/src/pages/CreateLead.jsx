import { useState } from "react";
import { useNavigate } from "react-router-dom";
import Layout from "../components/layout/Layout.jsx";
import Card from "../components/ui/Card.jsx";
import Button from "../components/ui/Button.jsx";
import { leadsApi } from "../services/api.js";

const FIELD_CLASS =
  "w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500";

function Field({ label, children, required }) {
  return (
    <div>
      <label className="block text-sm font-medium text-slate-700 mb-1.5">
        {label} {required && <span className="text-red-500">*</span>}
      </label>
      {children}
    </div>
  );
}

const EMPTY_FORM = {
  company_name: "",
  contact_name: "",
  industry: "",
  location: "",
  requirement: "",
  budget: "",
  quantity: "",
  additional_info: "",
};

export default function CreateLead() {
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  function update(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);

    if (!form.company_name || !form.industry || !form.location || !form.requirement) {
      setError("Please fill in all required fields.");
      return;
    }

    setSubmitting(true);
    try {
      const lead = await leadsApi.create({
        ...form,
        contact_name: form.contact_name || null,
        budget: form.budget ? Number(form.budget) : null,
        quantity: form.quantity ? Number(form.quantity) : null,
        additional_info: form.additional_info || null,
      });
      // Analyze immediately so the user lands on a page with AI results
      // ready (or a clear "analysis failed" message if the LLM call fails).
      try {
        await leadsApi.analyze(lead.id);
      } catch {
        // Non-fatal: lead was created, analysis can be retried from the detail page.
      }
      navigate(`/leads/${lead.id}`);
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not create lead. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Layout title="Create Lead">
      <Card className="max-w-2xl">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="Company Name" required>
              <input
                className={FIELD_CLASS}
                value={form.company_name}
                onChange={(e) => update("company_name", e.target.value)}
                placeholder="ABC Manufacturing Pvt Ltd"
              />
            </Field>
            <Field label="Contact Name">
              <input
                className={FIELD_CLASS}
                value={form.contact_name}
                onChange={(e) => update("contact_name", e.target.value)}
                placeholder="Rahul Sharma"
              />
            </Field>
            <Field label="Industry" required>
              <input
                className={FIELD_CLASS}
                value={form.industry}
                onChange={(e) => update("industry", e.target.value)}
                placeholder="Manufacturing"
              />
            </Field>
            <Field label="Location" required>
              <input
                className={FIELD_CLASS}
                value={form.location}
                onChange={(e) => update("location", e.target.value)}
                placeholder="Mumbai"
              />
            </Field>
          </div>

          <Field label="Requirement" required>
            <textarea
              className={FIELD_CLASS}
              rows={3}
              value={form.requirement}
              onChange={(e) => update("requirement", e.target.value)}
              placeholder="Need 500 office chairs for a new office."
            />
          </Field>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="Budget (INR)">
              <input
                type="number"
                min="0"
                className={FIELD_CLASS}
                value={form.budget}
                onChange={(e) => update("budget", e.target.value)}
                placeholder="700000"
              />
            </Field>
            <Field label="Quantity">
              <input
                type="number"
                min="0"
                className={FIELD_CLASS}
                value={form.quantity}
                onChange={(e) => update("quantity", e.target.value)}
                placeholder="500"
              />
            </Field>
          </div>

          <Field label="Additional Information">
            <textarea
              className={FIELD_CLASS}
              rows={2}
              value={form.additional_info}
              onChange={(e) => update("additional_info", e.target.value)}
              placeholder="Anything else relevant - timeline, delivery constraints, etc."
            />
          </Field>

          {error && <p className="text-sm text-red-600">{error}</p>}

          <div className="flex items-center gap-3 pt-2">
            <Button type="submit" disabled={submitting}>
              {submitting ? "Analyzing lead..." : "Analyze Lead"}
            </Button>
            <Button type="button" variant="secondary" onClick={() => navigate("/leads")} disabled={submitting}>
              Cancel
            </Button>
          </div>
        </form>
      </Card>
    </Layout>
  );
}
