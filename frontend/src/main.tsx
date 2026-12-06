import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  NavLink,
  Routes,
  Route,
  Link,
  useLocation,
} from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  LayoutDashboard,
  Layers3,
  FlaskConical,
  ScanSearch,
  ChartNoAxesCombined,
  FileBarChart2,
  BookOpen,
  Settings2,
  Fingerprint,
  Menu,
  PanelTop,
  PanelLeftClose,
  PanelLeftOpen,
  KeyRound,
  BookOpenText,
  Activity,
  ChevronRight,
} from "lucide-react";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "./style.css";
import { disclaimer, useApi, type Health, type Model } from "./lib";
import {
  Overview,
  Studio,
  Lab,
  Explorer,
  Compare,
  Reports,
  Methods,
  Settings,
} from "./pages";
import { CodingFactory } from "./factory";
const nav = [
  ["/", "Overview", LayoutDashboard],
  ["/factory", "Coding Task Factory", PanelTop],
  ["/datasets", "Dataset Studio", Layers3],
  ["/evaluate", "Evaluation Lab", FlaskConical],
  ["/failures", "Failure Explorer", ScanSearch],
  ["/compare", "Model Comparison", ChartNoAxesCombined],
  ["/reports", "Reports", FileBarChart2],
  ["/methodology", "Methodology", BookOpen],
  ["/settings", "Settings", Settings2],
] as const;
function Shell() {
  const loc = useLocation(),
    [open, setOpen] = useState(false);
  useEffect(() => {
    if (!open) return;
    function dismiss(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    window.addEventListener("keydown", dismiss);
    return () => window.removeEventListener("keydown", dismiss);
  }, [open]);
  const health = useApi<Health>("health", true),
    models = useApi<Model[]>("models", true);
  const [collapsed, setCollapsed] = useState(
    () => localStorage.getItem("mentalist.sidebar") === "collapsed",
  );
  function toggleSidebar() {
    localStorage.setItem(
      "mentalist.sidebar",
      collapsed ? "expanded" : "collapsed",
    );
    setCollapsed(!collapsed);
  }
  return (
    <div className={collapsed ? "shell collapsed" : "shell"}>
      <a className="skip" href="#content">
        Skip to content
      </a>
      {open && (
        <button
          className="scrim"
          aria-label="Close navigation"
          onClick={() => setOpen(false)}
        />
      )}
      <aside id="workspace-nav" className={open ? "open" : ""}>
        <Link
          aria-label="Mentalist home"
          className="brand"
          to="/"
          onClick={() => setOpen(false)}
        >
          <span>
            <Fingerprint />
          </span>
          <div>
            <strong>Mentalist</strong>
            <small>Visual Reliability Lab</small>
          </div>
        </Link>
        <div className="navGroup">Workspace</div>
        <nav>
          {nav.map(([p, n, I], i) => (
            <div key={p}>
              {i === 7 && <div className="navGroup">Resources</div>}
              <NavLink
                end
                title={n}
                aria-label={n}
                to={p}
                onClick={() => setOpen(false)}
              >
                <I size={18} />
                <span>{n}</span>
              </NavLink>
            </div>
          ))}
        </nav>
        <div className="sidebarFoot">
          <FlaskConical size={19} />
          <div>
            Built for Innodata Hackathon 2026
            <small>Track 2 · Visual Model Evaluation</small>
          </div>
        </div>
      </aside>
      <div className="work">
        <header className="top">
          <button
            className="mobile"
            aria-label="Open navigation"
            aria-expanded={open}
            aria-controls="workspace-nav"
            onClick={() => setOpen(true)}
          >
            <Menu />
          </button>
          <button
            className="railToggle"
            onClick={toggleSidebar}
            aria-controls="workspace-nav"
            aria-expanded={!collapsed}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <PanelLeftOpen /> : <PanelLeftClose />}
          </button>
          <div className="crumb">
            Workspace <ChevronRight size={13} />
            <b>{nav.find(([p]) => p === loc.pathname)?.[1] || "Page"}</b>
          </div>
          <div className="status">
            <span className={health.isSuccess ? "dot online" : "dot"} />
            {health.isError
              ? "Backend offline"
              : health.isSuccess
                ? "Backend online"
                : "Connecting"}
          </div>
          <Link className="apiStatus" to="/settings">
            <KeyRound size={14} />
            {models.data?.some((m) => m.configured)
              ? "Model configured"
              : "API setup"}
          </Link>
          <Link
            aria-label="Methodology help"
            className="help"
            to="/methodology"
          >
            <BookOpenText size={17} />
          </Link>
          <span className="avatar">M</span>
        </header>
        <main id="content" key={loc.pathname}>
          {(health.isError || models.isError) && (
            <p role="alert">
              Connection unavailable. Check that the backend is running.
            </p>
          )}
          <Routes>
            {[
              Overview,
              CodingFactory,
              Studio,
              Lab,
              Explorer,
              Compare,
              Reports,
              Methods,
              Settings,
            ].map((Page, i) => (
              <Route key={i} path={nav[i][0]} element={<Page />} />
            ))}
            <Route path="*" element={<Link to="/">Return to Overview</Link>} />
          </Routes>
        </main>
        <footer>
          <Activity size={14} />
          {disclaimer}
        </footer>
      </div>
    </div>
  );
}
const client = new QueryClient({
  defaultOptions: { queries: { staleTime: 1000 } },
});
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <Shell />
    </BrowserRouter>
  </QueryClientProvider>,
);
