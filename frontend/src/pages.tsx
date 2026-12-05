import { useState } from "react";
import { Download, GitCompareArrows, Check, KeyRound } from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Legend,
  Tooltip,
} from "recharts";
import {
  useApi,
  pct,
  prefs,
  defaults,
  cats,
  names,
  disclaimer,
  type Run,
  type Metrics,
  type Dataset,
  type Model,
  type Health,
} from "./lib";
import { Panel, Empty, Go, Field, Button, Tag, Bars } from "./ui";
import { Title } from "./studio";
export { Studio } from "./studio";
export { Overview } from "./overview";
export { Explorer, Lab } from "./lab";
const measures = {
  accuracy: "Overall accuracy",
  false_match: "Unsafe false-match rate",
  false_mismatch: "False-mismatch rate",
  failure_to_abstain: "Failure to abstain",
  abstention_accuracy: "Abstention accuracy",
  flip_accuracy: "Counterfactual flip accuracy",
  invariance: "Visual invariance consistency",
  stable_pair_accuracy: "Stable pair accuracy",
} as const;
export function Compare() {
  const runs = useApi<Run[]>("evaluations", true),
    ds = useApi<Dataset[]>("datasets"),
    [ids, setIds] = useState<string[]>([]),
    [category, setCategory] = useState(""),
    [difficulty, setDifficulty] = useState(""),
    [dataset, setDataset] = useState(""),
    [model, setModel] = useState("");
  const visible =
    runs.data?.filter(
      (r) =>
        (!dataset || dataset === r.dataset) && (!model || r.model === model),
    ) || [];
  const chosen = ids.filter((id) => visible.some((r) => r.id === id)),
    q = useApi<{
      shared: number;
      different: boolean;
      runs: {
        id: string;
        name: string;
        model: string;
        metrics: Metrics;
        all_metrics: Metrics;
      }[];
    }>(
      chosen.length >= 2
        ? "analytics/comparison?" +
            new URLSearchParams({ ids: chosen.join(","), category, difficulty })
        : "",
    );
  return (
    <>
      <Title
        title="Model Comparison"
        sub="Compare decisions on the same visual evidence."
      />
      <Panel title="Comparison cohort">
        <div className="formGrid">
          {(
            [
              [
                "Dataset",
                dataset,
                setDataset,
                ds.data?.map((d) => [d.id, d.name]) || [],
              ],
              [
                "Model",
                model,
                setModel,
                [...new Set(runs.data?.map((r) => r.model))].map((m) => [m, m]),
              ],
              [
                "Category",
                category,
                setCategory,
                cats.map((v) => [v, names[v]]),
              ],
              [
                "Difficulty",
                difficulty,
                setDifficulty,
                ["easy", "medium", "hard"].map((v) => [v, v]),
              ],
            ] as const
          ).map(([l, v, set, opt]) => (
            <Field key={l} name={l}>
              <select value={v} onChange={(e) => set(e.target.value)}>
                <option value="">All</option>
                {opt.map(([k, t]) => (
                  <option key={k} value={k}>
                    {t}
                  </option>
                ))}
              </select>
            </Field>
          ))}
        </div>
        <div className="choices">
          {visible.map((r) => (
            <label key={r.id}>
              <input
                type="checkbox"
                checked={ids.includes(r.id)}
                onChange={(e) =>
                  setIds(
                    e.target.checked
                      ? [...ids, r.id]
                      : ids.filter((x) => x !== r.id),
                  )
                }
              />
              {r.name} · {r.model} · {r.id.slice(0, 6)}
            </label>
          ))}
        </div>
      </Panel>
      {q.isError ? (
        <p role="alert">Comparison unavailable.</p>
      ) : !q.data ? (
        <Panel title="Paired comparison">
          <Empty
            icon={<GitCompareArrows />}
            title="Select two or more runs"
            text="Paired metrics use question IDs with valid responses in every selected run."
          >
            <Go secondary to="/evaluate">
              Evaluation Lab
            </Go>
          </Empty>
        </Panel>
      ) : (
        <>
          <Panel
            title="Shared evaluation results"
            subtitle={q.data.shared + " common valid questions"}
          >
            {q.data.different && (
              <p role="status">
                These runs used different case sets. Paired metrics use their
                intersection.
              </p>
            )}
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    <th>Measure</th>
                    {q.data.runs.map((r) => (
                      <th key={r.id}>
                        {r.name} · {r.model}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(measures).map(([k, t]) => (
                    <tr key={k}>
                      <td>{t}</td>
                      {q.data!.runs.map((r) => (
                        <td key={r.id}>
                          {pct(r.metrics[k as keyof typeof measures])}
                        </td>
                      ))}
                    </tr>
                  ))}
                  {(["invalid", "errors", "latency"] as const).map((k) => (
                    <tr key={k}>
                      <td>
                        {k} (full filtered run
                        {k === "latency" ? ", seconds" : ""})
                      </td>
                      {q.data!.runs.map((r) => (
                        <td key={r.id}>
                          {r.all_metrics[k]?.toFixed(k === "latency" ? 2 : 0) ??
                            "—"}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
          {q.data.shared > 0 && (
            <Panel title="Accuracy by task family">
              <ResponsiveContainer width="100%" height={260}>
                <BarChart
                  data={cats
                    .filter((k) =>
                      q.data!.runs.some((r) => k in r.metrics.categories),
                    )
                    .map((k) =>
                      Object.fromEntries([
                        ["category", names[k]],
                        ...q.data!.runs.map((r) => [
                          r.id,
                          r.metrics.categories[k] * 100,
                        ]),
                      ]),
                    )}
                >
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} unit="%" />
                  <Tooltip />
                  <Legend />
                  {q.data.runs.map((r, i) => (
                    <Bar
                      key={r.id}
                      name={r.model + " · " + r.id.slice(0, 5)}
                      dataKey={r.id}
                      fill={["#147a70", "#487cba", "#c98439", "#8469b5"][i % 4]}
                    />
                  ))}
                </BarChart>
              </ResponsiveContainer>
            </Panel>
          )}
          {q.data.runs.map((r) => (
            <Panel key={r.id} title={r.name + " · " + r.model}>
              <h3>Confusion matrix</h3>
              <table>
                <thead>
                  <tr>
                    <th>Truth / prediction</th>
                    {["MATCH", "MISMATCH", "UNREADABLE"].map((k) => (
                      <th key={k}>{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(r.metrics.confusion).map(([k, row]) => (
                    <tr key={k}>
                      <th>{k}</th>
                      {Object.values(row).map((n, i) => (
                        <td key={i}>{n}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              <p>
                {r.metrics.distribution["false match"] || 0} shared mismatch
                cases were predicted as MATCH.
              </p>
              <div className="two">
                <div>
                  <h3>Accuracy by visual condition</h3>
                  <Bars data={r.metrics.transforms} />
                </div>
                <div>
                  <h3>Counterfactual performance</h3>
                  <Bars
                    data={Object.fromEntries(
                      Object.entries(r.metrics).filter(
                        ([k, v]) =>
                          [
                            "flip_accuracy",
                            "invariance",
                            "stable_pair_accuracy",
                          ].includes(k) && v !== null,
                      ),
                    )}
                  />
                </div>
              </div>
            </Panel>
          ))}
        </>
      )}
    </>
  );
}
export function Reports() {
  const ds = useApi<Dataset[]>("datasets"),
    runs = useApi<Run[]>("evaluations", true),
    [rid, setRid] = useState(""),
    [did, setDid] = useState(""),
    [manual, setManual] = useState<string[]>(() =>
      JSON.parse(localStorage.getItem("rxguard.checklist") || "[]"),
    ),
    [msg, setMsg] = useState("");
  const run = rid || runs.data?.[0]?.id,
    dataset = did || ds.data?.[0]?.id;
  async function download(path: string) {
    try {
      const res = await fetch("/api/" + path);
      if (!res.ok) throw Error("Export failed");
      const url = URL.createObjectURL(await res.blob()),
        a = document.createElement("a");
      a.href = url;
      a.download =
        res.headers
          .get("Content-Disposition")
          ?.match(/filename="([^"]+)"/)?.[1] || "mentalist-export";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setMsg("Export prepared · " + a.download);
      if (path.startsWith("reports/")) {
        localStorage.setItem("rxguard.exported", "1");
      }
    } catch {
      setMsg("Export unavailable. Check the backend connection.");
    }
  }
  return (
    <>
      <Title
        title="Reports"
        sub="Export benchmark evidence and prepare your hackathon submission."
      />
      <div className="two">
        <Panel
          title="Dataset archive"
          subtitle="PNG specimens, configuration, validation, and ground truth."
        >
          <Field name="Dataset">
            <select
              value={dataset || ""}
              onChange={(e) => setDid(e.target.value)}
            >
              <option value="">Select a dataset</option>
              {ds.data?.map((d) => (
                <option value={d.id} key={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          </Field>
          <button
            disabled={!dataset}
            onClick={() => download("datasets/" + dataset + "/export")}
          >
            <Download /> Dataset ZIP
          </button>
        </Panel>
        <Panel
          title="Experiment exports"
          subtitle="Download a snapshot of the recorded outcomes."
        >
          <Field name="Evaluation run">
            <select value={run || ""} onChange={(e) => setRid(e.target.value)}>
              <option value="">Select a run</option>
              {runs.data?.map((r) => (
                <option value={r.id} key={r.id}>
                  {r.name} · {r.model}
                </option>
              ))}
            </select>
          </Field>
          <div className="actions">
            {Object.entries({
              csv: "Evaluation CSV",
              json: "Evaluation JSON",
              metrics: "Metrics JSON",
              failures: "Failure cases",
              md: "Markdown report",
              html: "Printable HTML",
            }).map(([k, t]) => (
              <button
                disabled={!run}
                key={k}
                onClick={() => download("reports/" + run + "?format=" + k)}
              >
                <Download />
                {t}
              </button>
            ))}
          </div>
          {!run && (
            <p>Empirical results are unavailable until a run is recorded.</p>
          )}
        </Panel>
      </div>
      <p role="status">{msg}</p>
      <Panel title="Submission Readiness">
        <div className="checklist">
          {[
            ["Dataset generated", !!ds.data?.length],
            ["Ground truth validated", ds.data?.some((d) => d.validated)],
            [
              "Live model evaluations completed",
              runs.data?.some(
                (r) => r.status === "completed" && r.metrics.valid > 0,
              ),
            ],
            ["Results exported", !!localStorage.getItem("rxguard.exported")],
          ].map(([t, v]) => (
            <div key={String(t)}>
              {v ? <Check /> : "○"} {t}
            </div>
          ))}
          {[
            "Source code available",
            "README available",
            "Technical methodology documented",
            "Demo video recorded",
            "Presentation prepared",
          ].map((t) => (
            <label key={t}>
              <input
                type="checkbox"
                checked={manual.includes(t)}
                onChange={(e) => {
                  const n = e.target.checked
                    ? [...manual, t]
                    : manual.filter((x) => x !== t);
                  setManual(n);
                  localStorage.setItem("rxguard.checklist", JSON.stringify(n));
                }}
              />
              {t}
            </label>
          ))}
        </div>
      </Panel>
    </>
  );
}
export function Methods() {
  return (
    <>
      <Title
        title="Methodology"
        sub="Test what models see. Inspect what they miss."
      />
      <Panel title="Research objective">
        <p>
          How reliably can a vision model verify two printed sources, and when
          does it confidently accept a discrepancy? A single digit, unit, or
          letter can reverse the expected decision.
        </p>
      </Panel>
      {[
        [
          "Task generation",
          "A seed selects fictional identifiers, printed values, and visual conditions. Pillow renders a reference order and package label from these records. Tasks cover names, strengths, literal units, route and instruction combinations, printed dates, missing evidence, and paired changes.",
        ],
        [
          "Independent ground truth",
          "The oracle compares requested fields exactly. Date-threshold questions declare an inclusive reference date. A fully covered required value yields UNREADABLE. Mild blur and glare retain the source answer. Structural validation checks pixels, geometry, IDs, dates and paired edits. Flag questionable specimens in Dataset Studio to exclude them from future runs.",
        ],
        [
          "Model inputs",
          "The provider receives PNG bytes, a visible comparison question and a JSON contract. The model returns a decision, evidence and optional self-reported confidence. Provider errors and malformed responses are recorded separately.",
        ],
        [
          "Scoring",
          "Accuracy = correct / valid classifications. Unsafe false-match rate = MATCH predictions / valid known mismatches, counting only predictions on those mismatches. False-mismatch rate uses MISMATCH predictions on valid known matches. Failure to abstain counts definitive decisions on valid unreadable cases. Empty denominators display a dash.",
        ],
        [
          "Counterfactuals",
          "Flip accuracy counts complete decision-changing pairs with both answers correct. Visual invariance counts equal predictions across complete background-change pairs. Stable pair accuracy additionally requires both predictions to be correct.",
        ],
        [
          "Fairness and repeatability",
          "Compare identical saved question IDs across runs. The paired cohort requires a valid response from every selected run. Report coverage, invalid responses and provider errors alongside accuracy. Preserve seed, generator version, dependency versions, request settings and images.",
        ],
        [
          "Limitations and safety",
          "Synthetic templates, constructed names and controlled occlusions cover a narrow domain. Descriptive subgroup differences do not establish cause. Model-reported confidence has no calibration guarantee. " +
            disclaimer,
        ],
      ].map(([t, s]) => (
        <Panel title={t} key={t}>
          <p>{s}</p>
        </Panel>
      ))}
    </>
  );
}
export function Settings() {
  const m = useApi<Model[]>("models", true),
    h = useApi<Health>("health", true),
    [p, setP] = useState(prefs),
    [saved, setSaved] = useState(false);
  return (
    <>
      <Title
        title="Settings"
        sub="Manage local defaults and inspect backend configuration."
      />
      <Panel title="Provider configuration">
        <div className="two">
          {m.data?.map((x) => (
            <div className="provider" key={x.provider}>
              <KeyRound />
              <h3>{({openai:"OpenAI",gemini:"Google Gemini",groq:"Groq"}[x.provider] || x.provider)}</h3>
              <Tag>{x.configured ? "Configured" : "Setup required"}</Tag>
              <p>
                {x.model || "Model identifier unset"} · {x.input}
              </p>
              <small>Backend key {x.credential ? "present" : "missing"}</small>
            </div>
          ))}
        </div>
        <p>
          Copy .env.example to .env in the project root. Set the provider key
          and a vision model available to your account, then restart the
          backend.
        </p>
        <pre>
          OPENAI_API_KEY=…{"\n"}OPENAI_VISION_MODEL=…{"\n"}GEMINI_API_KEY=…
          {"\n"}GEMINI_VISION_MODEL=…{"\n"}GROQ_API_KEY=…{"\n"}GROQ_VISION_MODEL=…
        </pre>
      </Panel>
      <Panel title="Application defaults">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            localStorage.setItem("rxguard.preferences", JSON.stringify(p));
            setSaved(true);
          }}
        >
          <div className="formGrid">
            {(
              [
                ["count", "Dataset size", 1, 200],
                ["seed", "Random seed", 0, 2147483647],
                ["concurrency", "Concurrency", 1, 4],
                ["timeout", "Timeout (seconds)", 5, 180],
                ["retries", "Retry limit", 0, 3],
              ] as const
            ).map(([k, l, min, max]) => (
              <Field key={k} name={l}>
                <input
                  required
                  type="number"
                  min={min}
                  max={max}
                  value={p[k]}
                  onChange={(e) => {
                    setSaved(false);
                    setP({ ...p, [k]: +e.target.value });
                  }}
                />
              </Field>
            ))}
            <Field name="Difficulty">
              <select
                value={p.difficulty}
                onChange={(e) => {
                  setSaved(false);
                  setP({ ...p, difficulty: e.target.value });
                }}
              >
                {["easy", "medium", "hard", "mixed"].map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </Field>
          </div>
          <Button>Save preferences</Button>{" "}
          <button
            type="button"
            onClick={() => {
              setP(defaults);
              setSaved(false);
            }}
          >
            Restore defaults
          </button>
          {saved && <p role="status">Preferences saved in this browser.</p>}
        </form>
      </Panel>
      <Panel title="Environment diagnostics">
        <p>
          Backend {h.isSuccess ? "online" : h.isError ? "offline" : "checking"}{" "}
          · Database {h.data?.database ? "ready" : "unavailable"} · Data
          directory {h.data?.directory ? "writable" : "unavailable"}
        </p>
        <p>
          {h.data?.datasets ?? "—"} saved datasets · {h.data?.runs ?? "—"}{" "}
          evaluation runs
        </p>
      </Panel>
      <Panel title="About Mentalist">
        <p>Visual Reliability Lab · Built for Innodata Hackathon 2026.</p>
      </Panel>
    </>
  );
}
