import axios from "axios";

// Base axios client. All requests go to /api/... which the Vite dev
// server proxies to the FastAPI backend (see vite.config.js), and
// which a production build would serve behind the same reverse proxy.
const client = axios.create({
  baseURL: "/api",
  // Generous timeout: the AI Assistant chat endpoint can run several
  // rounds of tool calls (each a separate LLM request) before it has
  // a final answer, which can take longer than a typical API call.
  timeout: 60000,
});

export const leadsApi = {
  list: (params) => client.get("/leads", { params }).then((res) => res.data),
  get: (id) => client.get(`/leads/${id}`).then((res) => res.data),
  create: (payload) => client.post("/leads", payload).then((res) => res.data),
  analyze: (id) => client.post(`/leads/${id}/analyze`).then((res) => res.data),
  getAnalysis: (id) => client.get(`/leads/${id}/analysis`).then((res) => res.data),
  recommendSuppliers: (id) => client.post(`/leads/${id}/recommend-suppliers`).then((res) => res.data),
};

export const suppliersApi = {
  list: (params) => client.get("/suppliers", { params }).then((res) => res.data),
  get: (id) => client.get(`/suppliers/${id}`).then((res) => res.data),
};

export const productsApi = {
  list: (params) => client.get("/products", { params }).then((res) => res.data),
  get: (id) => client.get(`/products/${id}`).then((res) => res.data),
};

export const analyticsApi = {
  overview: () => client.get("/analytics/overview").then((res) => res.data),
};

export const assistantApi = {
  chat: (message) => client.post("/assistant/chat", { message }).then((res) => res.data),
};

export default client;
