import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Layers3,
  FlaskConical,
  Crosshair,
  ShieldAlert,
  ArrowUpRight,
  ArrowRight,
  ChartColumn,
  ChartPie,
  ScanLine,
  ShieldCheck,
  ScanSearch,
  Activity,
  Plus,
} from "lucide-react";
import { useApi, pct, day, type Metrics, type Run } from "./lib";
import { Panel, Go, Empty, Bars, Tag } from "./ui";
export function RunList({ runs }: { runs: Run[] }) {
  return runs.length ? (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {[
              "Experiment",
              "Model",
              "Dataset",
              "Questions",
              "Status",
              "Accuracy",
              "Created",
            ].map((k) => (
              <th key={k}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {runs.map((r) => (
            <tr key={r.id}>
              <td>
                <Link to={"/evaluate?run=" + r.id}>{r.name} ↗</Link>
                <small>{r.id.slice(0, 8)}</small>
              </td>
              <td>{r.model}</td>
              <td>{r.dataset_name}</td>
              <td>
                {r.metrics.attempted}/{r.planned.length}
              </td>
              <td>
                <Tag>{r.status}</Tag>
              </td>
              <td>{pct(r.metrics.accuracy)}</td>
              <td>{day(r.created)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <Empty
      title="Your evaluation lab is ready"
      text="Select a validated dataset and configure a vision model to measure its performance."
      icon={<FlaskConical />}
    >
      <Link to="/evaluate">Configure evaluation →</Link>
    </Empty>
  );
}
const specimens: Record<string, string[]> = {
  Strength: ["25 mg", "250 mg", "The package strength contains an extra zero."],
  Unit: ["25 mg", "25 mcg", "The printed units differ."],
  Route: ["Oral", "Topical", "The routes differ."],
};
export function Overview() {
  const [field, setField] = useState("Strength");
  const q = useApi<{ tasks: number; metrics: Metrics }>(
      "analytics/overview",
      true,
    ),
    rs = useApi<Run[]>("evaluations", true);
  const m = q.data?.metrics;
  const cards = [
    [
      "Generated tasks",
      q.data?.tasks,
      Layers3,
      "Benchmark questions",
      "Number of saved images with validated answer keys",
    ],
    [
      "Evaluations completed",
      m ? m.attempted - m.errors : undefined,
      FlaskConical,
      "Provider responses",
      "Counts returned responses, including invalid JSON",
    ],
    [
      "Overall accuracy",
      pct(m?.accuracy),
      Crosshair,
      "Valid classifications",
      "Correct decisions divided by valid responses",
    ],
    [
      "Unsafe false-match rate",
      pct(m?.false_match),
      ShieldAlert,
      "Known mismatches",
      "Predicted MATCH among valid known discrepancies",
    ],
  ] as const;
  return (
    <>
      <div className="pageTitle">
        <div>
          <h1>Overview</h1>
        </div>
        <Link className="textLink" to="/methodology">
          View methodology <ArrowUpRight size={16} />
        </Link>
      </div>
      <section className="hero">
        <div className="heroCopy">
          <h2>
            Visual reliability,
            <br />
            <em>measured.</em>
          </h2>
          <p>
            Generate controlled medication-label challenges, evaluate vision
            models, and uncover high-risk recognition failures.
          </p>
          <div className="actions">
            <Go to="/datasets">Generate Dataset</Go>
            <Go secondary to="/failures">
              Explore Results
            </Go>
          </div>
        </div>
        <section
          className="specimenBench"
          aria-label="Interactive synthetic specimen"
        >
          <div className="benchHead">
            <ScanLine size={17} />
            <strong>Specimen viewer</strong>
            <span>Synthetic</span>
          </div>
          <div className="benchTabs" aria-label="Comparison field">
            {Object.keys(specimens).map((key) => (
              <button
                key={key}
                aria-pressed={field === key}
                onClick={() => setField(key)}
              >
                {key}
              </button>
            ))}
          </div>
          <div className="benchReadout">
            {["Reference order", "Package label"].map((source, index) => (
              <div key={source}>
                <small>{source}</small>
                <b>{specimens[field][index]}</b>
                <span>Qevilorix</span>
              </div>
            ))}
          </div>
          <p className="benchNote">
            <ScanSearch size={15} /> {specimens[field][2]}
          </p>
        </section>
      </section>
      <div className="sectionLine">
        <h2>Workspace metrics</h2>
        <span>
          <Activity size={14} /> Live records
        </span>
      </div>
      <div className="metricsGrid">
        {cards.map(([label, v, I, sub, tip], i) => (
          <div className={"metric tone" + i} key={label} title={tip}>
            <div>
              <span className="metricIcon">
                <I size={18} />
              </span>
              <span>{label}</span>
            </div>
            <strong>{v ?? "—"}</strong>
            <small>{sub}</small>
          </div>
        ))}
      </div>
      {q.isError && <p role="alert">Metrics could not be loaded.</p>}
      {q.data?.tasks === 0 && (
        <section className="workflow">
          <div className="workflowTitle">
            <div>
              <h2>Start with a controlled visual benchmark.</h2>
              <p>Follow a specimen from generation to model decision.</p>
            </div>
            <Link to="/datasets">
              <Plus size={15} /> Create First Dataset
            </Link>
          </div>
          <div className="steps">
            {[
              [Layers3, "Generate", "Build labeled visual tasks."],
              [FlaskConical, "Evaluate", "Run a vision model."],
              [ScanSearch, "Analyze", "Inspect decisions and errors."],
            ].map(([I, t, d], i) => {
              const Icon = I as typeof Layers3;
              return (
                <div key={i}>
                  <Icon />
                  <div>
                    <b>{String(t)}</b>
                    <small>{String(d)}</small>
                  </div>
                  {i < 2 && <ArrowRight className="stepArrow" />}
                </div>
              );
            })}
          </div>
        </section>
      )}
      <div className="two">
        <Panel
          title="Performance by Task Type"
          subtitle="Accuracy across evaluated task families"
        >
          {m && Object.keys(m.categories).length ? (
            <Bars data={m.categories} />
          ) : (
            <Empty
              icon={<ChartColumn />}
              title="No scored tasks yet"
              text="Category accuracy appears after a valid model response."
            />
          )}
        </Panel>
        <Panel
          title="Failure Distribution"
          subtitle="Classification outcomes and request errors"
        >
          {m?.attempted ? (
            <Bars data={m.distribution} percent={false} />
          ) : (
            <Empty
              icon={<ChartPie />}
              title="No outcomes yet"
              text="Run an evaluation to see how its decisions break down."
            />
          )}
        </Panel>
      </div>
      <Panel title="Recent evaluation runs">
        <RunList runs={rs.data?.slice(0, 5) || []} />
      </Panel>
      <Panel title="Research highlights">
        {m?.valid ? (
          <p>
            {m.valid} valid decisions include{" "}
            {m.distribution["false match"] || 0} known discrepancies predicted
            as matching. Of these, {m.high_confidence_false_matches} had
            self-reported confidence of at least 90%.
          </p>
        ) : (
          <p>
            <ShieldCheck size={16} /> Research findings appear once the lab has
            scored live responses.
          </p>
        )}
      </Panel>
    </>
  );
}
