import {
  QueryClient,
  QueryClientProvider,
} from "@tanstack/react-query";
import { ErrorBoundary } from "react-error-boundary";
import { BrowserRouter, Link, NavLink, Route, Routes } from "react-router-dom";

import { ErrorFallback } from "./components/ErrorFallback";
import { HistoryPage } from "./pages/HistoryPage";
import { SubmissionsPage } from "./pages/SubmissionsPage";

export function makeQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false, staleTime: 2000 },
      mutations: { retry: false },
    },
  });
}

const defaultClient = makeQueryClient();

function navClass({ isActive }: { isActive: boolean }): string {
  return [
    "px-3 py-1.5 rounded-md text-sm font-medium transition-colors",
    isActive
      ? "bg-primary text-white shadow-sm"
      : "text-slate-600 hover:text-ink hover:bg-slate-100",
  ].join(" ");
}

function Shell() {
  return (
    <div className="min-h-screen bg-bg">
      <div className="max-w-[1200px] mx-auto px-6 pt-10 pb-16">
        <header className="flex items-end justify-between gap-4 mb-8">
          <div>
            <h1 className="m-0 text-[26px] font-semibold tracking-tight leading-tight">
              <Link to="/" className="no-underline text-ink">
                Document Approval
              </Link>
            </h1>
            <div className="text-muted text-sm mt-1">
              Human-in-the-loop, powered by Temporal
            </div>
          </div>
          <nav
            className="flex gap-1 p-1 bg-white rounded-lg border border-border shadow-soft"
            aria-label="Primary"
          >
            <NavLink to="/" end className={navClass}>
              Submissions
            </NavLink>
            <NavLink to="/history" className={navClass}>
              History
            </NavLink>
          </nav>
        </header>

        <Routes>
          <Route path="/" element={<SubmissionsPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route
            path="*"
            element={
              <div className="card text-center text-muted">
                Page not found.{" "}
                <Link to="/" className="text-primary font-medium">
                  Go home
                </Link>
              </div>
            }
          />
        </Routes>
      </div>
    </div>
  );
}

interface AppProps {
  queryClient?: QueryClient;
}

export function App({ queryClient }: AppProps = {}) {
  return (
    <ErrorBoundary FallbackComponent={ErrorFallback}>
      <QueryClientProvider client={queryClient ?? defaultClient}>
        <BrowserRouter>
          <Shell />
        </BrowserRouter>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}
