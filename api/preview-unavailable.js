// Preview deployments on Vercel serve only the static frontend.
// The API intentionally does not proxy to production: a preview must
// never read or write real customer data. Every API path the frontend
// calls on the same origin answers with a clear, honest error instead.
export default function handler(request, response) {
  response.status(503).json({
    detail:
      "Prévia visual: a API não está disponível neste endereço. " +
      "Use o sistema em https://leianota.onrender.com",
  });
}
