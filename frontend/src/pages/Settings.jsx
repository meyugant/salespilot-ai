import Layout from "../components/layout/Layout.jsx";
import Card from "../components/ui/Card.jsx";

export default function Settings() {
  return (
    <Layout title="Settings">
      <Card className="max-w-xl">
        <h3 className="text-sm font-semibold text-slate-900 mb-1">About SalesPilot AI</h3>
        <p className="text-sm text-slate-500 leading-relaxed">
          SalesPilot AI is a portfolio project demonstrating AI-assisted
          sales intelligence: lead scoring, supplier recommendation, and a
          tool-using AI assistant, built with FastAPI, PostgreSQL,
          LangChain/LangGraph, and React.
        </p>
        <div className="mt-4 pt-4 border-t border-slate-100 text-sm text-slate-500">
          <p>All supplier, product, and lead data in this app is fictional demo data.</p>
        </div>
      </Card>
    </Layout>
  );
}
