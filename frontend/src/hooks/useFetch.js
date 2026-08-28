import { useCallback, useEffect, useState } from "react";

/**
 * Small shared data-fetching hook. Keeps every page's loading/error/data
 * handling consistent instead of re-writing the same three useState calls
 * everywhere. `fetcher` should be a function returning a promise; `deps`
 * re-runs the fetch when any dependency changes (e.g. filters, page number).
 */
export default function useFetch(fetcher, deps = []) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    fetcher()
      .then((result) => setData(result))
      .catch((err) => setError(err?.response?.data?.detail || err.message || "Request failed"))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    load();
  }, [load]);

  return { data, loading, error, reload: load };
}
