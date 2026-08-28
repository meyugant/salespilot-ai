import { Routes, Route } from "react-router-dom";
import Dashboard from "./pages/Dashboard.jsx";
import Leads from "./pages/Leads.jsx";
import LeadDetail from "./pages/LeadDetail.jsx";
import CreateLead from "./pages/CreateLead.jsx";
import Suppliers from "./pages/Suppliers.jsx";
import Analytics from "./pages/Analytics.jsx";
import Assistant from "./pages/Assistant.jsx";
import SettingsPage from "./pages/Settings.jsx";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Dashboard />} />
      <Route path="/leads" element={<Leads />} />
      <Route path="/leads/new" element={<CreateLead />} />
      <Route path="/leads/:id" element={<LeadDetail />} />
      <Route path="/suppliers" element={<Suppliers />} />
      <Route path="/analytics" element={<Analytics />} />
      <Route path="/assistant" element={<Assistant />} />
      <Route path="/settings" element={<SettingsPage />} />
    </Routes>
  );
}
