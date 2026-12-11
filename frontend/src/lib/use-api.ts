"use client";

import * as React from "react";
import { api, ApiError } from "@/lib/api";

interface State<T> { path: string | null; data: T | null; error: ApiError | null }

/** Minimal data hook: loading / error / data / reload. Real data only — no placeholder values.
 *  Put every input that should trigger a refetch into `path` (e.g. query parameters). */
export function useApi<T>(path: string | null) {
  const [state, setState] = React.useState<State<T>>({ path: null, data: null, error: null });
  const [tick, setTick] = React.useState(0);

  React.useEffect(() => {
    if (!path) return;
    let alive = true;
    api<T>(path).then(
      (data) => { if (alive) setState({ path, data, error: null }); },
      (e: unknown) => {
        if (alive) setState((s) => ({ path, data: s.data, error: e instanceof ApiError ? e : new ApiError(0, "error", "Something went wrong.") }));
      },
    );
    return () => { alive = false; };
  }, [path, tick]);

  const reload = React.useCallback(() => setTick((t) => t + 1), []);
  return { data: state.data, error: state.error, loading: !!path && state.path !== path, reload };
}
